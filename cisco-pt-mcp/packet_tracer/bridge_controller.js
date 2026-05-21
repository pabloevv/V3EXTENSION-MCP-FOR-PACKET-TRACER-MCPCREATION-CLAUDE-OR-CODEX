var bridgeMenuUuid = "";
var bridgeWebView = null;
var bridgeWebViewId = "";
var BRIDGE_UI_VERSION = "2026-05-06-v4";
var pendingPingOperations = {};
var pendingTerminalPings = {};
var pendingSimplePings = {};

function main() {
    var menu = ipc.appWindow().getMenuBar().getExtensionsPopupMenu();
    bridgeMenuUuid = menu.insertItem("", "MCP Bridge");
    var menuItem = menu.getMenuItemByUuid(bridgeMenuUuid);
    menuItem.registerEvent("onClicked", null, onBridgeMenuClicked);
}

function cleanUp() {
    if (bridgeMenuUuid != "") {
        var menu = ipc.appWindow().getMenuBar().getExtensionsPopupMenu();
        _ScriptModule.unregisterIpcEventByID("MenuItem", bridgeMenuUuid, "onClicked", null, onBridgeMenuClicked);
        menu.removeItemUuid(bridgeMenuUuid);
        bridgeMenuUuid = "";
    }

    if (bridgeWebViewId != "" && webViewManager.getWebView(bridgeWebViewId) != null) {
        webViewManager.closeWebView(bridgeWebViewId);
    }
    bridgeWebView = null;
    bridgeWebViewId = "";
}

function onBridgeMenuClicked(src, args) {
    showBridgeWindow();
}

function showBridgeWindow() {
    if (bridgeWebViewId != "" && webViewManager.getWebView(bridgeWebViewId) != null) {
        try {
            bridgeWebView.unregisterEvent("closed", null, onBridgeWindowClosed);
        } catch (error) {
        }
        webViewManager.closeWebView(bridgeWebViewId);
        bridgeWebView = null;
        bridgeWebViewId = "";
    }

    bridgeWebView = webViewManager.createWebView("MCP Bridge", "this-sm:bridge_ui.html?v=" + BRIDGE_UI_VERSION, 860, 620);
    bridgeWebViewId = bridgeWebView.getWebViewId();
    bridgeWebView.setMinimumWidth(600);
    bridgeWebView.setMinimumHeight(400);
    bridgeWebView.registerEvent("closed", null, onBridgeWindowClosed);
    bridgeWebView.hide();
    bridgeWebView.show();
}

function onBridgeWindowClosed(src, args) {
    if (bridgeWebView != null) {
        bridgeWebView.unregisterEvent("closed", null, onBridgeWindowClosed);
    }
    bridgeWebViewId = "";
    bridgeWebView = null;
}

var DEVICE_TYPES = {
    "1841": 0, "1941": 0, "2620XM": 0, "2621XM": 0, "2811": 0,
    "2901": 0, "2911": 0, "Router-PT": 0, "Router-PT-Empty": 0,
    "ISR4321": 0, "ISR4331": 0,
    "2950-24": 1, "2950T-24": 1, "2960-24TT": 1, "2960-48TT": 1,
    "Switch-PT": 1, "Switch-PT-Empty": 1,
    "3560-24PS": 16, "3650-24PS": 16, "IE-2000": 16,
    "PC-PT": 8, "Laptop-PT": 17, "Server-PT": 9,
    "Access Point-PT": 7, "PT-AP": 7, "AccessPoint-PT": 7,
    "HomeGateway-PT": 33, "CiscoAccessPoint-PT": 33,
    "Tablet": 19, "Tablet-PT": 19, "TabletPC": 19, "Tablet PC": 19,
    "PDA": 20, "Smartphone": 20, "Wireless End Device": 21,
    "AC": 28, "Appliance": 28, "Battery": 28, "Bluetooth Speaker": 28,
    "Carbon Monoxide Detector": 28, "Ceiling Fan": 28, "Coffee Maker": 28,
    "Door": 28, "Fan": 28, "Garage Door": 28, "Humidifier": 28,
    "Lawn Sprinkler": 28, "Light": 28, "Motion Detector": 28, "Music Player": 28,
    "Old Car": 28, "RFID Door": 28, "RFID Reader": 28, "Siren": 28,
    "Smoke Detector": 28, "Solar Panel": 28, "Temperature Monitor": 28,
    "Thermostat": 28, "Water Drain": 28, "Water Level Monitor": 28,
    "Webcam": 28, "Window": 28,
    "Smart Fan": 28, "Smart Light": 28, "Smart Door": 28, "Smart Blinds": 28,
    "Temperature Sensor": 28, "Camera": 28, "Motion Sensor": 28, "Sprinkler": 28,
    "CO Detector": 28, "Air Conditioner": 28, "Smart AC": 28
};

var LINK_TYPES = {
    "copper_straight_through": 8100, "ethernet-straight": 8100, "straight": 8100, "auto": 8107,
    "copper_crossover": 8101, "ethernet-cross": 8101, "cross": 8101, "fiber": 8103,
    "serial_dce": 8106, "serial": 8106, "console": 8108, "wireless": 8109, "coaxial": 8110
};

function invokeIpcOperation(webViewId, callbackFunc, operationId, operationType, payload) {
    var webView = webViewManager.getWebView(webViewId);

    try {
        if (operationType === "get_device_count") {
            var count = ipc.network().getDeviceCount();
            replyOk(webView, callbackFunc, operationId, { device_count: count });
            return;
        }

        if (operationType === "add_device") {
            var deviceName = payload.device_name;
            var deviceModel = payload.device_model;
            var x = payload.x;
            var y = payload.y;
            var deviceTypeCode = DEVICE_TYPES[deviceModel];
            if (deviceTypeCode === undefined) {
                replyError(webView, callbackFunc, operationId, "Unknown device model: " + deviceModel);
                return;
            }
            var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
            var originalName = workspace.addDevice(deviceTypeCode, deviceModel, x, y);
            if (!originalName) {
                replyError(webView, callbackFunc, operationId, "addDevice returned false");
                return;
            }
            var device = ipc.network().getDevice(originalName);
            device.setName(deviceName);
            if (deviceTypeCode <= 1 || deviceTypeCode === 16) {
                device.skipBoot();
            }
            replyOk(webView, callbackFunc, operationId, { device_name: deviceName, original_name: originalName });
            return;
        }

        if (operationType === "add_candidate_device") {
            var candidateResult = ensureDeviceFromCandidates({
                name: payload.device_name,
                x: payload.x,
                y: payload.y,
                candidate_type_codes: payload.candidate_type_codes || [],
                candidate_models: payload.candidate_models || []
            });
            if (!candidateResult.device) {
                replyError(webView, callbackFunc, operationId, "No candidate device could be created for " + payload.device_name);
                return;
            }
            replyOk(webView, callbackFunc, operationId, {
                device_name: payload.device_name,
                created: candidateResult.created === true
            });
            return;
        }

        if (operationType === "connect_devices") {
            var linkType = LINK_TYPES[payload.cable_type];
            if (linkType === undefined) {
                replyError(webView, callbackFunc, operationId, "Unknown link type: " + payload.cable_type);
                return;
            }
            var ws = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
            var ok = ws.createLink(payload.left_device, payload.left_port, payload.right_device, payload.right_port, linkType);
            if (ok !== true) {
                replyError(webView, callbackFunc, operationId, "createLink failed");
                return;
            }
            replyOk(webView, callbackFunc, operationId, {
                linked: true,
                left_device: payload.left_device,
                left_port: payload.left_port,
                right_device: payload.right_device,
                right_port: payload.right_port,
                cable_type: payload.cable_type
            });
            return;
        }

        if (operationType === "configure_pc_ip") {
            var pc = ipc.network().getDevice(payload.device_name);
            if (!pc) {
                replyError(webView, callbackFunc, operationId, "Device not found: " + payload.device_name);
                return;
            }
            var port = pc.getPort(payload.port || "FastEthernet0");
            if (!port) {
                replyError(webView, callbackFunc, operationId, "Port not found: " + (payload.port || "FastEthernet0"));
                return;
            }
            if (payload.ip_address && payload.subnet_mask) {
                port.setIpSubnetMask(payload.ip_address, payload.subnet_mask);
            }
            if (payload.default_gateway) {
                port.setDefaultGateway(payload.default_gateway);
            }
            if (payload.dns_server) {
                port.setDnsServerIp(payload.dns_server);
            }
            replyOk(webView, callbackFunc, operationId, {
                configured: true,
                device_name: payload.device_name,
                port: payload.port || "FastEthernet0"
            });
            return;
        }

        if (operationType === "send_cli_commands") {
            var dev = ipc.network().getDevice(payload.device_name);
            if (!dev) {
                replyError(webView, callbackFunc, operationId, "Device not found: " + payload.device_name);
                return;
            }
            var dt = dev.getType();
            if (dt <= 1 || dt === 16) {
                dev.skipBoot();
            }
            var cmds = payload.commands || [];
            var commandLogs = [];
            for (var i = 0; i < cmds.length; i++) {
                var cmd = cmds[i];
                var response = dev.enterCommand(cmd, "");
                commandLogs.push({
                    command: cmd,
                    response: response
                });
            }
            replyOk(webView, callbackFunc, operationId, {
                sent: cmds.length,
                device_name: payload.device_name,
                command_logs: commandLogs
            });
            return;
        }

        if (operationType === "get_topology") {
            replyOk(webView, callbackFunc, operationId, collectTopology());
            return;
        }

        if (operationType === "clear_workspace") {
            replyOk(webView, callbackFunc, operationId, clearWorkspace());
            return;
        }

        if (operationType === "validate") {
            replyOk(webView, callbackFunc, operationId, validateTopology());
            return;
        }

        var advancedDirect = executeAdvancedOperation(operationType, payload || {});
        if (advancedDirect.handled) {
            if (advancedDirect.ok) {
                replyOk(webView, callbackFunc, operationId, advancedDirect.result);
            } else {
                replyError(webView, callbackFunc, operationId, advancedDirect.error);
            }
            return;
        }

        replyError(webView, callbackFunc, operationId, "Unsupported operation type: " + operationType);
    } catch (error) {
        replyError(webView, callbackFunc, operationId, String(error));
    }
}

function invokeBridgeOperation(callbackFunc, operationId, operationType, payload) {
    if (bridgeWebViewId == "" || webViewManager.getWebView(bridgeWebViewId) == null) {
        throw "Bridge web view is not available";
    }
    invokeIpcOperation(bridgeWebViewId, callbackFunc, operationId, operationType, payload);
}

