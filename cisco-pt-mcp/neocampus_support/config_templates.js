var NeoCampusConfigTemplates = (function () {
    return {
        getVlans: function () { return NeoCampusProfile.getVlans(); },
        getServerPlan: function () { return NeoCampusProfile.getProfile().servers; },
        getWirelessPlan: function () { return NeoCampusProfile.getWirelessPlan(); },
        getIoTDevices: function () { return NeoCampusProfile.getIoTDevices(); }
    };
}());
