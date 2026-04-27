var bridgeMenuUuid = "";
var bridgeWebView = null;
var bridgeWebViewId = "";
var BRIDGE_UI_VERSION = "2026-04-26-v3";
var pendingPingOperations = {};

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
            if (parsedPayload.dhcp === true) {
                pc.setDhcpFlag(true);
                dispatchResultToWebView(webView, operationId, true, {
                    configured: true,
                    device_name: parsedPayload.device_name,
                    port: parsedPayload.port || "FastEthernet0",
                    dhcp: true
                }, "");
                return;
            }
            pc.setDhcpFlag(false);
            var port = pc.getPort(parsedPayload.port || "FastEthernet0");
            if (!port) {
                dispatchResultToWebView(webView, operationId, false, {}, "Port not found: " + (parsedPayload.port || "FastEthernet0"));
                return;
            }
            if (parsedPayload.ip_address && parsedPayload.subnet_mask) {
                port.setIpSubnetMask(parsedPayload.ip_address, parsedPayload.subnet_mask);
            }
            if (parsedPayload.default_gateway) {
                port.setDefaultGateway(parsedPayload.default_gateway);
            }
            if (parsedPayload.dns_server) {
                port.setDnsServerIp(parsedPayload.dns_server);
            }
            dispatchResultToWebView(webView, operationId, true, {
                configured: true,
                device_name: parsedPayload.device_name,
                port: parsedPayload.port || "FastEthernet0",
                dhcp: false
            }, "");
            return;
        }

        if (operationType === "send_cli_commands") {
            var dev = ipc.network().getDevice(parsedPayload.device_name);
            if (!dev) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + parsedPayload.device_name);
                return;
            }
            var dt = dev.getType();
            if (dt <= 1 || dt === 16) {
                dev.skipBoot();
            }
            var commandSteps = parsedPayload.command_steps || [];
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
                device_name: parsedPayload.device_name,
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
            var pingDevice = ipc.network().getDevice(parsedPayload.source_device);
            if (!pingDevice) {
                dispatchResultToWebView(webView, operationId, false, {}, "Device not found: " + parsedPayload.source_device);
                return;
            }
            var icmp = pingDevice.getProcess("ICMP");
            if (!icmp) {
                dispatchResultToWebView(webView, operationId, false, {}, "ICMP process not available on device: " + parsedPayload.source_device);
                return;
            }
            var pingId = icmp.createPingProcess(parsedPayload.destination_ip, parsedPayload.count, parsedPayload.timeout_ms, parsedPayload.wait_ms, parsedPayload.source_port);
            var pingProcess = icmp.getPingProcess(pingId);
            if (!pingProcess) {
                dispatchResultToWebView(webView, operationId, false, {}, "Unable to create ping process");
                return;
            }
            pendingPingOperations[String(pingProcess.getId())] = {
                webView: webView,
                operation_id: operationId,
                source_device: parsedPayload.source_device,
                source_port: parsedPayload.source_port,
                destination_ip: parsedPayload.destination_ip
            };
            pingProcess.registerEvent("donePing", null, onPingProcessDone);
            pingProcess.start();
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

        added = rootModule.addModuleAt(moduleId, slotIndex);
        if (added !== true) {
            throw "Failed to add module " + moduleId + " at slot " + slotIndex;
        }

        results.push({
            module_id: moduleId,
            slot_index: slotIndex,
            removed_existing: removed,
            added: true
        });
    }

    try {
        device.skipBoot();
    } catch (error) {
    }

    return results;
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