function invokeIpcOperationNoCallback(webViewId, operationId, operationType, payload) {
    var webView = webViewManager.getWebView(webViewId);
    var parsedPayload = payload;

    try {
        if (typeof parsedPayload === "string") {
            parsedPayload = parsedPayload ? JSON.parse(parsedPayload) : {};
        }

        if (operationType === "get_device_count") {
            dispatchResultToWebView(webView, operationId, true, { device_count: ipc.network().getDeviceCount() }, "");
            return;
        }

        if (operationType === "add_device") {
            var deviceName = parsedPayload.device_name;
            var deviceModel = parsedPayload.device_model;
            var x = parsedPayload.x;
            var y = parsedPayload.y;
            var deviceTypeCode = DEVICE_TYPES[deviceModel];
            if (deviceTypeCode === undefined) {
                dispatchResultToWebView(webView, operationId, false, {}, "Unknown device model: " + deviceModel);
                return;
            }
            var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
            var originalName = workspace.addDevice(deviceTypeCode, deviceModel, x, y);
            if (!originalName) {
                dispatchResultToWebView(webView, operationId, false, {}, "addDevice returned false");
                return;
            }
            var device = ipc.network().getDevice(originalName);
            device.setName(deviceName);
            if (deviceTypeCode <= 1 || deviceTypeCode === 16) {
                device.skipBoot();
            }
            var modulePrep = prepareModulesOnDevice(device, parsedPayload.physical_modules || []);
            dispatchResultToWebView(webView, operationId, true, {
                device_name: deviceName,
                original_name: originalName,
                module_results: modulePrep
            }, "");
            return;
        }

        if (operationType === "add_candidate_device") {
            var genericResult = ensureDeviceFromCandidates({
                name: parsedPayload.device_name,
                x: parsedPayload.x,
                y: parsedPayload.y,
                candidate_type_codes: parsedPayload.candidate_type_codes || [],
                candidate_models: parsedPayload.candidate_models || []
            });
            if (!genericResult.device) {
                dispatchResultToWebView(webView, operationId, false, {}, "No candidate device could be created for " + parsedPayload.device_name);
                return;
            }
            dispatchResultToWebView(webView, operationId, true, {
                device_name: parsedPayload.device_name,
                created: genericResult.created === true
            }, "");
            return;
        }

        if (operationType === "connect_devices") {
            var linkType = LINK_TYPES[parsedPayload.cable_type];
            if (linkType === undefined) {
                dispatchResultToWebView(webView, operationId, false, {}, "Unknown link type: " + parsedPayload.cable_type);
                return;
            }
            var ws = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
            var ok = ws.createLink(parsedPayload.left_device, parsedPayload.left_port, parsedPayload.right_device, parsedPayload.right_port, linkType);
            if (ok !== true) {
                dispatchResultToWebView(webView, operationId, false, {}, "createLink failed");
                return;
            }
            var activationLogs = [];
            if (parsedPayload.auto_activate === true) {
                activationLogs = activationLogs.concat(activateInterfaceIfSupported(parsedPayload.left_device, parsedPayload.left_port, parsedPayload.left_supports_cli));
                activationLogs = activationLogs.concat(activateInterfaceIfSupported(parsedPayload.right_device, parsedPayload.right_port, parsedPayload.right_supports_cli));
            }
            dispatchResultToWebView(webView, operationId, true, {
                linked: true,
                left_device: parsedPayload.left_device,
                left_port: parsedPayload.left_port,
                right_device: parsedPayload.right_device,
                right_port: parsedPayload.right_port,
                cable_type: parsedPayload.cable_type,
                activation_logs: activationLogs
            }, "");
            return;
        }

        if (operationType === "configure_pc_ip") {
            var pc = ipc.network().getDevice(parsedPayload.device_name);
            if (!pc) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + parsedPayload.device_name);
                return;
            }
            dispatchResultToWebView(webView, operationId, true, applyEndpointIpConfig(pc, parsedPayload, "FastEthernet0"), "");
            return;
        }

        if (operationType === "configure_endpoint_ip") {
            var endpoint = ipc.network().getDevice(parsedPayload.device_name);
            if (!endpoint) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + parsedPayload.device_name);
                return;
            }
            dispatchResultToWebView(webView, operationId, true, applyEndpointIpConfig(endpoint, parsedPayload, "FastEthernet0"), "");
            return;
        }

        if (operationType === "send_cli_commands") {
            var cliDevName = parsedPayload.device_name || parsedPayload.device;
            var dev = ipc.network().getDevice(cliDevName);
            if (!dev) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + cliDevName);
                return;
            }
            var dt = dev.getType();
            if (dt <= 1 || dt === 16) {
                dev.skipBoot();
            }
            var commandSteps = parsedPayload.command_steps || [];
            if (commandSteps.length === 0 && parsedPayload.commands && parsedPayload.commands.length > 0) {
                var cliMode = parsedPayload.mode || "config";
                for (var ci = 0; ci < parsedPayload.commands.length; ci++) {
                    commandSteps.push({ command: String(parsedPayload.commands[ci]), mode: cliMode });
                }
            }
            var commandLogs = [];
            for (var i = 0; i < commandSteps.length; i++) {
                var step = commandSteps[i];
                var cmd = step.command;
                var modeHint = step.mode || "";
                var response = dev.enterCommand(cmd, modeHint);
                commandLogs.push({
                    command: cmd,
                    mode: modeHint,
                    response: response
                });
            }
            dispatchResultToWebView(webView, operationId, true, {
                sent: commandSteps.length,
                device_name: cliDevName,
                command_logs: commandLogs
            }, "");
            return;
        }

        if (operationType === "prepare_device_modules") {
            var target = ipc.network().getDevice(parsedPayload.device_name);
            if (!target) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + parsedPayload.device_name);
                return;
            }
            var prepResult = prepareModulesOnDevice(target, parsedPayload.physical_modules || []);
            dispatchResultToWebView(webView, operationId, true, {
                device_name: parsedPayload.device_name,
                module_results: prepResult
            }, "");
            return;
        }

        if (operationType === "ping") {
            var pingTrace = [];
            var sourceName = parsedPayload.source_device;
            var pingDevice = ipc.network().getDevice(sourceName);
            if (!pingDevice) {
                dispatchResultToWebView(webView, operationId, false, {}, "Source device not found: " + sourceName);
                return;
            }
            pingTrace.push("source resolved: " + sourceName);

            var destIp = parsedPayload.destination_ip;
            var destDevName = parsedPayload.destination_device;
            if (!destIp && destDevName) {
                var destDev = ipc.network().getDevice(destDevName);
                if (!destDev) {
                    dispatchResultToWebView(webView, operationId, false, {}, "Destination device not found: " + destDevName);
                    return;
                }
                destIp = resolveDeviceIp(destDev, parsedPayload.destination_port);
                if (!destIp) {
                    dispatchResultToWebView(webView, operationId, false, {}, "Could not resolve IP from destination device: " + destDevName);
                    return;
                }
                pingTrace.push("destination IP " + destIp + " resolved from device " + destDevName);
            } else if (destIp) {
                pingTrace.push("using explicit destination_ip: " + destIp);
            } else {
                dispatchResultToWebView(webView, operationId, false, {}, "Ping requires destination_device or destination_ip");
                return;
            }

            if (destDevName) {
                var simplePduWidget = ipc.appWindow().getUserCreatedPDU();
                if (simplePduWidget) {
                    pingTrace.push("simple PDU mode selected");
                    try {
                        simplePduWidget.registerEvent("simplePduAdded", null, onSimplePduAdded);
                    } catch (error) {
                    }
                    pendingSimplePings[operationId] = {
                        webView: webView,
                        operation_id: operationId,
                        source_device: sourceName,
                        source_port: parsedPayload.source_port,
                        destination_device: destDevName,
                        destination_ip: destIp,
                        count: parsedPayload.count || 4,
                        trace: pingTrace,
                        created_at: nowMs()
                    };
                    pingTrace.push("calling addSimplePdu(" + sourceName + ", " + destDevName + ")");
                    var addPduResult = simplePduWidget.addSimplePdu(sourceName, destDevName);
                    pingTrace.push("addSimplePdu returned: " + String(addPduResult));
                    if (addPduResult !== 0) {
                        delete pendingSimplePings[operationId];
                        dispatchResultToWebView(webView, operationId, false, {}, "addSimplePdu failed: " + String(addPduResult));
                        return;
                    }
                    return;
                }
                pingTrace.push("simple PDU widget unavailable; falling back");
            }

            var pingCmd = "ping " + destIp;
            var pingCount = parsedPayload.count || 4;
            var pingTimeoutMs = parsedPayload.timeout_ms || 1000;
            var pingWaitMs = parsedPayload.wait_ms || 250;
            if (isHostPingDevice(pingDevice)) {
                pingTrace.push("host ping mode selected");
                pingTrace.push("entering command: " + pingCmd);
                try {
                    var directResponse = pingDevice.enterCommand(pingCmd, "");
                    var directOutput = extractCommandResponseText(directResponse);
                    var directReceived = extractPingReceivedCount(directOutput);
                    var directSent = extractPingSentCount(directOutput, pingCount);
                    var directSuccess = directReceived > 0 || directOutput.indexOf("Reply from") >= 0 || directOutput.indexOf("Success rate is") >= 0;
                    pingTrace.push("device.enterCommand completed");
                    dispatchResultToWebView(webView, operationId, true, {
                        source_device: sourceName,
                        source_port: parsedPayload.source_port,
                        destination_device: destDevName,
                        destination_ip: destIp,
                        sent: directSent,
                        received: directReceived,
                        total: directSent,
                        success: directSuccess,
                        output: directOutput,
                        trace: pingTrace,
                        finalized_via: "device_enter_command"
                    }, "");
                    return;
                } catch (error) {
                    pingTrace.push("device.enterCommand failed: " + String(error));
                    pingTrace.push("falling back to terminal mode");
                }
            }

            var terminalLine = getPingTerminalLine(pingDevice);
            if (!terminalLine) {
                dispatchResultToWebView(webView, operationId, false, {}, "No terminal line available for ping on device: " + sourceName);
                return;
            }
            var terminalKey = String(terminalLine.getOwnerDevice().getName()) + "|" + String(terminalLine.getName());
            pingTrace.push("terminal acquired: " + terminalKey);
            if (pendingTerminalPings[terminalKey]) {
                dispatchResultToWebView(webView, operationId, false, {}, "Another terminal ping is already running on device: " + sourceName);
                return;
            }
            var ctx = {
                webView: webView,
                operation_id: operationId,
                source_device: sourceName,
                source_port: parsedPayload.source_port,
                destination_device: destDevName,
                destination_ip: destIp,
                count: pingCount,
                output: "",
                completed: false,
                terminal_key: terminalKey,
                terminal_name: String(terminalLine.getName()),
                trace: pingTrace
            };
            pendingTerminalPings[terminalKey] = ctx;
            terminalLine.registerEvent("outputWritten", null, onTerminalPingOutputWritten);
            terminalLine.registerEvent("commandEnded", null, onTerminalPingCommandEnded);
            try {
                terminalLine.flush(200);
            } catch (error) {
            }
            pingTrace.push("entering command: " + pingCmd);
            terminalLine.enterCommand(pingCmd);

            var maxWaitMs = pingCount * (pingTimeoutMs + pingWaitMs) + 3000;
            try {
                terminalLine.flush(maxWaitMs);
            } catch (error) {
                pingTrace.push("flush error: " + String(error));
            }

            if (!ctx.completed) {
                pingTrace.push("commandEnded never fired; finalizing via flush fallback");
                cleanupTerminalPingHandlers(terminalLine);
                var fbOutput = ctx.output || "";
                var fbReceived = extractPingReceivedCount(fbOutput);
                var fbSent = extractPingSentCount(fbOutput, pingCount);
                var fbSuccess = fbReceived > 0 || fbOutput.indexOf("Reply from") >= 0 || fbOutput.indexOf("Success rate is") >= 0;
                ctx.completed = true;
                delete pendingTerminalPings[terminalKey];
                dispatchResultToWebView(webView, operationId, true, {
                    source_device: ctx.source_device,
                    source_port: ctx.source_port,
                    destination_device: ctx.destination_device,
                    destination_ip: ctx.destination_ip,
                    sent: fbSent,
                    received: fbReceived,
                    total: fbSent,
                    success: fbSuccess,
                    output: fbOutput,
                    trace: pingTrace,
                    finalized_via: "flush_fallback"
                }, "");
            }
            return;
        }

        if (operationType === "get_topology") {
            dispatchResultToWebView(webView, operationId, true, collectTopology(), "");
            return;
        }

        if (operationType === "clear_workspace") {
            dispatchResultToWebView(webView, operationId, true, clearWorkspace(), "");
            return;
        }

        if (operationType === "validate") {
            dispatchResultToWebView(webView, operationId, true, validateTopology(), "");
            return;
        }

        var advancedResult = executeAdvancedOperation(operationType, parsedPayload || {});
        if (advancedResult.handled) {
            dispatchResultToWebView(webView, operationId, advancedResult.ok, advancedResult.result || {}, advancedResult.error || "");
            return;
        }

        dispatchResultToWebView(webView, operationId, false, {}, "Unsupported operation type: " + operationType);
    } catch (error) {
        dispatchResultToWebView(webView, operationId, false, {}, String(error));
    }
}

