var bridgeWindow = null;
var bridgeMenuItem = null;

function main() {
    installBridgeMenu();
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

function installBridgeMenu() {
    var menuBar = ipc.appWindow().getMenuBar();
    var extensionsMenu = menuBar.getExtensionsPopupMenu();
    var itemUuid = extensionsMenu.insertItemAfter("Scripting", "openBridgeWindow");
    bridgeMenuItem = extensionsMenu.getMenuItemByUuid(itemUuid);
}

function openBridgeWindow() {
    if (bridgeWindow !== null) {
        bridgeWindow.setVisible(true);
        return;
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
