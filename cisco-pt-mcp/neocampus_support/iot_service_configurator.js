var NeoCampusIoTServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "iot",
            device_name: activeProfile.servers.iot.device_name,
            process_names: ["IoeServer", "IoeUserManager"],
            registration_server: activeProfile.servers.iot.registration_server,
            registration_ip: activeProfile.servers.iot.registration_ip,
            account: activeProfile.servers.iot.account,
            validation: [
                "IOT-SRV must validate the IoE account if the API allows account creation",
                "Registration hostname and IP must match the NeoCampus profile"
            ],
            manual_steps: [
                "Open IOT-SRV > Services > IoT.",
                "Turn the IoT registration service On.",
                "Create the account iotadmin / IoT123.",
                "Confirm the registration server uses iot.neocampus.edu and 10.10.50.15."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