function collectTopology() {
    var network = ipc.network();
    var devices = [];
    var links = [];
    var linkIndex = {};
    var visibleDeviceCount = 0;
    var hiddenDevices = [];
    var deviceCount = network.getDeviceCount();
    var rawLinkCount = network.getLinkCount();
    var i = 0;

    for (i = 0; i < deviceCount; i++) {
        var device = network.getDeviceAt(i);
        var ports = [];
        var devicePorts = device.getPorts();
        var p = 0;
        for (p = 0; p < devicePorts.length; p++) {
            ports.push(devicePorts[p]);
        }
        var deviceName = String(device.getName());
        var deviceModel = String(device.getModel());
        var isInfra = isInfrastructureDevice(deviceName, deviceModel, device.getType());
        if (isInfra) {
            hiddenDevices.push({
                name: deviceName,
                model: deviceModel,
                type: device.getType()
            });
        } else {
            visibleDeviceCount += 1;
        }
        devices.push({
            name: deviceName,
            model: deviceModel,
            type: device.getType(),
            x: device.getXCoordinate(),
            y: device.getYCoordinate(),
            ports: ports,
            is_infrastructure: isInfra
        });
    }

    for (i = 0; i < rawLinkCount; i++) {
        var cable = network.getLinkAt(i);
        if (!cable) {
            continue;
        }
        addExtractedLink(links, linkIndex, readLinkEndpointsFromCable(cable));
    }

    for (i = 0; i < deviceCount; i++) {
        var scanDevice = network.getDeviceAt(i);
        var scanPorts = scanDevice.getPorts();
        var j = 0;
        for (j = 0; j < scanPorts.length; j++) {
            var scanPortName = scanPorts[j];
            var scanPort = null;
            var scanLink = null;
            try {
                scanPort = scanDevice.getPort(scanPortName);
                if (!scanPort) {
                    continue;
                }
                scanLink = scanPort.getLink();
                if (!scanLink) {
                    continue;
                }
            } catch (error) {
                continue;
            }
            addExtractedLink(links, linkIndex, readLinkEndpointsFromPort(scanDevice, scanPort, scanLink));
        }
    }

    var cleanedLinks = [];
    for (i = 0; i < links.length; i++) {
        cleanedLinks.push({
            left_device: links[i].left_device,
            left_port: links[i].left_port,
            right_device: links[i].right_device,
            right_port: links[i].right_port,
            connection_type: links[i].connection_type
        });
    }

    return {
        device_count: deviceCount,
        visible_device_count: visibleDeviceCount,
        link_count: cleanedLinks.length,
        raw_link_count: rawLinkCount,
        devices: devices,
        links: cleanedLinks,
        hidden_devices: hiddenDevices
    };
}

function nowMs() {
    return new Date().getTime();
}

function onPingProcessDone(src, args) {
    var pingId = "";
    try {
        pingId = String(src.getId());
    } catch (error) {
        pingId = "";
    }
    if (!pingId || !pendingPingOperations[pingId]) {
        return;
    }
    var context = pendingPingOperations[pingId];
    try {
        src.unregisterEvent("donePing", null, onPingProcessDone);
    } catch (error) {
    }
    try {
        dispatchResultToWebView(context.webView, context.operation_id, true, {
            source_device: context.source_device,
            source_port: context.source_port,
            destination_ip: context.destination_ip,
            sent: src.getSentCount(),
            received: src.getReceivedCount(),
            total: src.getTotalCount(),
            min_delay: src.getMinDelay(),
            max_delay: src.getMaxDelay(),
            last_delay: src.getLastDelay(),
            total_delay: src.getTotalDelay(),
            success: src.getReceivedCount() > 0
        }, "");
    } catch (error) {
        dispatchResultToWebView(context.webView, context.operation_id, false, {}, String(error));
    }
    delete pendingPingOperations[pingId];
}

function onSimplePduAdded(src, traffic) {
    var operationId = findPendingSimplePingOperation(traffic);
    if (!operationId) {
        return;
    }
    var context = pendingSimplePings[operationId];
    if (!context) {
        return;
    }
    var statusValue = safeTrafficStatus(traffic);
    var trace = context.trace || [];
    trace.push("simplePduAdded fired");
    trace.push("traffic status: " + statusValue);
    dispatchResultToWebView(context.webView, context.operation_id, true, {
        source_device: context.source_device,
        source_port: context.source_port,
        destination_device: context.destination_device,
        destination_ip: context.destination_ip,
        success: isTrafficStatusSuccessful(statusValue),
        traffic_status: statusValue,
        traffic_type: safeTrafficType(traffic),
        trace: trace,
        finalized_via: "simple_pdu"
    }, "");
    delete pendingSimplePings[operationId];
}

function getPingTerminalLine(device) {
    try {
        if (device.getCommandPrompt) {
            return device.getCommandPrompt();
        }
    } catch (error) {
    }
    try {
        if (device.getCommandLine) {
            return device.getCommandLine();
        }
    } catch (error) {
    }
    return null;
}

function findPendingSimplePingOperation(traffic) {
    var srcName = "";
    var dstName = "";
    try {
        srcName = String(traffic.getSourceDevice());
    } catch (error) {
        srcName = "";
    }
    try {
        dstName = String(traffic.getDestinationDevice());
    } catch (error) {
        dstName = "";
    }
    var operationId = "";
    for (operationId in pendingSimplePings) {
        if (!pendingSimplePings.hasOwnProperty(operationId)) {
            continue;
        }
        var ctx = pendingSimplePings[operationId];
        if (ctx.source_device === srcName && ctx.destination_device === dstName) {
            return operationId;
        }
    }
    return "";
}

function safeTrafficStatus(traffic) {
    try {
        return String(traffic.getStatus());
    } catch (error) {
        return "unknown";
    }
}

function safeTrafficType(traffic) {
    try {
        return String(traffic.getTrafficTypeString());
    } catch (error) {
        return "";
    }
}

function isTrafficStatusSuccessful(statusValue) {
    var normalized = String(statusValue).toLowerCase();
    return normalized === "successful" || normalized === "success" || normalized === "0";
}

function isHostPingDevice(device) {
    var model = "";
    var typeCode = -1;
    try {
        model = String(device.getModel());
    } catch (error) {
        model = "";
    }
    try {
        typeCode = device.getType();
    } catch (error) {
        typeCode = -1;
    }
    return (
        model === "PC-PT" ||
        model === "Laptop-PT" ||
        model === "Server-PT" ||
        typeCode === 8 ||
        typeCode === 9 ||
        typeCode === 18
    );
}

function extractCommandResponseText(response) {
    if (response === null || response === undefined) {
        return "";
    }
    if (typeof response === "string") {
        return response;
    }
    try {
        if (response.second !== undefined && response.second !== null) {
            return String(response.second);
        }
    } catch (error) {
    }
    try {
        return String(response);
    } catch (error) {
    }
    return "";
}

function onTerminalPingOutputWritten(src, newOutput, isDebug, cursorPositionFromEnd) {
    var terminalKey = String(src.getOwnerDevice().getName()) + "|" + String(src.getName());
    if (!pendingTerminalPings[terminalKey]) {
        return;
    }
    if (isDebug === true) {
        return;
    }
    pendingTerminalPings[terminalKey].output += String(newOutput);
}

function onTerminalPingCommandEnded(src, inputCommand, status) {
    var terminalKey = String(src.getOwnerDevice().getName()) + "|" + String(src.getName());
    if (!pendingTerminalPings[terminalKey]) {
        return;
    }
    var context = pendingTerminalPings[terminalKey];
    if (String(inputCommand).indexOf("ping ") !== 0) {
        return;
    }
    if (context.completed) {
        return;
    }
    cleanupTerminalPingHandlers(src);
    var output = context.output || "";
    var received = extractPingReceivedCount(output);
    var sent = extractPingSentCount(output, context.count);
    var success = received > 0 || output.indexOf("Reply from") >= 0 || output.indexOf("Success rate is") >= 0;
    var trace = context.trace || [];
    trace.push("commandEnded fired with status " + String(status));
    context.completed = true;
    dispatchResultToWebView(context.webView, context.operation_id, status === 0, {
        source_device: context.source_device,
        source_port: context.source_port,
        destination_device: context.destination_device,
        destination_ip: context.destination_ip,
        sent: sent,
        received: received,
        total: sent,
        success: success,
        command_status: status,
        output: output,
        trace: trace,
        finalized_via: "command_ended"
    }, status === 0 ? "" : "Ping command failed");
    delete pendingTerminalPings[terminalKey];
}

function resolveDeviceIp(device, portNameHint) {
    if (!device) {
        return null;
    }
    if (portNameHint) {
        try {
            var hintedPort = device.getPort(portNameHint);
            var hintedIp = hintedPort && hintedPort.getIpAddress ? String(hintedPort.getIpAddress()) : "";
            if (hintedIp && hintedIp !== "0.0.0.0") {
                return hintedIp;
            }
        } catch (error) {
        }
    }
    try {
        var portNames = device.getPorts();
        var i = 0;
        for (i = 0; i < portNames.length; i++) {
            var p = null;
            try {
                p = device.getPort(portNames[i]);
            } catch (error) {
                p = null;
            }
            if (!p || !p.getIpAddress) {
                continue;
            }
            var ip = String(p.getIpAddress());
            if (ip && ip !== "0.0.0.0") {
                return ip;
            }
        }
    } catch (error) {
    }
    return null;
}

function cleanupTerminalPingHandlers(terminalLine) {
    try {
        terminalLine.unregisterEvent("outputWritten", null, onTerminalPingOutputWritten);
    } catch (error) {
    }
    try {
        terminalLine.unregisterEvent("commandEnded", null, onTerminalPingCommandEnded);
    } catch (error) {
    }
}

function extractPingReceivedCount(output) {
    var successMarks = output.match(/!/g);
    if (successMarks && successMarks.length > 0) {
        return successMarks.length;
    }
    var replyMatches = output.match(/Reply from/g);
    if (replyMatches && replyMatches.length > 0) {
        return replyMatches.length;
    }
    var successRateMatch = output.match(/\((\d+)\/(\d+)\)/);
    if (successRateMatch && successRateMatch.length >= 3) {
        return parseInt(successRateMatch[1], 10);
    }
    return 0;
}

function extractPingSentCount(output, fallbackCount) {
    var successRateMatch = output.match(/\((\d+)\/(\d+)\)/);
    if (successRateMatch && successRateMatch.length >= 3) {
        return parseInt(successRateMatch[2], 10);
    }
    return fallbackCount || 4;
}

function isInfrastructureDevice(deviceName, deviceModel, deviceType) {
    if (deviceType === 45) {
        return true;
    }
    if (deviceModel === "Power Distribution Device") {
        return true;
    }
    if (deviceName.indexOf("Power Distribution Device") === 0) {
        return true;
    }
    return false;
}

function prepareModulesOnDevice(device, modulePlan) {
    var results = [];
    if (!modulePlan || modulePlan.length === 0) {
        return results;
    }

    var rootModule = device.getRootModule();
    var i = 0;
    for (i = 0; i < modulePlan.length; i++) {
        var item = modulePlan[i];
        var slotIndex = item.slot_index;
        var moduleId = item.module_id;
        var removed = false;
        var added = false;

        if (item.remove_existing === true) {
            try {
                rootModule.removeModuleAt(slotIndex);
                removed = true;
            } catch (error) {
                removed = false;
            }
        }

        if (moduleId && moduleId !== "remove_only" && moduleId !== "none" && moduleId !== "") {
            added = rootModule.addModuleAt(moduleId, slotIndex);
            if (added !== true) {
                throw "Failed to add module " + moduleId + " at slot " + slotIndex;
            }
        }

        results.push({
            module_id: moduleId || null,
            slot_index: slotIndex,
            removed_existing: removed,
            added: added
        });
    }

    try {
        device.skipBoot();
    } catch (error) {
    }

    return results;
}

function applyEndpointIpConfig(device, spec, defaultPortName) {
    var portName = spec.port || defaultPortName || "FastEthernet0";
    if (device.setDhcpFlag) {
        device.setDhcpFlag(spec.dhcp === true);
    }
    if (spec.dhcp === true) {
        return {
            configured: true,
            device_name: spec.device_name,
            port: portName,
            dhcp: true
        };
    }
    var port = device.getPort ? device.getPort(portName) : null;
    if (!port) {
        throw "Port not found: " + portName;
    }
    if (spec.ip_address && spec.subnet_mask && port.setIpSubnetMask) {
        port.setIpSubnetMask(spec.ip_address, spec.subnet_mask);
    }
    if (spec.default_gateway && port.setDefaultGateway) {
        port.setDefaultGateway(spec.default_gateway);
    }
    if (spec.dns_server && port.setDnsServerIp) {
        port.setDnsServerIp(spec.dns_server);
    }
    return {
        configured: true,
        device_name: spec.device_name,
        port: portName,
        dhcp: false
    };
}

