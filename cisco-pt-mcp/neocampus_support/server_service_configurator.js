var NeoCampusServerServiceConfigurator = (function () {
    function buildPlan(profile) {
        return {
            dhcp: NeoCampusDhcpServiceConfigurator.getSpec(profile),
            dns: NeoCampusDnsServiceConfigurator.getSpec(profile),
            mail: NeoCampusMailServiceConfigurator.getSpec(profile),
            web: NeoCampusWebServiceConfigurator.getSpec(profile),
            ftp: NeoCampusFtpServiceConfigurator.getSpec(profile),
            iot: NeoCampusIoTServiceConfigurator.getSpec(profile)
        };
    }

    return {
        buildPlan: buildPlan
    };
}());
