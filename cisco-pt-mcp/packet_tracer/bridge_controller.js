var bridgeWindow = null;
var bridgeMenuItem = null;
var BRIDGE_MENU_OBJECT_NAME = "mcpBridgeMenuItem";
var BRIDGE_MENU_LABEL = "MCP Bridge";

function main() {
    tryInstallBridgeMenu();
    openBridgeWindow();
}

function cleanUp() {
    try {
        if (bridgeMenuItem !== null) {
            bridgeMenuItem.removeItem();
            bridgeMenuItem = null;
        }
    } catch (error) {
    }

    try {
        if (bridgeWindow !== null) {
            webViewManager.closeWebView(bridgeWindow.getWebViewId());
            bridgeWindow = null;
        }
    } catch (error) {
    }
}

function tryInstallBridgeMenu() {
    try {
        var menuBar = ipc.appWindow().getMenuBar();
        var extensionsMenu = menuBar.getExtensionsPopupMenu();
        var itemUuid = extensionsMenu.insertItemWithNameAfter("IPC", BRIDGE_MENU_LABEL, BRIDGE_MENU_OBJECT_NAME);
        bridgeMenuItem = extensionsMenu.getMenuItemByUuid(itemUuid);
        bridgeMenuItem.registerEvent("onClicked", null, onBridgeMenuClicked);
    } catch (error) {
    }
}

function onBridgeMenuClicked(src, args) {
    openBridgeWindow();
}

function openBridgeWindow() {
    try {
        if (bridgeWindow !== null) {
            bridgeWindow.setVisible(true);
            return;
        }
    } catch (error) {
        bridgeWindow = null;
    }

    bridgeWindow = webViewManager.createWebView("MCP Bridge", "this-sm:bridge_ui.html", 860, 620);
}

function invokeIpcOperation(webViewId, callbackFunc, operationId, operationType, payload) {
    var webView = webViewManager.getWebView(webViewId);

    try {
        if (operationType === "get_device_count") {
            var count = ipc.network().getDeviceCount();
            $wvca(webView, callbackFunc, {
                operation_id: operationId,
                ok: true,
                result: {
                    device_count: count
                }
            });
            return;
        }

        $wvca(webView, callbackFunc, {
            operation_id: operationId,
            ok: false,
            error: "Unsupported operation type: " + operationType
        });
    } catch (error) {
        $wvca(webView, callbackFunc, {
            operation_id: operationId,
            ok: false,
            error: String(error)
        });
    }
}