function activateInterfaceIfSupported(deviceName, portName, supportsCli) {
    var logs = [];
    if (supportsCli !== true) {
        return logs;
    }
    if (!isActivatableInterface(portName)) {
        return logs;
    }

    var dev = ipc.network().getDevice(deviceName);
    if (!dev) {
        logs.push({
            device_name: deviceName,
            port: portName,
            action: "activate_interface",
            status: "skipped",
            message: "Device not found"
        });
        return logs;
    }

    try {
        dev.skipBoot();
    } catch (error) {
    }

    var steps = [
        { command: "end", mode: "" },
        { command: "enable", mode: "user" },
        { command: "configure terminal", mode: "enable" },
        { command: "interface " + portName, mode: "config" },
        { command: "no shutdown", mode: "config-if" },
        { command: "end", mode: "" }
    ];

    var i = 0;
    for (i = 0; i < steps.length; i++) {
        var step = steps[i];
        var response = dev.enterCommand(step.command, step.mode);
        logs.push({
            device_name: deviceName,
            port: portName,
            action: "activate_interface",
            command: step.command,
            mode: step.mode,
            response: response
        });
    }

    return logs;
}

function isActivatableInterface(portName) {
    return (
        portName.indexOf("GigabitEthernet") === 0 ||
        portName.indexOf("FastEthernet") === 0 ||
        portName.indexOf("Serial") === 0 ||
        portName.indexOf("Ethernet") === 0
    );
}

function hasLinkKey(links, key) {
    var i = 0;
    for (i = 0; i < links.length; i++) {
        if (links[i].key === key) {
            return true;
        }
    }
    return false;
}

function addExtractedLink(links, linkIndex, candidate) {
    if (!candidate) {
        return;
    }
    if (candidate.left_device === candidate.right_device) {
        return;
    }
    if (candidate.left_port === "" || candidate.right_port === "") {
        return;
    }
    if (linkIndex[candidate.key] || linkIndex[candidate.reverse_key]) {
        return;
    }
    links.push({
        key: candidate.key,
        left_device: candidate.left_device,
        left_port: candidate.left_port,
        right_device: candidate.right_device,
        right_port: candidate.right_port,
        connection_type: candidate.connection_type
    });
    linkIndex[candidate.key] = true;
    linkIndex[candidate.reverse_key] = true;
}

function readLinkEndpointsFromCable(cable) {
    var port1 = null;
    var port2 = null;
    try {
        port1 = cable.getPort1();
        port2 = cable.getPort2();
    } catch (error) {
        port1 = null;
        port2 = null;
    }
    if (!port1 || !port2) {
        return null;
    }
    return buildLinkRecord(port1.getOwnerDevice(), port1.getName(), port2.getOwnerDevice(), port2.getName(), cable.getConnectionType());
}

function readLinkEndpointsFromPort(device, port, link) {
    var remotePort = null;
    try {
        remotePort = link.getOtherPort(port);
    } catch (error) {
        remotePort = null;
    }
    if (!remotePort) {
        return null;
    }
    return buildLinkRecord(device, port.getName(), remotePort.getOwnerDevice(), remotePort.getName(), link.getConnectionType());
}

function buildLinkRecord(leftDevice, leftPortName, rightDevice, rightPortName, connectionType) {
    if (!leftDevice || !rightDevice) {
        return null;
    }
    var leftName = String(leftDevice.getName());
    var rightName = String(rightDevice.getName());
    var leftPort = String(leftPortName || "");
    var rightPort = String(rightPortName || "");
    return {
        key: leftName + "|" + leftPort + "|" + rightName + "|" + rightPort,
        reverse_key: rightName + "|" + rightPort + "|" + leftName + "|" + leftPort,
        left_device: leftName,
        left_port: leftPort,
        right_device: rightName,
        right_port: rightPort,
        connection_type: connectionType
    };
}

