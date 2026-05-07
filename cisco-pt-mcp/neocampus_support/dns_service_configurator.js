var NeoCampusDnsServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "dns",
            device_name: activeProfile.servers.dns.device_name,
            process_name: "DnsServer",
            records: activeProfile.servers.dns.records,
            validation: [
                "DnsServer.isEnabled() must return true",
                "All required DNS records must exist and match the expected IP"
            ],
            manual_steps: [
                "Open DNS-SRV > Services > DNS.",
                "Turn the DNS service On.",
                "Add each hostname and IP pair exactly as listed."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
