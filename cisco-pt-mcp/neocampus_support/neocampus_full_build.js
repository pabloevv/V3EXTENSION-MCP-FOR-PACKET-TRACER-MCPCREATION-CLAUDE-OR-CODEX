var NeoCampusFullBuild = (function () {
    function build(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            profile_name: activeProfile.name,
            ordered_actions: [
                "create devices",
                "create links",
                "configure switches and routers",
                "configure static server IPs",
                "configure DHCP service",
                "configure DNS service",
                "configure mail service",
                "configure web service",
                "configure FTP service",
                "configure IoT registration service",
                "configure wireless APs and clients",
                "create IoT devices",
                "register IoT devices",
                "create canvas rectangles or outlines",
                "create canvas notes",
                "validate topology",
                "export status report"
            ]
        };
    }

    return {
        build: build
    };
}());
