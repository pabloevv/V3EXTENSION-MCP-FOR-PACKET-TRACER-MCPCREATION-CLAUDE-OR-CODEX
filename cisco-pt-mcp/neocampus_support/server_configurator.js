var NeoCampusServerConfigurator = (function () {
    function buildSummary() {
        var plan = NeoCampusServerServiceConfigurator.buildPlan(NeoCampusProfile.getProfile());
        return {
            domain: NeoCampusProfile.getProfile().domain,
            services: ["DHCP", "DNS", "MAIL", "WEB", "FTP", "IOT"],
            dns_records: plan.dns.records,
            mail_accounts: plan.mail.users,
            ftp_users: plan.ftp.users
        };
    }

    return {
        buildSummary: buildSummary
    };
}());
