var NeoCampusIoTBuilder = (function () {
    function buildPlan() {
        var profile = NeoCampusProfile.getProfile();
        return {
            server_hostname: profile.servers.iot.registration_server,
            server_ip: profile.servers.iot.registration_ip,
            devices: NeoCampusIoTDeviceBuilder.build(profile).devices,
            allowed_management_vlans: [10, 90]
        };
    }

    return {
        buildPlan: buildPlan
    };
}());
