var NeoCampusCanvasAnnotationBuilder = (function () {
    function build(profile) {
        return {
            shapes: NeoCampusNativeShapeBuilder.buildAreas(profile),
            notes: NeoCampusNativeNoteBuilder.buildNotes(profile)
        };
    }

    return {
        build: build
    };
}());
