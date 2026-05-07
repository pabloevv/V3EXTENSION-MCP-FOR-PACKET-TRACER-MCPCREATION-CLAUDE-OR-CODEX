var NeoCampusFtpServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "ftp",
            device_name: activeProfile.servers.ftp.device_name,
            process_name: "FtpServer",
            users: activeProfile.servers.ftp.users,
            validation: [
                "FtpServer.isEnabled() must return true",
                "All required FTP users must exist with the expected permission string"
            ],
            manual_steps: [
                "Open FTP-SRV > Services > FTP.",
                "Turn the FTP service On.",
                "Create the listed FTP user accounts and match the permissions."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
