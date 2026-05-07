var NeoCampusDhcpServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "dhcp",
            device_name: activeProfile.servers.dhcp.device_name,
            process_name: "DhcpServer",
            pools: activeProfile.servers.dhcp.pools,
            validation: [
                "DhcpServer.isEnable() must return true",
                "All required pool names must exist",
                "Pool start/end IPs must match the NeoCampus profile"
            ],
            manual_steps: [
                "Open DHCP-SRV > Services > DHCP.",
                "Turn the DHCP service On.",
                "Create each pool using the listed gateway, DNS, start IP, mask, and max user values."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
