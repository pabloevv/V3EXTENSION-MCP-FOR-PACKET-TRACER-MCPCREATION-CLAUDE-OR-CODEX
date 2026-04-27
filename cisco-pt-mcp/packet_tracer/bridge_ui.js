var POLL_INTERVAL_MS = 1000;
var serverUrl = "http://127.0.0.1:37000";
var pollingStarted = false;
var BRIDGE_UI_VERSION = "2026-04-26-v3";
var prettyLogEnabled = false;

function byId(id) {
    return document.getElementById(id);
}

function setText(id, text) {
    byId(id).innerText = text;
}

function setConnectedState(connected) {
    var pill = byId("connectionStatus");
    if (connected) {
        pill.className = "status-pill connected";
        pill.innerText = "Connected";
    } else {
        pill.className = "status-pill disconnected";
        pill.innerText = "Disconnected";
    }
}

function appendLines(lines) {
    byId("logOutput").innerText = lines.join("\n");
}

function setError(text) {
    setText("lastError", text || "none");
}

function renderStatus(payload) {
    setConnectedState(Boolean(payload.connected));
    setError(payload.last_error || "none");

    if (payload.log) {
        var lines = [];
        for (var i = 0; i < payload.log.length; i++) {
            var entry = payload.log[i];
            var line = "[" + entry.ts + "] " + entry.level + "\n" + entry.message;
            if (entry.data) {
                if (prettyLogEnabled) {
                    line += "\n" + JSON.stringify(entry.data, null, 2);
                } else {
                    line += " " + JSON.stringify(entry.data);
                }
            }
            lines.push(line);
            if (prettyLogEnabled) {
                lines.push("");
            }
        }

        if (lines.length === 0) {
            lines.push("No log entries yet.");
        }

        appendLines(lines);
    }
}

function httpRequest(method, path, body, callback) {
    var xhr = new XMLHttpRequest();
    xhr.open(method, serverUrl + path, true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onreadystatechange = function () {
        if (xhr.readyState !== 4) {
            return;
        }

        var payload = null;
        try {
            payload = xhr.responseText ? JSON.parse(xhr.responseText) : {};
        } catch (error) {
            payload = { status: "error", message: "Bad JSON response: " + String(error) };
        }

        callback(payload, xhr.status);
    };

    xhr.onerror = function () {
        callback({ status: "error", message: "HTTP request failed" }, 0);
    };

    try {
        xhr.send(body ? JSON.stringify(body) : "");
    } catch (error) {
        callback({ status: "error", message: String(error) }, 0);
    }
}

function bridgeLog(level, message, data) {
    httpRequest("POST", "/log", {
        level: level,
        message: message,
        data: data || {}
    }, function () {
    });
}

function refreshStatus() {
    httpRequest("GET", "/bridge/status", null, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("GET /bridge/status failed");
            return;
        }
        renderStatus(payload);
    });
}

function connectBridge() {
    httpRequest("POST", "/bridge/connect", { source: "packet-tracer-ui" }, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("POST /bridge/connect failed");
            return;
        }
        renderStatus(payload);
    });
}

function disconnectBridge() {
    httpRequest("POST", "/bridge/disconnect", { source: "packet-tracer-ui" }, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("POST /bridge/disconnect failed");
            return;
        }
        renderStatus(payload);
    });
}

function clearLog() {
    httpRequest("POST", "/bridge/clear-log", {}, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("POST /bridge/clear-log failed");
            return;
        }
        renderStatus({ connected: false, log: [] });
        refreshStatus();
    });
}

function completeOperation(resultPayload) {
    httpRequest("POST", "/queue/result", {
        operation_id: resultPayload.operation_id,
        ok: resultPayload.ok,
        result: resultPayload.result,
        error: resultPayload.error
    }, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("POST /queue/result failed");
            return;
        }
        if (payload.status === "error") {
            setError(payload.message || "queue/result error");
        }
        refreshStatus();
    });
}

function handleQueuePayload(payload) {
    if (!payload.connected || !payload.operation) {
        return;
    }

    bridgeLog("CMD", "PT UI received queued operation", {
        operation_id: payload.operation.operation_id,
        operation_type: payload.operation.operation_type
    });

    webView.ipcCallAsync("getWebViewId", function (webViewId) {
        bridgeLog("CMD", "PT UI resolved webViewId", {
            webViewId: webViewId,
            operation_id: payload.operation.operation_id
        });

        $se("invokeIpcOperationNoCallback", webViewId, payload.operation.operation_id, payload.operation.operation_type, JSON.stringify(payload.operation.payload || {}));
    });
}

function __mcpBridgeOnResult(resultJson) {
    var resultPayload = null;

    try {
        resultPayload = resultJson ? JSON.parse(resultJson) : {};
    } catch (error) {
        resultPayload = {
            operation_id: "",
            ok: false,
            result: {},
            error: "Failed to parse callback JSON: " + String(error)
        };
    }

    bridgeLog("OK", "PT UI received script engine callback", {
        operation_id: resultPayload.operation_id,
        ok: resultPayload.ok
    });

    completeOperation(resultPayload);
}

function pollQueue() {
    httpRequest("GET", "/queue/next", null, function (payload, statusCode) {
        if (statusCode !== 200) {
            setError("GET /queue/next failed");
            return;
        }
        handleQueuePayload(payload);
    });
}

function startPolling() {
    if (pollingStarted) {
        return;
    }

    pollingStarted = true;
    setText("pollingState", "running");

    setInterval(function () {
        refreshStatus();
        pollQueue();
    }, POLL_INTERVAL_MS);
}

function bindEvents() {
    byId("connectButton").onclick = connectBridge;
    byId("disconnectButton").onclick = disconnectBridge;
    byId("clearLogButton").onclick = clearLog;
    byId("refreshButton").onclick = refreshStatus;
    byId("toggleLogFormatButton").onclick = toggleLogFormat;
}

function toggleLogFormat() {
    prettyLogEnabled = !prettyLogEnabled;
    byId("logFormatStatus").innerText = prettyLogEnabled ? "Pretty" : "Compact";
    byId("toggleLogFormatButton").innerText = prettyLogEnabled ? "Compact Log" : "Pretty Log";
    refreshStatus();
}

function boot() {
    setText("pollingState", "booted");
    setError("none");
    bridgeLog("OK", "PT UI booted", { version: BRIDGE_UI_VERSION });
    bindEvents();
    refreshStatus();
    startPolling();
}

boot();
