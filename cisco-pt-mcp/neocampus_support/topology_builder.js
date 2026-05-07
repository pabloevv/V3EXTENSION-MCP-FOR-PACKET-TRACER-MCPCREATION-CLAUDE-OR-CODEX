var NeoCampusTopologyBuilder = (function () {
    function build() {
        var profile = NeoCampusProfile.getProfile();
        return {
            name: profile.name,
            vlans: NeoCampusConfigTemplates.getVlans(),
            devices: NeoCampusDeviceFactory.createSupportedDevices(),
            unsupported_placeholders: NeoCampusDeviceFactory.createUnsupportedPlaceholders(),
            routed_links: NeoCampusRoutingConfigurator.buildRoutedLinks(),
            acls: NeoCampusAclConfigurator.buildAclNames(),
            server_summary: NeoCampusServerConfigurator.buildSummary(),
            wireless: NeoCampusWirelessConfigurator.getSpec(profile),
            iot: NeoCampusIoTBuilder.buildPlan(),
            annotations: NeoCampusCanvasAnnotationBuilder.build(profile),
            validation: NeoCampusTopologyValidation.buildRubric(profile)
        };
    }

    return {
        build: build
    };
}());
