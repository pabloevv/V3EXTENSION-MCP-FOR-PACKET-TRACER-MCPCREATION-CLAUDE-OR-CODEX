var NeoCampusRoutingConfigurator = (function () {
    function buildEdgeNatSummary() {
        return {
            inside_network: "10.10.0.0/16",
            inside_interface: "GigabitEthernet0/0",
            outside_interface: "GigabitEthernet0/1",
            default_next_hop: "203.0.113.1"
        };
    }

    function buildRoutedLinks() {
        return [
            { link: "CORE-SW1 to EDGE-R", network: "10.10.255.0/30", left_ip: "10.10.255.1", right_ip: "10.10.255.2" },
            { link: "EDGE-R to ISP-R", network: "203.0.113.0/30", left_ip: "203.0.113.2", right_ip: "203.0.113.1" },
            { link: "ISP-R to INET-SRV", network: "198.51.100.0/24", left_ip: "198.51.100.1", right_ip: "198.51.100.10" }
        ];
    }

    return {
        buildEdgeNatSummary: buildEdgeNatSummary,
        buildRoutedLinks: buildRoutedLinks
    };
}());
