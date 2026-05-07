var NeoCampusWirelessConfigurator = (function () {
    function getSpec(profile) {
        var activeProfile = profile || NeoCampusProfile.getProfile();
        return {
            process_names: {
                access_point: "WirelessServer",
                client: "WirelessClient"
            },
            access_points: activeProfile.wireless.access_points,
            clients: activeProfile.wireless.clients,
            validation: [
                "Each AP should expose WirelessServer and match SSID, auth, and encryption state",
                "Each client should expose WirelessClient and hold the expected profile"
            ],
            manual_steps: [
                "Place AP-STUDENT and AP-GUEST if Packet Tracer cannot add them through the API.",
                "Connect each AP to the documented switch port.",
                "Set SSID, WPA2-PSK, and password values in the Config or GUI tab if runtime automation cannot finish."
            ]
        };
    }

    return {
        getSpec: getSpec
    };
}());
