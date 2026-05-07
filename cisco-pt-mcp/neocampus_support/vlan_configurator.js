var NeoCampusVlanConfigurator = (function () {
    function allowedVlanCsv() {
        return "10,20,30,40,50,60,70,80,90,99";
    }

    function buildDistributionTrunk(interfaceName, description) {
        return [
            "interface " + interfaceName,
            "description " + description,
            "switchport mode trunk",
            "switchport trunk native vlan 99",
            "switchport trunk allowed vlan " + allowedVlanCsv(),
            "no shutdown",
            "exit"
        ];
    }

    return {
        allowedVlanCsv: allowedVlanCsv,
        buildDistributionTrunk: buildDistributionTrunk
    };
}());
