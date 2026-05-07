var NeoCampusDeviceFactory = (function () {
    function createSupportedDevices() {
        return [
            { name: "ISP-R", model: "2911", x: 120, y: 80, role: "isp_router", supported_runtime: true },
            { name: "EDGE-R", model: "2911", x: 300, y: 80, role: "edge_router", supported_runtime: true },
            { name: "CORE-SW1", model: "3560-24PS", x: 500, y: 80, role: "core_switch", supported_runtime: true },
            { name: "SRV-SW", model: "2960-24TT", x: 500, y: 220, role: "distribution_switch", supported_runtime: true },
            { name: "DIST-A", model: "2960-24TT", x: 320, y: 220, role: "distribution_switch", supported_runtime: true },
            { name: "DIST-B", model: "2960-24TT", x: 410, y: 220, role: "distribution_switch", supported_runtime: true },
            { name: "DIST-LIB", model: "2960-24TT", x: 620, y: 220, role: "distribution_switch", supported_runtime: true },
            { name: "DIST-IOT", model: "2960-24TT", x: 720, y: 220, role: "distribution_switch", supported_runtime: true },
            { name: "ACCESS-A1", model: "2960-24TT", x: 320, y: 360, role: "access_switch", supported_runtime: true },
            { name: "ACCESS-B1", model: "2960-24TT", x: 410, y: 360, role: "access_switch", supported_runtime: true }
        ];
    }

    function createUnsupportedPlaceholders() {
        var profile = NeoCampusProfile.getProfile();
        return {
            wireless: profile.wireless.access_points.concat(profile.wireless.clients),
            iot: NeoCampusConfigTemplates.getIoTDevices()
        };
    }

    return {
        createSupportedDevices: createSupportedDevices,
        createUnsupportedPlaceholders: createUnsupportedPlaceholders
    };
}());
