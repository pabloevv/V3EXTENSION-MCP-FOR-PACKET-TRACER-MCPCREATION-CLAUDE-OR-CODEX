var NeoCampusNativeShapeBuilder = (function () {
    function buildAreas(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        var areas = activeProfile.canvas.areas;
        var outlines = [];
        var i = 0;
        for (i = 0; i < areas.length; i++) {
            outlines.push({
                name: areas[i].name,
                layer: areas[i].layer,
                start_x: areas[i].start_x,
                start_y: areas[i].start_y,
                end_x: areas[i].end_x,
                end_y: areas[i].end_y,
                color: areas[i].color,
                preferred_shape: "rectangle",
                fallback_shape: "outline"
            });
        }
        return outlines;
    }

    return {
        buildAreas: buildAreas
    };
}());
