var NeoCampusAclConfigurator = (function () {
    function buildAclNames() {
        return ["GUEST-IN", "STUDENTS-IN", "IOT-IN"];
    }

    return {
        buildAclNames: buildAclNames
    };
}());
