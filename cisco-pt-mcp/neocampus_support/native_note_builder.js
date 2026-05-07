var NeoCampusNativeNoteBuilder = (function () {
    function buildNotes(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return NeoCampusProfile.buildAreaNotes(activeProfile);
    }

    return {
        buildNotes: buildNotes
    };
}());
