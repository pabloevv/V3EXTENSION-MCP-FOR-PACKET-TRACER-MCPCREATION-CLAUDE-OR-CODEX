var NeoCampusWebServiceConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            service: "web",
            device_name: activeProfile.servers.web.device_name,
            process_names: ["HttpServer", "HttpsServer"],
            page_path: activeProfile.servers.web.http_page_path,
            page_content: activeProfile.servers.web.http_content,
            validation: [
                "HttpServer.isEnabled() must return true",
                "HttpServer.getPage('/index.html') must contain NeoCampus University",
                "If HttpsServer exists, HTTPS should be enabled too"
            ],
            manual_steps: [
                "Open WEB-SRV > Services > HTTP.",
                "Turn HTTP On.",
                "If available, also turn HTTPS On.",
                "Replace the default page with the NeoCampus University HTML content."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
