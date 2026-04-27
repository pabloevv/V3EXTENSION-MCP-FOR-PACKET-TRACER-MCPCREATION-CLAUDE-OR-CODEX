var bridgeMenuUuid = "";
var bridgeWebView = null;
var bridgeWebViewId = "";
var BRIDGE_UI_VERSION = "2026-04-26-v3";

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
    "2950-24": 1, "2950T-24": 1, "2960-24TT": 1, "Switch-PT": 1, "Switch-PT-Empty": 1,
    "3560-24PS": 16, "3650-24PS": 16, "IE-2000": 16,
    "PC-PT": 8, "Laptop-PT": 18, "Server-PT": 9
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

    try {
        if (operationType === "get_device_count") {
            dispatchResultToWebView(webView, operationId, true, { device_count: ipc.network().getDeviceCount() }, "");
            return;
        }

        if (operationType === "add_device") {
            var deviceName = payload.device_name;
            var deviceModel = payload.device_model;
            var x = payload.x;
            var y = payload.y;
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
            dispatchResultToWebView(webView, operationId, true, { device_name: deviceName, original_name: originalName }, "");
            return;
        }

        if (operationType === "connect_devices") {
            var linkType = LINK_TYPES[payload.cable_type];
            if (linkType === undefined) {
                dispatchResultToWebView(webView, operationId, false, {}, "Unknown link type: " + payload.cable_type);
                return;
            }
            var ws = ipc.appWindow().getActiveWorkspace().getLogicalWorkspace();
            var ok = ws.createLink(payload.left_device, payload.left_port, payload.right_device, payload.right_port, linkType);
            if (ok !== true) {
                dispatchResultToWebView(webView, operationId, false, {}, "createLink failed");
                return;
            }
            dispatchResultToWebView(webView, operationId, true, {
                linked: true,
                left_device: payload.left_device,
                left_port: payload.left_port,
                right_device: payload.right_device,
                right_port: payload.right_port,
                cable_type: payload.cable_type
            }, "");
            return;
        }

        if (operationType === "configure_pc_ip") {
            var pc = ipc.network().getDevice(payload.device_name);
            if (!pc) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + payload.device_name);
                return;
            }
            var port = pc.getPort(payload.port || "FastEthernet0");
            if (!port) {
                dispatchResultToWebView(webView, operationId, false, {}, "Port not found: " + (payload.port || "FastEthernet0"));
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
            dispatchResultToWebView(webView, operationId, true, {
                configured: true,
                device_name: payload.device_name,
                port: payload.port || "FastEthernet0"
            }, "");
            return;
        }

        if (operationType === "send_cli_commands") {
            var dev = ipc.network().getDevice(payload.device_name);
            if (!dev) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + payload.device_name);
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
            dispatchResultToWebView(webView, operationId, true, {
                sent: cmds.length,
                device_name: payload.device_name,
                command_logs: commandLogs
            }, "");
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

        dispatchResultToWebView(webView, operationId, false, {}, "Unsupported operation type: " + operationType);
    } catch (error) {
        dispatchResultToWebView(webView, operationId, false, {}, String(error));
    }
}

function collectTopology() {
    var network = ipc.network();
    var devices = [];
    var links = [];
    var visibleDeviceCount = 0;
    var hiddenDevices = [];
    var deviceCount = network.getDeviceCount();
    var linkCount = network.getLinkCount();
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

    for (i = 0; i < deviceCount; i++) {
        var sourceDevice = network.getDeviceAt(i);
        var sourcePorts = sourceDevice.getPorts();
        var s = 0;
        for (s = 0; s < sourcePorts.length; s++) {
            var sourcePortName = sourcePorts[s];
            var sourcePort = sourceDevice.getPort(sourcePortName);
            var link = sourcePort.getLink();
            if (!link) {
                continue;
            }
            var remotePortName = String(sourcePort.getRemotePortName());
            var remotePort = null;
            try {
                remotePort = link.getOtherPort(String(sourceDevice.getName()), String(sourcePortName));
            } catch (error) {
                remotePort = null;
            }
            if (!remotePort) {
                continue;
            }
            var remoteDevice = remotePort.getOwnerDevice();
            var sourceName = String(sourceDevice.getName());
            var remoteName = String(remoteDevice.getName());
            var dedupeKey = sourceName + "|" + sourcePortName + "|" + remoteName + "|" + remotePortName;
            var reverseKey = remoteName + "|" + remotePortName + "|" + sourceName + "|" + sourcePortName;
            if (hasLinkKey(links, dedupeKey) || hasLinkKey(links, reverseKey)) {
                continue;
            }
            links.push({
                key: dedupeKey,
                left_device: sourceName,
                left_port: String(sourcePortName),
                right_device: remoteName,
                right_port: remotePortName,
                connection_type: link.getConnectionType()
            });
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
        link_count: linkCount,
        devices: devices,
        links: cleanedLinks,
        hidden_devices: hiddenDevices
    };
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

function hasLinkKey(links, key) {
    var i = 0;
    for (i = 0; i < links.length; i++) {
        if (links[i].key === key) {
            return true;
        }
    }
    return false;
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