function executeAdvancedOperation(operationType, payload) {
    try {
        if (operationType === "discover_runtime_capabilities") {
            return handledSuccess(discoverRuntimeCapabilities(payload || {}));
        }
        if (operationType === "probe_device_creation") {
            return handledSuccess(probeDeviceCreation(payload || {}));
        }
        if (operationType === "configure_server_services") {
            return handledSuccess(configureAllServerServices(resolveNeoCampusProfile(payload), payload.services || []));
        }
        if (operationType === "configure_dhcp_service") {
            return handledSuccess(configureDhcpService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_dns_service") {
            return handledSuccess(configureDnsService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_mail_service") {
            return handledSuccess(configureMailService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_email_client") {
            return handledSuccess(configureEmailClientProfile(payload || {}));
        }
        if (operationType === "configure_web_service") {
            return handledSuccess(configureWebService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_ftp_service") {
            return handledSuccess(configureFtpService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_iot_service") {
            return handledSuccess(configureIotService(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_iot_server") {
            return handledSuccess(configureIotServerSpec(payload || {}));
        }
        if (operationType === "configure_wireless") {
            return handledSuccess(configureWireless(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "create_iot_devices") {
            return handledSuccess(createIoTDevices(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "register_iot_devices") {
            return handledSuccess(registerIoTDevices(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "configure_iot_device") {
            return handledSuccess(configureExistingIoTDevice(payload || {}));
        }
        if (operationType === "create_canvas_rectangles") {
            return handledSuccess(createCanvasRectangles(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "create_canvas_notes") {
            return handledSuccess(createCanvasNotes(resolveNeoCampusProfile(payload)));
        }
        if (operationType === "create_canvas_custom_notes") {
            return handledSuccess(createCanvasCustomNotes(payload || {}));
        }
        if (operationType === "validate_neocampus_topology") {
            return handledSuccess(validateNeoCampusTopology(resolveNeoCampusProfile(payload)));
        }
        return { handled: false };
    } catch (error) {
        return handledError(String(error));
    }
}

function handledSuccess(result) {
    return {
        handled: true,
        ok: true,
        result: result || {}
    };
}

function handledError(message) {
    return {
        handled: true,
        ok: false,
        result: {},
        error: message
    };
}

function resolveNeoCampusProfile(payload) {
    if (payload && payload.profile) {
        return payload.profile;
    }
    return {
        name: "neocampus_university_infrastructure",
        domain: "neocampus.edu",
        servers: {},
        wireless: { access_points: [], clients: [] },
        iot_devices: [],
        canvas: { areas: [] },
        vlans: []
    };
}

function probeDeviceCreation(payload) {
    var models = payload.models || [
        "AC", "Appliance", "Battery", "Bluetooth Speaker",
        "Carbon Monoxide Detector", "Ceiling Fan", "Coffee Maker",
        "Door", "Fan", "Garage Door", "Humidifier",
        "Lawn Sprinkler", "Light", "Motion Detector", "Music Player",
        "Old Car", "RFID Door", "RFID Reader", "Siren",
        "Smoke Detector", "Solar Panel", "Temperature Monitor",
        "Thermostat", "Water Drain", "Water Level Monitor",
        "Webcam", "Window"
    ];
    var typeCodes = payload.type_codes || [7, 8, 9, 17, 19, 20, 21, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40];
    var probeX = intOrDefault(payload.x, 50);
    var probeY = intOrDefault(payload.y, 50);
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var results = [];
    var workspaceMethods = describeObjectMethods(workspace);

    for (var i = 0; i < typeCodes.length; i++) {
        for (var j = 0; j < models.length; j++) {
            var typeCode = typeCodes[i];
            var model = models[j];
            var entry = { type_code: typeCode, model: model, success: false, actual_model: "", error: "" };
            try {
                var name = workspace.addDevice(typeCode, model, probeX, probeY);
                if (name) {
                    var d = ipc.network().getDevice(name);
                    if (d) {
                        entry.success = true;
                        entry.actual_model = String(d.getModel());
                        entry.actual_type = d.getType ? d.getType() : -1;
                        safeCall(workspace, "removeDevice", [name]);
                    }
                } else {
                    entry.error = "addDevice returned falsy";
                }
            } catch (e) {
                entry.error = String(e);
            }
            if (entry.success) {
                results.push(entry);
            }
        }
    }
    return {
        workspace_methods: workspaceMethods,
        successful_combinations: results,
        probed_type_codes: typeCodes,
        probed_models: models
    };
}

function discoverRuntimeCapabilities(payload) {
    var report = {
        workspace: describeObjectMethods(ipc.appWindow().getActiveWorkspace().getLogicalWorkspace()),
        bridge_version: BRIDGE_UI_VERSION,
        device: null
    };
    if (payload.device_name) {
        var device = ipc.network().getDevice(payload.device_name);
        if (device) {
            report.device = {
                name: String(device.getName()),
                model: String(device.getModel()),
                type: device.getType(),
                methods: describeObjectMethods(device),
                processes: inspectKnownProcesses(device)
            };
        }
    }
    return report;
}

function describeObjectMethods(target) {
    var methods = [];
    var key = "";
    if (!target) {
        return methods;
    }
    for (key in target) {
        try {
            if (typeof target[key] === "function") {
                methods.push(key);
            }
        } catch (error) {
        }
    }
    methods.sort();
    return methods;
}

function inspectKnownProcesses(device) {
    var processNames = [
        "DhcpServer",
        "DnsServer",
        "EmailServer",
        "SmtpServer",
        "Pop3Server",
        "HttpServer",
        "HttpsServer",
        "FtpServer",
        "IoeServer",
        "IoeUserManager",
        "WirelessServer",
        "WirelessClient",
        "EmailClient",
        "HttpClient",
        "FtpClient",
        "IoeClient"
    ];
    var report = [];
    var i = 0;
    for (i = 0; i < processNames.length; i++) {
        var process = getProcessForDevice(device, [processNames[i]]);
        report.push({
            name: processNames[i],
            available: !!process,
            methods: process ? describeObjectMethods(process) : []
        });
    }
    return report;
}

function configureAllServerServices(profile, requestedServices) {
    var filter = {};
    var i = 0;
    var includeAll = !requestedServices || requestedServices.length === 0;
    var results = {};
    var manualSteps = [];
    var limitations = [];
    var success = true;

    for (i = 0; requestedServices && i < requestedServices.length; i++) {
        filter[String(requestedServices[i]).toLowerCase()] = true;
    }

    if (includeAll || filter.dhcp) {
        try { results.dhcp = configureDhcpService(profile); } catch (e) { results.dhcp = {service:"dhcp",success:false,manual_steps:["Configure DHCP manually: "+String(e)],limitations:[]}; }
    }
    if (includeAll || filter.dns) {
        try { results.dns = configureDnsService(profile); } catch (e) { results.dns = {service:"dns",success:false,manual_steps:["Configure DNS manually: "+String(e)],limitations:[]}; }
    }
    if (includeAll || filter.mail) {
        try { results.mail = configureMailService(profile); } catch (e) { results.mail = {service:"mail",success:false,manual_steps:["Configure Mail manually: "+String(e)],limitations:[]}; }
    }
    if (includeAll || filter.web) {
        try { results.web = configureWebService(profile); } catch (e) { results.web = {service:"web",success:false,manual_steps:["Configure Web manually: "+String(e)],limitations:[]}; }
    }
    if (includeAll || filter.ftp) {
        try { results.ftp = configureFtpService(profile); } catch (e) { results.ftp = {service:"ftp",success:false,manual_steps:["Configure FTP manually: "+String(e)],limitations:[]}; }
    }
    if (includeAll || filter.iot) {
        try { results.iot = configureIotService(profile); } catch (e) { results.iot = {service:"iot",success:false,manual_steps:["Configure IoT manually: "+String(e)],limitations:[]}; }
    }

    for (var name in results) {
        if (!results.hasOwnProperty(name)) {
            continue;
        }
        if (results[name].success !== true) {
            success = false;
        }
        manualSteps = manualSteps.concat(results[name].manual_steps || []);
        limitations = limitations.concat(results[name].limitations || []);
    }

    return {
        success: success,
        services: results,
        manual_steps: dedupeStrings(manualSteps),
        limitations: dedupeStrings(limitations)
    };
}

function configureDhcpService(profile) {
    var spec = profile.servers.dhcp;
    var result = {
        service: "dhcp",
        device_name: spec.device_name,
        success: false,
        enabled: false,
        pools: [],
        manual_steps: [
            "Open DHCP-SRV > Services > DHCP and confirm the required pools if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var dhcp = getProcessForDevice(device, ["DhcpServer"]);

    if (!dhcp) {
        result.limitations.push("DhcpServer process unavailable on " + spec.device_name + ". Configure DHCP pools manually in PT GUI > Services > DHCP.");
        return result;
    }

    dhcp.setEnable(true);
    result.enabled = safeBoolCall(dhcp, "isEnable");

    for (var i = 0; i < spec.pools.length; i++) {
        var poolSpec = spec.pools[i];
        ensureDhcpPool(dhcp, poolSpec);
        result.pools.push(readDhcpPoolState(dhcp, poolSpec));
    }

    result.success = result.enabled && everyItem(result.pools, "valid");
    return result;
}

function ensureDhcpPool(dhcp, poolSpec) {
    var pool = safeCall(dhcp, "getPool", [poolSpec.name]);
    if (!pool) {
        if (dhcp.addNewPool) {
            dhcp.addNewPool(
                poolSpec.name,
                poolSpec.gateway,
                poolSpec.dns_server,
                poolSpec.start_ip,
                poolSpec.subnet_mask,
                intOrDefault(poolSpec.max_users, 141),
                "",
                ""
            );
        } else if (dhcp.addPool) {
            dhcp.addPool(poolSpec.name);
        }
        pool = safeCall(dhcp, "getPool", [poolSpec.name]);
    }
    if (!pool) {
        throw "Failed to access DHCP pool " + poolSpec.name;
    }
    if (pool.setNetworkMask) {
        pool.setNetworkMask(poolSpec.network, poolSpec.subnet_mask);
    } else if (pool.setNetworkAddress) {
        pool.setNetworkAddress(poolSpec.network);
    }
    safeCall(pool, "setDefaultRouter", [poolSpec.gateway]);
    safeCall(pool, "setDnsServerIp", [poolSpec.dns_server]);
    safeCall(pool, "setStartIp", [poolSpec.start_ip]);
    safeCall(pool, "setEndIp", [poolSpec.end_ip]);
    safeCall(pool, "setMaxUsers", [intOrDefault(poolSpec.max_users, 141)]);
}

function readDhcpPoolState(dhcp, poolSpec) {
    var pool = safeCall(dhcp, "getPool", [poolSpec.name]);
    if (!pool) {
        return {
            name: poolSpec.name,
            exists: false,
            valid: false
        };
    }
    return {
        name: poolSpec.name,
        exists: true,
        gateway: safeStringCall(pool, "getDefaultRouter"),
        dns_server: safeStringCall(pool, "getDnsServerIp"),
        start_ip: safeStringCall(pool, "getStartIp"),
        end_ip: safeStringCall(pool, "getEndIp"),
        subnet_mask: safeStringCall(pool, "getSubnetMask"),
        max_users: safeNumberCall(pool, "getMaxUsers"),
        valid: (
            safeStringCall(pool, "getDefaultRouter") === poolSpec.gateway &&
            safeStringCall(pool, "getDnsServerIp") === poolSpec.dns_server &&
            safeStringCall(pool, "getStartIp") === poolSpec.start_ip &&
            safeStringCall(pool, "getEndIp") === poolSpec.end_ip
        )
    };
}

function configureDnsService(profile) {
    var spec = profile.servers.dns;
    var result = {
        service: "dns",
        device_name: spec.device_name,
        success: false,
        enabled: false,
        records: [],
        manual_steps: [
            "Open DNS-SRV > Services > DNS and confirm the listed host records if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var dns = requireProcess(device, ["DnsServer"]);

    dns.setEnable(true);
    result.enabled = safeBoolCall(dns, "isEnabled");

    for (var i = 0; i < spec.records.length; i++) {
        var record = spec.records[i];
        safeCall(dns, "addIpAddress", [record[0], record[1]]);
        result.records.push({
            hostname: record[0],
            ip: record[1],
            resolved_ip: safeStringCall(dns, "getIpAddOfDomain", [record[0]]),
            valid: safeStringCall(dns, "getIpAddOfDomain", [record[0]]) === record[1]
        });
    }

    result.success = result.enabled && everyItem(result.records, "valid");
    return result;
}

function configureMailService(profile) {
    var spec = profile.servers.mail;
    var result = {
        service: "mail",
        device_name: spec.device_name,
        success: false,
        smtp_enabled: false,
        pop3_enabled: false,
        domain: "",
        users: [],
        client_profile: null,
        manual_steps: [
            "Open MAIL-SRV > Services > EMAIL and confirm SMTP, POP3, domain, and account values if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var smtp = requireProcess(device, ["SmtpServer"]);
    var pop3 = requireProcess(device, ["Pop3Server"]);
    var emailServer = requireProcess(device, ["EmailServer"]);

    smtp.setEnable(true);
    pop3.setEnable(true);
    smtp.setServerDomainName(spec.domain);

    result.smtp_enabled = safeBoolCall(smtp, "isEnabled");
    result.pop3_enabled = safeBoolCall(pop3, "isEnabled");
    result.domain = safeStringCall(smtp, "getServerDomainName");

    for (var i = 0; i < spec.users.length; i++) {
        var userEntry = spec.users[i];
        if (!safeCall(emailServer, "addUser", [userEntry[0], userEntry[1]])) {
            safeCall(emailServer, "changePassword", [userEntry[0], userEntry[1]]);
        }
    }

    var accounts = safeCall(emailServer, "getAllEmailAcctAsStrings", []) || [];
    for (var j = 0; j < spec.users.length; j++) {
        var expected = spec.users[j][0] + ":" + spec.users[j][1];
        result.users.push({
            username: spec.users[j][0],
            exists: vectorContains(accounts, expected)
        });
    }

    result.client_profile = configureEmailClientProfile(spec.sample_client);
    if (!result.client_profile.success) {
        result.limitations.push("Packet Tracer EmailClient automation could not be verified on " + spec.sample_client.device_name + ".");
    }

    result.success = (
        result.smtp_enabled &&
        result.pop3_enabled &&
        result.domain === spec.domain &&
        everyItem(result.users, "exists") &&
        result.client_profile.success
    );
    return result;
}

function configureEmailClientProfile(spec) {
    var result = {
        device_name: spec.device_name,
        success: false,
        details: {},
        manual_steps: [
            "Open " + spec.device_name + " > Desktop > Email and set the NeoCampus mail profile if automation could not complete."
        ]
    };
    var device = ipc.network().getDevice(spec.device_name);
    if (!device) {
        return result;
    }
    var emailClient = getProcessForDevice(device, ["EmailClient"]);
    if (!emailClient || !emailClient.getEmailUser) {
        return result;
    }
    var emailUser = emailClient.getEmailUser();
    emailUser.setUser(spec.user);
    emailUser.setPassword(spec.password);
    if (emailUser.setName) {
        emailUser.setName(spec.user);
    }
    emailUser.setMailId(spec.mail_id);
    emailUser.setSmtpServer(spec.smtp_server);
    emailUser.setPop3Server(spec.pop3_server);
    result.details = {
        user: safeStringCall(emailUser, "getUser"),
        mail_id: safeStringCall(emailUser, "getMailId"),
        smtp_server: safeStringCall(emailUser, "getSmtpServer"),
        pop3_server: safeStringCall(emailUser, "getPop3Server")
    };
    result.success = (
        result.details.user === spec.user &&
        result.details.mail_id === spec.mail_id &&
        result.details.smtp_server === spec.smtp_server &&
        result.details.pop3_server === spec.pop3_server
    );
    return result;
}

function configureWebService(profile) {
    var spec = profile.servers.web;
    var expectedText = spec.expected_text || "NeoCampus University";
    var result = {
        service: "web",
        device_name: spec.device_name,
        success: false,
        http_enabled: false,
        https_enabled: false,
        page_matches: false,
        manual_steps: [
            "Open WEB-SRV > Services > HTTP and confirm HTTP/HTTPS plus page contents if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var httpServer = requireProcess(device, ["HttpServer"]);
    var httpsServer = getProcessForDevice(device, ["HttpsServer"]);

    httpServer.setEnable(true);
    var cleanPagePath = (spec.http_page_path || "index.html").replace(/^\/+/, "") || "index.html";
    try { httpServer.setPageContents(cleanPagePath, spec.http_content); } catch (e) {}
    try { httpServer.setPageContents("index.html", spec.http_content); } catch (e) {}
    result.http_enabled = safeBoolCall(httpServer, "isEnabled");
    result.page_matches = safeStringCall(httpServer, "getPage", [cleanPagePath]).indexOf(expectedText) >= 0
        || safeStringCall(httpServer, "getPage", ["index.html"]).indexOf(expectedText) >= 0;

    if (httpsServer && httpsServer.setHttpsEnable) {
        httpsServer.setHttpsEnable(true);
        result.https_enabled = safeBoolCall(httpsServer, "isHttpsEnabled");
    } else {
        result.limitations.push("HttpsServer process is unavailable on " + spec.device_name + ".");
    }

    result.success = result.http_enabled && result.page_matches;
    return result;
}

function configureFtpService(profile) {
    var spec = profile.servers.ftp;
    var result = {
        service: "ftp",
        device_name: spec.device_name,
        success: false,
        enabled: false,
        users: [],
        manual_steps: [
            "Open FTP-SRV > Services > FTP and confirm the listed user accounts if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var ftp = requireProcess(device, ["FtpServer"]);
    var manager = null;

    ftp.setEnabled(true);
    result.enabled = safeBoolCall(ftp, "isEnabled");
    manager = ftp.getFtpUserAccountManager();

    for (var i = 0; i < spec.users.length; i++) {
        var user = spec.users[i];
        if (manager.isExistingUser && manager.isExistingUser(user[0])) {
            safeCall(manager, "removeFtpUser", [user[0]]);
        }
        manager.addFtpUser(user[0], user[1], user[2]);
    }

    for (var j = 0; j < spec.users.length; j++) {
        result.users.push(readFtpUserState(manager, spec.users[j][0], spec.users[j][2]));
    }

    result.success = result.enabled && everyItem(result.users, "valid");
    return result;
}

function readFtpUserState(manager, username, expectedPerms) {
    var count = safeNumberCall(manager, "getUsersCount");
    var i = 0;
    for (i = 0; i < count; i++) {
        if (safeStringCall(manager, "getUsernameAt", [i]) === username) {
            var perms = safeStringCall(manager, "getPermissionAt", [i]);
            return {
                username: username,
                exists: true,
                permissions: perms,
                valid: perms === expectedPerms
            };
        }
    }
    return {
        username: username,
        exists: false,
        permissions: "",
        valid: false
    };
}

function configureIotService(profile) {
    var spec = profile.servers.iot;
    return configureIotServerSpec(spec);
}

function configureIotServerSpec(spec) {
    var result = {
        service: "iot",
        device_name: spec.device_name,
        success: false,
        account_validated: false,
        manager_methods: [],
        manual_steps: [
            "Open IOT-SRV > Services > IoT and confirm account and registration values if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    var manager = getProcessForDevice(device, ["IoeUserManager"]);
    var serverProcess = getProcessForDevice(device, ["IoeServer"]);

    if (serverProcess && serverProcess.setEnable) {
        serverProcess.setEnable(true);
    } else {
        result.limitations.push("IoeServer process does not expose enable/disable methods in the current API.");
    }

    if (manager && spec.account && spec.account.username) {
        result.manager_methods = describeObjectMethods(manager);
        attemptIoTUserCreation(manager, spec.account);
    } else if (manager) {
        result.manager_methods = describeObjectMethods(manager);
    } else {
        result.limitations.push("IoeUserManager process is unavailable on IOT-SRV.");
    }

    if (device.validateIoeUser && spec.account && spec.account.username) {
        result.account_validated = device.validateIoeUser(spec.account.username, spec.account.password) === true;
    }

    if (spec.account && spec.account.username && !result.account_validated) {
        result.limitations.push("IoT account creation could not be verified through validateIoeUser().");
    }

    result.success = (!!serverProcess) && (!spec.account || !spec.account.username || result.account_validated === true);
    return result;
}

function attemptIoTUserCreation(manager, account) {
    var candidates = [
        { name: "addUser", args: [account.username, account.password] },
        { name: "createUser", args: [account.username, account.password] },
        { name: "addAccount", args: [account.username, account.password] },
        { name: "setUser", args: [account.username, account.password] },
        { name: "updateAllAccounts", args: [account.username + ":" + account.password + ";"] }
    ];
    for (var i = 0; i < candidates.length; i++) {
        if (manager[candidates[i].name]) {
            safeCall(manager, candidates[i].name, candidates[i].args);
        }
    }
}

function configureWireless(profile) {
    var spec = profile.wireless;
    var result = {
        success: false,
        access_points: [],
        clients: [],
        manual_steps: [
            "If AP or client placement fails, add them from the Packet Tracer wireless or end-device palette and re-run configuration."
        ],
        limitations: []
    };

    for (var i = 0; i < spec.access_points.length; i++) {
        result.access_points.push(configureAccessPoint(spec.access_points[i]));
    }
    for (var j = 0; j < spec.clients.length; j++) {
        result.clients.push(configureWirelessClient(spec.clients[j]));
    }

    if (!everyItem(result.access_points, "success")) {
        result.limitations.push("One or more access points could not be placed or configured through the API.");
    }
    if (!everyItem(result.clients, "success")) {
        result.limitations.push("One or more wireless clients could not be fully configured through the API.");
    }

    result.success = everyItem(result.access_points, "success") && everyItem(result.clients, "success");
    return result;
}

function configureAccessPoint(spec) {
    var result = {
        name: spec.name,
        success: false,
        created: false,
        connected: false,
        ssid: "",
        auth_type: null,
        encrypt_type: null,
        access_point_port: "",
        manual_steps: [
            "Place " + spec.name + ", connect it to " + spec.switch_name + " " + spec.switch_port + ", and set SSID/security values if automation could not complete."
        ]
    };
    var ensured = ensureDeviceFromCandidates(spec);
    var device = ensured.device;
    result.created = ensured.created;
    if (!device) {
        return result;
    }

    result.access_point_port = choosePrimaryWiredPort(device);
    if (result.access_point_port) {
        result.connected = ensureLink(spec.name, result.access_point_port, spec.switch_name, spec.switch_port, "copper_straight_through");
    }

    var process = getProcessForDevice(device, ["WirelessServer"]);
    if (!process) {
        return result;
    }

    safeCall(process, "setNetworkType", [3]);
    safeCall(process, "setSsid", [spec.ssid]);
    safeCall(process, "setAuthenType", [4]);
    safeCall(process, "setEncryptType", [4]);
    safeCall(process, "setSsidBrdCastEnabled", [true]);
    safeCall(process, "resetAllAssociations", []);
    var wpa = safeCall(process, "getWpaProcess", []);
    if (wpa) {
        safeCall(wpa, "setKey", [spec.password]);
        safeCall(wpa, "setPasswd", [spec.password]);
    }

    result.ssid = safeStringCall(process, "getSsid");
    result.auth_type = safeNumberCall(process, "getAuthenType");
    result.encrypt_type = safeNumberCall(process, "getEncryptType");
    result.success = (
        result.connected === true &&
        result.ssid === spec.ssid &&
        result.auth_type === 4 &&
        result.encrypt_type === 4
    );
    return result;
}

function configureWirelessClient(spec) {
    var password = spec.password || (spec.preferred_ssid === "NeoCampus-Guest" ? "GuestWiFi123" : "StudentWiFi123");
    var result = {
        name: spec.name,
        success: false,
        created: false,
        ssid: "",
        associated_ap_mac: "",
        manual_steps: [
            "Place " + spec.name + " and join SSID " + spec.preferred_ssid + " manually if automation could not complete."
        ]
    };
    var ensured = ensureDeviceFromCandidates(spec);
    var device = ensured.device;
    result.created = ensured.created;
    if (!device) {
        return result;
    }

    var process = getProcessForDevice(device, ["WirelessClient"]);
    if (!process) {
        return result;
    }

    if (process.setCurrentProfileStringIPs) {
        process.setCurrentProfileStringIPs(spec.name + "-PROFILE", spec.preferred_ssid, 3, "", 4, 4, "", "", password, true, false, "", "", "", "");
    }
    safeCall(process, "setNetworkType", [3]);
    safeCall(process, "setSsid", [spec.preferred_ssid]);
    safeCall(process, "setAuthenType", [4]);
    safeCall(process, "setEncryptType", [4]);
    var wpa = safeCall(process, "getWpaProcess", []);
    if (wpa) {
        safeCall(wpa, "setKey", [password]);
        safeCall(wpa, "setPasswd", [password]);
    }
    safeCall(process, "resetAllAssociations", []);

    result.ssid = safeStringCall(process, "getSsid");
    result.associated_ap_mac = safeStringCall(process, "getCurrentApMac");
    result.success = result.ssid === spec.preferred_ssid;
    return result;
}

function createIoTDevices(profile) {
    var result = {
        success: false,
        devices: [],
        manual_steps: [
            "If IoT device placement fails, place the required devices from the Packet Tracer IoT palette and re-run registration."
        ],
        limitations: []
    };
    for (var i = 0; i < profile.iot_devices.length; i++) {
        result.devices.push(ensureIoTDevice(profile.iot_devices[i]));
    }
    result.success = everyItem(result.devices, "exists");
    if (!result.success) {
        result.limitations.push("One or more IoT models were not addable through workspace.addDevice with the available model candidates.");
    }
    return result;
}

function ensureIoTDevice(spec) {
    var ensured = ensureDeviceFromCandidates(spec);
    return {
        name: spec.name,
        exists: !!ensured.device,
        created: ensured.created,
        model: ensured.device ? String(ensured.device.getModel()) : ""
    };
}

function registerIoTDevices(profile) {
    var result = {
        success: false,
        registrations: [],
        manual_steps: [
            "Open each IoT device, point it to " + profile.servers.iot.registration_server + " or " + profile.servers.iot.registration_ip + ", and register with " + profile.servers.iot.account.username + " / " + profile.servers.iot.account.password + " if automation could not complete."
        ],
        limitations: []
    };
    var serverUrlHost = profile.servers.iot.registration_server;
    var serverUrlIp = profile.servers.iot.registration_ip;
    for (var i = 0; i < profile.iot_devices.length; i++) {
        var registration = configureExistingIoTDevice({
            device_name: profile.iot_devices[i].name,
            interface_name: profile.iot_devices[i].interface_name || "Wireless0",
            dhcp: String(profile.iot_devices[i].ip_mode || "dhcp").toLowerCase() !== "static",
            ip_address: profile.iot_devices[i].ip_address,
            subnet_mask: profile.iot_devices[i].subnet_mask,
            default_gateway: profile.iot_devices[i].default_gateway,
            dns_server: profile.iot_devices[i].dns_server,
            preferred_ssid: profile.iot_devices[i].preferred_ssid,
            wireless_password: profile.iot_devices[i].password,
            registration_mode: profile.iot_devices[i].registration_mode || "remote_server",
            registration_server: profile.iot_devices[i].registration_server || serverUrlHost,
            registration_ip: profile.iot_devices[i].registration_ip || serverUrlIp,
            registration_username: profile.iot_devices[i].registration_username || profile.servers.iot.account.username,
            registration_password: profile.iot_devices[i].registration_password || profile.servers.iot.account.password
        });
        if (registration.setup_remote_api !== true) {
            result.limitations.push("IoT registration could not be verified for " + profile.iot_devices[i].name + ".");
        }
        result.registrations.push(registration);
    }
    result.success = everyItem(result.registrations, "setup_remote_api");
    return result;
}

function configureExistingIoTDevice(spec) {
    var result = {
        name: spec.device_name,
        interface_name: spec.interface_name || "Wireless0",
        success: false,
        addressing_configured: false,
        wireless_configured: false,
        setup_remote_api: false,
        wireless_methods: [],
        registration_methods: [],
        manual_steps: [
            "Open " + spec.device_name + " > Config and verify IP, wireless, and IoT server settings if automation could not complete."
        ],
        limitations: []
    };
    var device = requireDevice(spec.device_name);
    if (spec.dhcp === true || (spec.ip_address && spec.subnet_mask)) {
        try {
            applyEndpointIpConfig(device, {
                device_name: spec.device_name,
                port: result.interface_name,
                dhcp: spec.dhcp === true,
                ip_address: spec.ip_address,
                subnet_mask: spec.subnet_mask,
                default_gateway: spec.default_gateway,
                dns_server: spec.dns_server
            }, result.interface_name);
            result.addressing_configured = true;
        } catch (error) {
            result.limitations.push("Addressing could not be fully configured: " + String(error));
        }
    }

    if (spec.preferred_ssid) {
        result.wireless_configured = configureIoTWirelessClient(device, spec, result);
    } else {
        result.wireless_configured = true;
    }

    if ((spec.registration_mode || "remote_server") === "remote_server") {
        result.setup_remote_api = attemptIoTClientRemoteRegistration(device, spec, result);
    } else if (spec.registration_mode === "none") {
        result.setup_remote_api = true;
    } else {
        result.limitations.push("Home Gateway registration automation is not verified in current API.");
    }

    result.success = result.addressing_configured && result.wireless_configured && result.setup_remote_api;
    return result;
}

function configureIoTWirelessClient(device, spec, result) {
    var process = getProcessForDevice(device, ["WirelessClient"]);
    if (!process) {
        result.limitations.push("WirelessClient process unavailable on " + spec.device_name + ".");
        return false;
    }
    result.wireless_methods = describeObjectMethods(process);
    var password = spec.wireless_password || "";
    if (process.setCurrentProfileStringIPs) {
        process.setCurrentProfileStringIPs(spec.device_name + "-PROFILE", spec.preferred_ssid, 3, "", 4, 4, "", "", password, true, false, "", "", "", "");
    }
    safeCall(process, "setNetworkType", [3]);
    safeCall(process, "setSsid", [spec.preferred_ssid]);
    safeCall(process, "setAuthenType", [4]);
    safeCall(process, "setEncryptType", [4]);
    var wpa = safeCall(process, "getWpaProcess", []);
    if (wpa) {
        safeCall(wpa, "setKey", [password]);
        safeCall(wpa, "setPasswd", [password]);
    }
    safeCall(process, "resetAllAssociations", []);
    return safeStringCall(process, "getSsid") === spec.preferred_ssid;
}

function attemptIoTClientRemoteRegistration(device, spec, result) {
    var client = getProcessForDevice(device, ["IoeClient"]);
    if (!client) {
        result.limitations.push("IoeClient process unavailable on " + spec.device_name + ".");
        return false;
    }
    result.registration_methods = describeObjectMethods(client);
    var serverUrl = chooseIoTRemoteUrl(spec.registration_server, spec.registration_ip);
    var configured = false;
    if (client.setupRemoteApi && serverUrl) {
        configured = client.setupRemoteApi(serverUrl) === true;
    }
    tryMethodCandidates(client, ["setUserName", "setUsername", "setUser", "setLoginName"], [spec.registration_username || ""]);
    tryMethodCandidates(client, ["setPasswd", "setPassword", "setKey"], [spec.registration_password || ""]);
    if (!configured) {
        configured = tryMethodCandidates(client, ["register", "login", "connect", "startRegistration"], []);
    }
    return configured;
}

function chooseIoTRemoteUrl(hostName, ipAddress) {
    if (hostName) {
        return String(hostName).indexOf("http") === 0 ? String(hostName) : "http://" + String(hostName);
    }
    if (ipAddress) {
        return "http://" + String(ipAddress);
    }
    return "";
}

function tryMethodCandidates(target, methodNames, args) {
    for (var i = 0; i < methodNames.length; i++) {
        if (target[methodNames[i]]) {
            var response = safeCall(target, methodNames[i], args || []);
            if (response === true || response === 1 || response === "true") {
                return true;
            }
        }
    }
    return false;
}

function createCanvasRectangles(profile) {
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var result = {
        success: false,
        rectangle_api_available: !!workspace.drawRect,
        used_outline_fallback: false,
        shapes: [],
        manual_steps: [
            "If native filled rectangles are still required, place them manually from the drawing tools because the scripting API does not expose drawRect in the documented runtime."
        ],
        limitations: []
    };
    for (var i = 0; i < profile.canvas.areas.length; i++) {
        result.shapes.push(createCanvasAreaShape(workspace, normalizeCanvasArea(profile.canvas.areas[i]), result));
    }
    result.success = result.shapes.length === profile.canvas.areas.length;
    if (!result.rectangle_api_available) {
        result.limitations.push("LogicalWorkspace exposes note and line drawing in the documented API, but not a native rectangle creation method.");
    }
    return result;
}

function createCanvasAreaShape(workspace, area, aggregateResult) {
    if (workspace.drawRect) {
        return {
            area_name: area.name,
            shape_mode: "rectangle",
            id: workspace.drawRect(area.start_x, area.start_y, area.end_x, area.end_y, area.layer, area.color[0], area.color[1], area.color[2], area.name)
        };
    }
    aggregateResult.used_outline_fallback = true;
    return {
        area_name: area.name,
        shape_mode: "outline",
        ids: drawRectangleOutline(workspace, area)
    };
}

function drawRectangleOutline(workspace, area) {
    var ids = [];
    ids.push(workspace.drawLine(area.start_x, area.start_y, area.end_x, area.start_y, area.layer, 2, area.color[0], area.color[1], area.color[2]));
    ids.push(workspace.drawLine(area.end_x, area.start_y, area.end_x, area.end_y, area.layer, 2, area.color[0], area.color[1], area.color[2]));
    ids.push(workspace.drawLine(area.end_x, area.end_y, area.start_x, area.end_y, area.layer, 2, area.color[0], area.color[1], area.color[2]));
    ids.push(workspace.drawLine(area.start_x, area.end_y, area.start_x, area.start_y, area.layer, 2, area.color[0], area.color[1], area.color[2]));
    return ids;
}

function createCanvasNotes(profile) {
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var notes = buildAreaNotesFromProfile(profile);
    var result = {
        success: false,
        notes: [],
        manual_steps: []
    };
    for (var i = 0; i < notes.length; i++) {
        var noteId = workspace.addNote(notes[i].x, notes[i].y, notes[i].layer, notes[i].text);
        result.notes.push({
            area_name: notes[i].area_name,
            id: noteId,
            x: notes[i].x,
            y: notes[i].y,
            layer: notes[i].layer,
            text: safeStringCall(workspace, "getCanvasNoteText", [noteId]),
            valid: safeStringCall(workspace, "getCanvasNoteText", [noteId]) === notes[i].text
        });
    }
    result.success = everyItem(result.notes, "valid");
    return result;
}

function createCanvasCustomNotes(payload) {
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var inputNotes = payload && payload.notes ? payload.notes : [];
    var result = {
        success: false,
        notes: [],
        manual_steps: []
    };
    for (var i = 0; i < inputNotes.length; i++) {
        var spec = inputNotes[i] || {};
        var text = String(spec.text || "");
        var x = intOrDefault(spec.x, 20);
        var y = intOrDefault(spec.y, 20);
        var layer = intOrDefault(spec.layer, 1001);
        var noteId = workspace.addNote(x, y, layer, text);
        result.notes.push({
            name: String(spec.name || ""),
            id: noteId,
            x: x,
            y: y,
            layer: layer,
            text: safeStringCall(workspace, "getCanvasNoteText", [noteId]),
            valid: safeStringCall(workspace, "getCanvasNoteText", [noteId]) === text
        });
    }
    result.success = everyItem(result.notes, "valid");
    return result;
}

function buildAreaNotesFromProfile(profile) {
    var notes = [];
    for (var i = 0; i < profile.canvas.areas.length; i++) {
        var area = normalizeCanvasArea(profile.canvas.areas[i]);
        var vlan = findProfileVlanForArea(profile, area.name);
        notes.push({
            area_name: area.name,
            x: getCanvasNoteX(area),
            y: getCanvasNoteY(area),
            layer: getCanvasNoteLayer(area),
            text: area.note_lines && area.note_lines.length ? area.note_lines.join("\n") : (vlan ? [
                "AREA: " + (vlan.area_name || area.name),
                "VLAN: " + vlan.vlan_id,
                "Network: " + (vlan.network || vlan.cidr),
                "Mask: " + vlan.subnet_mask,
                "Gateway: " + vlan.gateway,
                "DHCP Range: " + (vlan.dhcp_range || vlan.dhcp_pool || "Static only"),
                "Reserved IPs: " + (vlan.reserved_ips || "None"),
                "Static IPs: " + joinOrDefault(vlan.static_ips, "None"),
                "Devices: " + joinOrDefault(vlan.devices, "None"),
                "Purpose: " + (vlan.purpose || "Campus segment"),
                "Restrictions: " + joinOrDefault(vlan.restrictions, "None")
            ].join("\n") : buildGeneralAreaNote(area.name))
        });
    }
    return notes;
}

function normalizeCanvasArea(area) {
    var normalized = {};
    var key = "";
    for (key in area) {
        normalized[key] = area[key];
    }
    normalized.start_x = intOrDefault(area.start_x, 20);
    normalized.start_y = intOrDefault(area.start_y, 20);
    normalized.end_x = intOrDefault(area.end_x, normalized.start_x + 120);
    normalized.end_y = intOrDefault(area.end_y, normalized.start_y + 120);
    normalized.layer = intOrDefault(area.layer, 1);
    normalized.note_layer = intOrDefault(area.note_layer, normalized.layer + 1000);
    normalized.note_x = intOrDefault(area.note_x, normalized.start_x + 15);
    normalized.note_y = intOrDefault(area.note_y, normalized.start_y + 15);
    return normalized;
}

function getCanvasNoteX(area) {
    return intOrDefault(area.note_x, intOrDefault(area.start_x, 20) + 15);
}

function getCanvasNoteY(area) {
    return intOrDefault(area.note_y, intOrDefault(area.start_y, 20) + 15);
}

function getCanvasNoteLayer(area) {
    return intOrDefault(area.note_layer, intOrDefault(area.layer, 1) + 1000);
}

function findProfileVlanForArea(profile, areaName) {
    var match = String(areaName).match(/VLAN\s+(\d+)/i);
    var vlanId = match ? parseInt(match[1], 10) : null;
    for (var i = 0; i < profile.vlans.length; i++) {
        if (vlanId !== null && profile.vlans[i].vlan_id === vlanId) {
            return profile.vlans[i];
        }
        if (profile.vlans[i].area_name && String(areaName).indexOf(profile.vlans[i].area_name) >= 0) {
            return profile.vlans[i];
        }
    }
    return null;
}

function joinOrDefault(values, fallbackValue) {
    if (!values || values.length === 0) {
        return fallbackValue;
    }
    return values.join(", ");
}

function buildGeneralAreaNote(areaName) {
    if (areaName === "Internet / ISP Area") {
        return [
            "Area: Internet / ISP Area",
            "Purpose: External routing and Internet simulation",
            "Restrictions: Internal VLANs reached only through EDGE-R"
        ].join("\n");
    }
    if (areaName === "Edge Security Area") {
        return [
            "Area: Edge Security Area",
            "Purpose: NAT boundary and upstream default routing",
            "Restrictions: Security policy enforced at EDGE-R"
        ].join("\n");
    }
    if (areaName === "Core Layer") {
        return [
            "Area: Core Layer",
            "Purpose: Inter-VLAN routing and campus aggregation",
            "Restrictions: Transit and infrastructure only"
        ].join("\n");
    }
    return areaName;
}

function validateNeoCampusTopology(profile) {
    var topology = collectTopology();
    var validation = profile.validation || {};
    var findings = [];
    var serviceChecks = configureAllServerServices(profile, ["dhcp", "dns", "mail", "web", "ftp", "iot"]).services;
    var wirelessChecks = inspectWirelessState(profile);
    var iotChecks = inspectIoTState(profile);
    var noteChecks = inspectCanvasNotes(profile);
    var deviceChecks = inspectRequiredDevices(profile);
    var dhcpLeaseTest = inspectDhcpLease(
        validation.dhcp_test ? validation.dhcp_test.device_name : "STUD-PC1",
        validation.dhcp_test ? validation.dhcp_test.expected_gateway : "10.10.30.1"
    );
    var webTest = inspectWebTest(
        validation.web_test ? validation.web_test.device_name : "ADMIN-PC1",
        validation.web_test ? validation.web_test.url : "http://www.neocampus.edu/index.html",
        validation.web_test ? validation.web_test.expected_text : "NeoCampus University"
    );
    var aclNatCheck = inspectAclAndNatState(profile);

    findings = findings.concat(deviceChecks.findings);
    findings = findings.concat(flattenServiceFindings(serviceChecks));
    findings = findings.concat(wirelessChecks.findings);
    findings = findings.concat(iotChecks.findings);
    findings = findings.concat(noteChecks.findings);
    findings.push(dhcpLeaseTest);
    findings.push(webTest.dns_finding);
    findings.push(webTest.web_finding);
    findings.push(aclNatCheck.nat_finding);
    findings.push(aclNatCheck.acl_finding);
    findings.push({
        check: "email_test_passed",
        status: serviceChecks.mail && serviceChecks.mail.client_profile && serviceChecks.mail.client_profile.success ? "success" : "warning",
        message: serviceChecks.mail && serviceChecks.mail.client_profile && serviceChecks.mail.client_profile.success ? "Email client profile configured" : "Email send/receive automation was not fully testable through the current bridge."
    });
    findings.push({
        check: "ftp_test_passed",
        status: "warning",
        message: "FTP service and accounts were validated, but end-to-end FTP client transfer was not executed through a documented PT client API path."
    });

    return {
        profile_name: profile.name,
        topology_summary: {
            device_count: topology.device_count,
            link_count: topology.link_count
        },
        findings: findings,
        complete: everyFindingSuccessful(findings)
    };
}

function inspectRequiredDevices(profile) {
    var findings = [];
    var required = (profile.validation && profile.validation.required_devices) || [
        "DHCP-SRV", "DNS-SRV", "MAIL-SRV", "WEB-SRV", "FTP-SRV", "IOT-SRV",
        "CORE-SW1", "EDGE-R", "ISP-R", "SRV-SW"
    ];
    for (var i = 0; i < required.length; i++) {
        findings.push({
            check: "device_exists",
            subject: required[i],
            status: ipc.network().getDevice(required[i]) ? "success" : "error",
            message: ipc.network().getDevice(required[i]) ? "Device exists" : "Missing device"
        });
    }
    return { findings: findings };
}

function flattenServiceFindings(serviceChecks) {
    var findings = [];
    if (serviceChecks.dhcp) {
        findings.push({ check: "service_enabled", subject: "DHCP", status: serviceChecks.dhcp.enabled ? "success" : "error", message: serviceChecks.dhcp.enabled ? "DHCP enabled" : "DHCP disabled" });
        findings.push({ check: "service_configured", subject: "DHCP", status: serviceChecks.dhcp.success ? "success" : "error", message: serviceChecks.dhcp.success ? "DHCP pools configured" : "DHCP pools missing or invalid" });
    }
    if (serviceChecks.dns) {
        findings.push({ check: "service_enabled", subject: "DNS", status: serviceChecks.dns.enabled ? "success" : "error", message: serviceChecks.dns.enabled ? "DNS enabled" : "DNS disabled" });
        findings.push({ check: "records_exist", subject: "DNS", status: serviceChecks.dns.success ? "success" : "error", message: serviceChecks.dns.success ? "DNS records exist" : "DNS records missing or invalid" });
    }
    if (serviceChecks.mail) {
        findings.push({ check: "service_enabled", subject: "MAIL", status: serviceChecks.mail.smtp_enabled && serviceChecks.mail.pop3_enabled ? "success" : "error", message: serviceChecks.mail.smtp_enabled && serviceChecks.mail.pop3_enabled ? "SMTP and POP3 enabled" : "SMTP or POP3 disabled" });
        findings.push({ check: "records_exist", subject: "MAIL", status: serviceChecks.mail.success ? "success" : "warning", message: serviceChecks.mail.success ? "Mail users and profile configured" : "Mail users or client profile incomplete" });
    }
    if (serviceChecks.web) {
        findings.push({ check: "service_enabled", subject: "WEB", status: serviceChecks.web.http_enabled ? "success" : "error", message: serviceChecks.web.http_enabled ? "HTTP enabled" : "HTTP disabled" });
        findings.push({ check: "service_configured", subject: "WEB", status: serviceChecks.web.page_matches ? "success" : "error", message: serviceChecks.web.page_matches ? "Web page content updated" : "Web page content mismatch" });
    }
    if (serviceChecks.ftp) {
        findings.push({ check: "service_enabled", subject: "FTP", status: serviceChecks.ftp.enabled ? "success" : "error", message: serviceChecks.ftp.enabled ? "FTP enabled" : "FTP disabled" });
        findings.push({ check: "records_exist", subject: "FTP", status: serviceChecks.ftp.success ? "success" : "error", message: serviceChecks.ftp.success ? "FTP users configured" : "FTP users missing or invalid" });
    }
    if (serviceChecks.iot) {
        findings.push({ check: "service_configured", subject: "IOT", status: serviceChecks.iot.success ? "success" : "warning", message: serviceChecks.iot.success ? "IoT account validated" : "IoT account could not be fully validated through the API" });
    }
    return findings;
}

function inspectWirelessState(profile) {
    var findings = [];
    for (var i = 0; i < profile.wireless.access_points.length; i++) {
        var ap = ipc.network().getDevice(profile.wireless.access_points[i].name);
        var process = ap ? getProcessForDevice(ap, ["WirelessServer"]) : null;
        findings.push({
            check: "wireless_ssid_exists",
            subject: profile.wireless.access_points[i].name,
            status: process && safeStringCall(process, "getSsid") === profile.wireless.access_points[i].ssid ? "success" : "warning",
            message: process && safeStringCall(process, "getSsid") === profile.wireless.access_points[i].ssid ? "Wireless SSID configured" : "Wireless SSID not verified"
        });
    }
    return { findings: findings };
}

function inspectIoTState(profile) {
    var findings = [];
    for (var i = 0; i < profile.iot_devices.length; i++) {
        findings.push({
            check: "iot_device_exists",
            subject: profile.iot_devices[i].name,
            status: ipc.network().getDevice(profile.iot_devices[i].name) ? "success" : "warning",
            message: ipc.network().getDevice(profile.iot_devices[i].name) ? "IoT device exists" : "IoT device not present"
        });
    }
    return { findings: findings };
}

function inspectCanvasNotes(profile) {
    var findings = [];
    var notes = buildAreaNotesFromProfile(profile);
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var noteIds = safeCall(workspace, "getCanvasNoteIds", []) || [];
    for (var i = 0; i < notes.length; i++) {
        var matched = false;
        for (var j = 0; j < noteIds.length; j++) {
            if (safeStringCall(workspace, "getCanvasNoteText", [noteIds[j]]) === notes[i].text) {
                matched = true;
                break;
            }
        }
        findings.push({
            check: "canvas_note_exists",
            subject: notes[i].area_name,
            status: matched ? "success" : "warning",
            message: matched ? "Canvas note present" : "Canvas note missing"
        });
    }
    return { findings: findings };
}

function inspectDhcpLease(deviceName, expectedGateway) {
    var device = ipc.network().getDevice(deviceName);
    var port = device ? device.getPort("FastEthernet0") : null;
    var ipAddress = port ? safeStringCall(port, "getIpAddress") : "";
    var gateway = port ? safeStringCall(port, "getDefaultGateway") : "";
    var success = ipAddress !== "" && ipAddress !== "0.0.0.0" && gateway === expectedGateway;
    return {
        check: "dhcp_lease_test_passed",
        subject: deviceName,
        status: success ? "success" : "warning",
        message: success ? "DHCP lease detected on " + deviceName : "DHCP lease not confirmed on " + deviceName,
        ip_address: ipAddress,
        default_gateway: gateway
    };
}

function inspectWebTest(deviceName, url, expectedText) {
    var device = ipc.network().getDevice(deviceName);
    var httpClient = device ? getProcessForDevice(device, ["HttpClient"]) : null;
    var webSuccess = false;
    var dnsSuccess = false;
    var content = "";
    if (httpClient) {
        safeCall(httpClient, "setHttps", [false]);
        safeCall(httpClient, "go", [url]);
        content = safeStringCall(httpClient, "getLastPageContent");
        webSuccess = content.indexOf(expectedText || "NeoCampus University") >= 0;
        dnsSuccess = content !== "";
    }
    return {
        dns_finding: {
            check: "dns_resolution_test_passed",
            subject: deviceName,
            status: dnsSuccess ? "success" : "warning",
            message: dnsSuccess ? "Hostname-based HTTP request resolved" : "DNS resolution could not be confirmed through HttpClient"
        },
        web_finding: {
            check: "web_test_passed",
            subject: deviceName,
            status: webSuccess ? "success" : "warning",
            message: webSuccess ? "Web content retrieved successfully" : "Web content did not match expected portal page"
        }
    };
}

function inspectAclAndNatState() {
    var profile = arguments.length > 0 ? arguments[0] : null;
    var validation = profile && profile.validation ? profile.validation : {};
    var edgeName = validation.nat_device || "EDGE-R";
    var natNeedle = validation.nat_expect_text || "ip nat inside source list 1 interface GigabitEthernet0/1 overload";
    var coreName = validation.acl_device || "CORE-SW1";
    var aclNeedles = validation.acl_expect_texts || ["ip access-group GUEST-IN in", "ip access-group STUDENTS-IN in"];
    var natFinding = {
        check: "nat_configured",
        status: "warning",
        message: "NAT state could not be confirmed"
    };
    var aclFinding = {
        check: "acl_applied",
        status: "warning",
        message: "ACL state could not be confirmed"
    };
    var edge = ipc.network().getDevice(edgeName);
    var core = ipc.network().getDevice(coreName);
    if (edge) {
        var edgeOutput = extractCommandResponseText(edge.enterCommand("show running-config", ""));
        if (edgeOutput.indexOf(natNeedle) >= 0) {
            natFinding.status = "success";
            natFinding.message = "NAT overload configuration found on " + edgeName;
        }
    }
    if (core) {
        var coreOutput = extractCommandResponseText(core.enterCommand("show running-config", ""));
        var hasAllAclNeedles = true;
        for (var i = 0; i < aclNeedles.length; i++) {
            if (coreOutput.indexOf(aclNeedles[i]) < 0) {
                hasAllAclNeedles = false;
                break;
            }
        }
        if (hasAllAclNeedles) {
            aclFinding.status = "success";
            aclFinding.message = "Expected ACL attachments found on " + coreName;
        }
    }
    return {
        nat_finding: natFinding,
        acl_finding: aclFinding
    };
}

function everyFindingSuccessful(findings) {
    for (var i = 0; i < findings.length; i++) {
        if (findings[i].status !== "success") {
            return false;
        }
    }
    return true;
}

function expandCandidateModels(models) {
    var expanded = [];
    var seen = {};
    for (var i = 0; i < models.length; i++) {
        var m = models[i];
        var variants = [
            m,
            m.replace(/ /g, ""),
            m.replace(/ /g, "_"),
            m.replace(/ /g, "-"),
            m.charAt(0).toUpperCase() + m.slice(1).toLowerCase(),
            m.toLowerCase(),
            m.toUpperCase()
        ];
        for (var v = 0; v < variants.length; v++) {
            var vt = variants[v];
            if (vt && !seen[vt]) {
                seen[vt] = true;
                expanded.push(vt);
            }
        }
    }
    return expanded;
}

function ensureDeviceFromCandidates(spec) {
    var device = ipc.network().getDevice(spec.name);
    if (device) {
        return { device: device, created: false };
    }

    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var typeCodes = spec.candidate_type_codes || [];
    var models = expandCandidateModels(spec.candidate_models || []);
    for (var i = 0; i < typeCodes.length; i++) {
        for (var j = 0; j < models.length; j++) {
            try {
                var originalName = workspace.addDevice(typeCodes[i], models[j], spec.x, spec.y);
                if (originalName) {
                    device = ipc.network().getDevice(originalName);
                    if (device) {
                        device.setName(spec.name);
                        try {
                            device.skipBoot();
                        } catch (error) {
                        }
                        return { device: device, created: true };
                    }
                }
            } catch (error) {
            }
        }
    }

    return { device: null, created: false };
}

function choosePrimaryWiredPort(device) {
    var ports = device.getPorts();
    for (var i = 0; i < ports.length; i++) {
        if (String(ports[i]).indexOf("FastEthernet") === 0 || String(ports[i]).indexOf("GigabitEthernet") === 0 || String(ports[i]).indexOf("Ethernet") === 0) {
            return String(ports[i]);
        }
    }
    return ports.length > 0 ? String(ports[0]) : "";
}

function ensureLink(leftDeviceName, leftPortName, rightDeviceName, rightPortName, cableType) {
    var leftDevice = ipc.network().getDevice(leftDeviceName);
    if (!leftDevice) {
        return false;
    }
    try {
        var port = leftDevice.getPort(leftPortName);
        var link = port ? port.getLink() : null;
        if (link) {
            var remotePort = link.getOtherPort(port);
            if (remotePort && String(remotePort.getOwnerDevice().getName()) === rightDeviceName && String(remotePort.getName()) === rightPortName) {
                return true;
            }
        }
    } catch (error) {
    }
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    return workspace.createLink(leftDeviceName, leftPortName, rightDeviceName, rightPortName, LINK_TYPES[cableType]) === true;
}

function getProcessForDevice(device, candidateNames) {
    for (var i = 0; i < candidateNames.length; i++) {
        try {
            var process = device.getProcess(candidateNames[i]);
            if (process) {
                return process;
            }
        } catch (error) {
        }
    }
    return null;
}

function requireProcess(device, candidateNames) {
    var process = getProcessForDevice(device, candidateNames);
    if (!process) {
        throw "Required process missing on " + device.getName() + ": " + candidateNames.join(", ");
    }
    return process;
}

function requireDevice(deviceName) {
    var device = ipc.network().getDevice(deviceName);
    if (!device) {
        throw "Device not found: " + deviceName;
    }
    return device;
}

function safeCall(target, methodName, args) {
    try {
        if (target && target[methodName]) {
            return target[methodName].apply(target, args || []);
        }
    } catch (error) {
    }
    return null;
}

function safeStringCall(target, methodName, args) {
    var value = safeCall(target, methodName, args || []);
    if (value === null || value === undefined) {
        return "";
    }
    return String(value);
}

function safeNumberCall(target, methodName, args) {
    var value = safeCall(target, methodName, args || []);
    if (value === null || value === undefined || value === "") {
        return 0;
    }
    return parseInt(value, 10);
}

function safeBoolCall(target, methodName, args) {
    return safeCall(target, methodName, args || []) === true;
}

function everyItem(items, fieldName) {
    for (var i = 0; i < items.length; i++) {
        if (items[i][fieldName] !== true) {
            return false;
        }
    }
    return true;
}

function vectorContains(items, value) {
    for (var i = 0; i < items.length; i++) {
        if (String(items[i]) === value) {
            return true;
        }
    }
    return false;
}

function intOrDefault(value, fallbackValue) {
    var parsed = parseInt(value, 10);
    if (isNaN(parsed)) {
        return fallbackValue;
    }
    return parsed;
}

function dedupeStrings(items) {
    var result = [];
    var seen = {};
    for (var i = 0; i < items.length; i++) {
        var key = String(items[i]);
        if (!seen[key]) {
            seen[key] = true;
            result.push(key);
        }
    }
    return result;
}

function clearWorkspace() {
    var network = ipc.network();
    var workspace = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
    var removed = [];
    var loopGuard = 0;

    while (network.getDeviceCount() > 0 && loopGuard < 1000) {
        var device = network.getDeviceAt(0);
        var name = String(device.getName());
        if (workspace.removeDevice(name) !== true) {
            throw "Failed to remove device: " + name;
        }
        removed.push(name);
        loopGuard += 1;
    }

    return {
        removed_devices: removed,
        removed_count: removed.length,
        remaining_device_count: network.getDeviceCount()
    };
}

function validateTopology() {
    var topology = collectTopology();
    var findings = [];
    var seen = {};
    var i = 0;

    for (i = 0; i < topology.devices.length; i++) {
        var name = topology.devices[i].name;
        if (seen[name]) {
            findings.push({
                check: "duplicate_device_name",
                status: "error",
                message: "Duplicate device name: " + name
            });
        }
        seen[name] = true;
    }

    findings.push({
        check: "topology_snapshot",
        status: "success",
        message: "Topology snapshot collected",
        device_count: topology.device_count,
        link_count: topology.link_count
    });

    return {
        findings: findings,
        topology_summary: {
            device_count: topology.device_count,
            link_count: topology.link_count
        }
    };
}

function replyOk(webView, callbackFunc, operationId, result) {
    $wvca(webView, callbackFunc, operationId, true, JSON.stringify(result), "");
}

function replyError(webView, callbackFunc, operationId, errorMessage) {
    if (webView && callbackFunc) {
        $wvca(webView, callbackFunc, operationId, false, "{}", String(errorMessage));
    }
}

function dispatchResultToWebView(webView, operationId, ok, result, errorMessage) {
    var payload = {
        operation_id: operationId,
        ok: ok === true,
        result: result || {},
        error: errorMessage || ""
    };
    var json = JSON.stringify(payload)
        .replace(/\\/g, "\\\\")
        .replace(/'/g, "\\'")
        .replace(/\r/g, "\\r")
        .replace(/\n/g, "\\n");
    webView.evaluateJavaScriptAsync("window.__mcpBridgeOnResult('" + json + "');");
}
