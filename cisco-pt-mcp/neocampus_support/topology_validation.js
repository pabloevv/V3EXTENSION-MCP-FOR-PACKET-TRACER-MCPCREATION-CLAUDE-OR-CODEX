var NeoCampusTopologyValidation = (function () {
    function buildRubric(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            required_service_checks: [
                "device exists",
                "IP exists",
                "service enabled",
                "service configured",
                "records/users/pools exist",
                "wireless SSID exists",
                "IoT device exists",
                "IoT registration completed",
                "ACL applied",
                "NAT configured",
                "DNS resolution test passed",
                "DHCP lease test passed",
                "web test passed",
                "email test passed",
                "FTP test passed"
            ],
            required_devices: [
                "DHCP-SRV",
                "DNS-SRV",
                "MAIL-SRV",
                "WEB-SRV",
                "FTP-SRV",
                "IOT-SRV",
                "AP-STUDENT",
                "AP-GUEST"
            ],
            required_dhcp_pools: activeProfile.servers.dhcp.pools,
            required_dns_records: activeProfile.servers.dns.records,
            required_mail_users: activeProfile.servers.mail.users,
            required_ftp_users: activeProfile.servers.ftp.users,
            required_iot_devices: activeProfile.iot_devices
        };
    }

    return {
        buildRubric: buildRubric
    };
}());
