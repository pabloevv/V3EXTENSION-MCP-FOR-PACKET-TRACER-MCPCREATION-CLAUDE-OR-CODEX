var NeoCampusIoTDeviceBuilder = (function () {
    function build(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            device_type: "iot",
            devices: activeProfile.iot_devices,
            registration_server: activeProfile.servers.iot.registration_server,
            registration_ip: activeProfile.servers.iot.registration_ip,
            manual_steps: [
                "Place each required IoT device from the IoT category if API placement fails.",
                "Associate each device to the IoT registration server using iot.neocampus.edu or 10.10.50.15.",
                "Use the IoT account iotadmin / IoT123 when prompted."
            ]
        };
    }

    return {
        build: build
    };
}());
