var NeoCampusPacketTracerRunner = (function () {
    function buildOperationOutline() {
        var topology = NeoCampusTopologyBuilder.build();
        var fullBuild = NeoCampusFullBuild.build();
        return {
            phases: fullBuild.ordered_actions,
            topology_name: topology.name,
            supported_device_count: topology.devices.length,
            unsupported_items: topology.unsupported_placeholders
        };
    }

    return {
        buildOperationOutline: buildOperationOutline
    };
}());
