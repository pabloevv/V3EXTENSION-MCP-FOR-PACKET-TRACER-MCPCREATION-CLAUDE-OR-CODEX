var NeoCampusMailServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "mail",
            device_name: activeProfile.servers.mail.device_name,
            process_names: ["SmtpServer", "Pop3Server", "EmailServer"],
            domain: activeProfile.servers.mail.domain,
            users: activeProfile.servers.mail.users,
            sample_client: activeProfile.servers.mail.sample_client,
            validation: [
                "SmtpServer.isEnabled() must return true",
                "Pop3Server.isEnabled() must return true",
                "SmtpServer.getServerDomainName() must equal neocampus.edu",
                "All required email accounts must exist"
            ],
            manual_steps: [
                "Open MAIL-SRV > Services > EMAIL.",
                "Turn SMTP and POP3 On.",
                "Set Domain Name to neocampus.edu.",
                "Create the required users and passwords.",
                "If client automation fails, open ADMIN-PC1 > Desktop > Email and set the provided profile."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
