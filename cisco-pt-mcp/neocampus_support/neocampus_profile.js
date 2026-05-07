var NeoCampusProfile = (function () {
    var PROFILE = {
        name: "neocampus_university_infrastructure",
        domain: "neocampus.edu",
        vlans: [
            {
                vlan_id: 10,
                name: "ADMIN",
                area_name: "Administration",
                network: "10.10.10.0",
                cidr: "10.10.10.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.10.1",
                dhcp_pool: "ADMIN_POOL",
                purpose: "Administrative staff systems",
                restrictions: ["Restricted from Guest VLAN"]
            },
            {
                vlan_id: 20,
                name: "FACULTY",
                area_name: "Faculty",
                network: "10.10.20.0",
                cidr: "10.10.20.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.20.1",
                dhcp_pool: "FACULTY_POOL",
                purpose: "Faculty desktops and teaching staff",
                restrictions: ["Restricted from Guest VLAN"]
            },
            {
                vlan_id: 30,
                name: "STUDENTS",
                area_name: "Students",
                network: "10.10.30.0",
                cidr: "10.10.30.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.30.1",
                dhcp_pool: "STUDENTS_POOL",
                purpose: "Student wired and wireless clients",
                restrictions: ["Blocked: Admin VLAN", "Blocked: Management VLAN"]
            },
            {
                vlan_id: 40,
                name: "LABS",
                area_name: "Laboratories",
                network: "10.10.40.0",
                cidr: "10.10.40.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.40.1",
                dhcp_pool: "LABS_POOL",
                purpose: "Laboratory endpoints",
                restrictions: ["No direct Admin VLAN access"]
            },
            {
                vlan_id: 50,
                name: "SERVERS",
                area_name: "Server Farm - VLAN 50",
                network: "10.10.50.0",
                cidr: "10.10.50.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.50.1",
                dhcp_pool: null,
                purpose: "Centralized campus services",
                restrictions: ["Static infrastructure only"]
            },
            {
                vlan_id: 60,
                name: "LIBRARY",
                area_name: "Library",
                network: "10.10.60.0",
                cidr: "10.10.60.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.60.1",
                dhcp_pool: "LIBRARY_POOL",
                purpose: "Library computers and resources",
                restrictions: ["No direct Management VLAN access"]
            },
            {
                vlan_id: 70,
                name: "IOT",
                area_name: "IoT Smart Campus - VLAN 70",
                network: "10.10.70.0",
                cidr: "10.10.70.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.70.1",
                dhcp_pool: "IOT_POOL",
                purpose: "IoT sensors and smart devices",
                restrictions: ["Blocked from user VLANs except service access"]
            },
            {
                vlan_id: 80,
                name: "GUEST",
                area_name: "Guest Wireless - VLAN 80",
                network: "10.10.80.0",
                cidr: "10.10.80.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.80.1",
                dhcp_pool: "GUEST_POOL",
                purpose: "Guest wireless access",
                restrictions: ["Internet-only intent", "Blocked from internal VLANs"]
            },
            {
                vlan_id: 90,
                name: "MGMT",
                area_name: "Management - VLAN 90",
                network: "10.10.90.0",
                cidr: "10.10.90.0/24",
                subnet_mask: "255.255.255.0",
                gateway: "10.10.90.1",
                dhcp_pool: null,
                purpose: "Management interfaces",
                restrictions: ["Restricted to admins"]
            },
            {
                vlan_id: 99,
                name: "NATIVE-BLACKHOLE",
                area_name: "Native Blackhole",
                network: "0.0.0.0",
                cidr: "0.0.0.0/32",
                subnet_mask: "255.255.255.255",
                gateway: "0.0.0.0",
                dhcp_pool: null,
                purpose: "Unused native VLAN",
                restrictions: ["No host assignment"]
            }
        ],
        servers: {
            addresses: {
                "DHCP-SRV": "10.10.50.10",
                "DNS-SRV": "10.10.50.11",
                "MAIL-SRV": "10.10.50.12",
                "WEB-SRV": "10.10.50.13",
                "FTP-SRV": "10.10.50.14",
                "IOT-SRV": "10.10.50.15",
                "INET-SRV": "198.51.100.10"
            },
            dhcp: {
                device_name: "DHCP-SRV",
                dns_server: "10.10.50.11",
                recommended_range_suffix: { start: 100, end: 240 },
                pools: [
                    { name: "ADMIN_POOL", network: "10.10.10.0", subnet_mask: "255.255.255.0", gateway: "10.10.10.1", dns_server: "10.10.50.11", start_ip: "10.10.10.100", end_ip: "10.10.10.240", max_users: 141 },
                    { name: "FACULTY_POOL", network: "10.10.20.0", subnet_mask: "255.255.255.0", gateway: "10.10.20.1", dns_server: "10.10.50.11", start_ip: "10.10.20.100", end_ip: "10.10.20.240", max_users: 141 },
                    { name: "STUDENTS_POOL", network: "10.10.30.0", subnet_mask: "255.255.255.0", gateway: "10.10.30.1", dns_server: "10.10.50.11", start_ip: "10.10.30.100", end_ip: "10.10.30.240", max_users: 141 },
                    { name: "LABS_POOL", network: "10.10.40.0", subnet_mask: "255.255.255.0", gateway: "10.10.40.1", dns_server: "10.10.50.11", start_ip: "10.10.40.100", end_ip: "10.10.40.240", max_users: 141 },
                    { name: "LIBRARY_POOL", network: "10.10.60.0", subnet_mask: "255.255.255.0", gateway: "10.10.60.1", dns_server: "10.10.50.11", start_ip: "10.10.60.100", end_ip: "10.10.60.240", max_users: 141 },
                    { name: "IOT_POOL", network: "10.10.70.0", subnet_mask: "255.255.255.0", gateway: "10.10.70.1", dns_server: "10.10.50.11", start_ip: "10.10.70.100", end_ip: "10.10.70.240", max_users: 141 },
                    { name: "GUEST_POOL", network: "10.10.80.0", subnet_mask: "255.255.255.0", gateway: "10.10.80.1", dns_server: "10.10.50.11", start_ip: "10.10.80.100", end_ip: "10.10.80.240", max_users: 141 }
                ]
            },
            dns: {
                device_name: "DNS-SRV",
                records: [
                    ["neocampus.edu", "10.10.50.13"],
                    ["www.neocampus.edu", "10.10.50.13"],
                    ["lms.neocampus.edu", "10.10.50.13"],
                    ["mail.neocampus.edu", "10.10.50.12"],
                    ["ftp.neocampus.edu", "10.10.50.14"],
                    ["iot.neocampus.edu", "10.10.50.15"],
                    ["dhcp.neocampus.edu", "10.10.50.10"]
                ]
            },
            mail: {
                device_name: "MAIL-SRV",
                domain: "neocampus.edu",
                users: [
                    ["admin1", "Admin123"],
                    ["professor1", "Prof123"],
                    ["student1", "Student123"],
                    ["labtech1", "Lab123"],
                    ["library1", "Library123"]
                ],
                sample_client: {
                    device_name: "ADMIN-PC1",
                    user: "admin1",
                    password: "Admin123",
                    mail_id: "admin1@neocampus.edu",
                    smtp_server: "mail.neocampus.edu",
                    pop3_server: "mail.neocampus.edu"
                }
            },
            web: {
                device_name: "WEB-SRV",
                http_page_path: "/index.html",
                http_content: [
                    "<h1>NeoCampus University</h1>",
                    "<p>Welcome to the official university network portal.</p>",
                    "<p>Available services: LMS, Email, FTP, IoT Smart Campus Dashboard.</p>"
                ].join("\n")
            },
            ftp: {
                device_name: "FTP-SRV",
                users: [
                    ["adminftp", "Admin123", "RWLDN"],
                    ["professorftp", "Prof123", "RWLDN"],
                    ["studentftp", "Student123", "RL"],
                    ["labftp", "Lab123", "RWLDN"]
                ]
            },
            iot: {
                device_name: "IOT-SRV",
                registration_server: "iot.neocampus.edu",
                registration_ip: "10.10.50.15",
                account: {
                    username: "iotadmin",
                    password: "IoT123"
                }
            }
        },
        wireless: {
            access_points: [
                {
                    name: "AP-STUDENT",
                    ssid: "NeoCampus-Students",
                    vlan_id: 30,
                    security: "WPA2-PSK",
                    password: "StudentWiFi123",
                    switch_name: "ACCESS-B1",
                    switch_port: "FastEthernet0/7",
                    x: 610,
                    y: 370,
                    candidate_type_codes: [7, 31, 33, 44],
                    candidate_models: ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"]
                },
                {
                    name: "AP-GUEST",
                    ssid: "NeoCampus-Guest",
                    vlan_id: 80,
                    security: "WPA2-PSK",
                    password: "GuestWiFi123",
                    switch_name: "DIST-LIB",
                    switch_port: "FastEthernet0/4",
                    x: 780,
                    y: 370,
                    candidate_type_codes: [7, 31, 33, 44],
                    candidate_models: ["Access Point-PT", "PT-AP", "AccessPoint-PT", "CiscoAccessPoint-PT"]
                }
            ],
            clients: [
                {
                    name: "STUD-PHONE1",
                    role: "student_phone",
                    preferred_ssid: "NeoCampus-Students",
                    password: "StudentWiFi123",
                    x: 610,
                    y: 640,
                    candidate_type_codes: [19, 20, 21],
                    candidate_models: ["Smartphone", "PDA", "Wireless End Device"]
                },
                {
                    name: "GUEST-PHONE1",
                    role: "guest_phone",
                    preferred_ssid: "NeoCampus-Guest",
                    password: "GuestWiFi123",
                    x: 790,
                    y: 700,
                    candidate_type_codes: [19, 20, 21],
                    candidate_models: ["Smartphone", "PDA", "Wireless End Device"]
                },
                {
                    name: "IOT-TABLET1",
                    role: "iot_tablet",
                    preferred_ssid: "NeoCampus-Students",
                    password: "StudentWiFi123",
                    x: 730,
                    y: 640,
                    candidate_type_codes: [18, 19],
                    candidate_models: ["Tablet PC", "TabletPC", "Tablet-PT", "Tablet"]
                },
                {
                    name: "IOT-TABLET2",
                    role: "iot_tablet",
                    preferred_ssid: "NeoCampus-Guest",
                    password: "GuestWiFi123",
                    x: 730,
                    y: 700,
                    candidate_type_codes: [18, 19],
                    candidate_models: ["Tablet PC", "TabletPC", "Tablet-PT", "Tablet"]
                }
            ]
        },
        iot_devices: [
            { name: "IOT-DOOR-A101", kind: "Smart Door", x: 900, y: 470, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Smart Door", "Door", "IoT Door"] },
            { name: "IOT-LIGHT-LAB1", kind: "Smart Light", x: 950, y: 470, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Smart Light", "Light", "IoT Light"] },
            { name: "IOT-SMOKE-LAB1", kind: "Smoke Detector", x: 1000, y: 470, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Smoke Detector", "Smoke", "IoT Smoke Detector"] },
            { name: "IOT-TEMP-DC1", kind: "Temperature Sensor", x: 1050, y: 470, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Temperature Sensor", "Temp Sensor", "IoT Temp Sensor"] },
            { name: "IOT-CAM-LIB1", kind: "Camera", x: 900, y: 530, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Camera", "IoT Camera", "Webcam"] },
            { name: "IOT-MOTION-HALL1", kind: "Motion Sensor", x: 950, y: 530, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Motion Sensor", "Motion", "IoT Motion Sensor"] },
            { name: "IOT-SPRINKLER-GARDEN1", kind: "Sprinkler", x: 1000, y: 530, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Sprinkler", "IoT Sprinkler"] },
            { name: "IOT-FAN-LAB1", kind: "Smart Fan", x: 1050, y: 530, candidate_type_codes: [27, 28, 36, 38], candidate_models: ["Smart Fan", "Fan", "IoT Fan"] }
        ],
        canvas: {
            areas: [
                { name: "Internet / ISP Area", layer: 901, start_x: 40, start_y: 20, end_x: 240, end_y: 280, color: [90, 116, 140], note_x: 55, note_y: 35 },
                { name: "Edge Security Area", layer: 902, start_x: 245, start_y: 20, end_x: 410, end_y: 280, color: [181, 103, 70], note_x: 260, note_y: 35 },
                { name: "Core Layer", layer: 903, start_x: 420, start_y: 20, end_x: 600, end_y: 180, color: [65, 118, 82], note_x: 435, note_y: 35 },
                { name: "Server Farm - VLAN 50", layer: 904, start_x: 330, start_y: 430, end_x: 780, end_y: 620, color: [73, 84, 115], note_x: 345, note_y: 445 },
                { name: "Administration - VLAN 10", layer: 905, start_x: 170, start_y: 470, end_x: 330, end_y: 570, color: [140, 99, 55], note_x: 180, note_y: 485 },
                { name: "Faculty - VLAN 20", layer: 906, start_x: 170, start_y: 570, end_x: 330, end_y: 670, color: [89, 104, 163], note_x: 180, note_y: 585 },
                { name: "Students - VLAN 30", layer: 907, start_x: 330, start_y: 610, end_x: 610, end_y: 690, color: [72, 126, 112], note_x: 345, note_y: 625 },
                { name: "Laboratories - VLAN 40", layer: 908, start_x: 330, start_y: 690, end_x: 610, end_y: 760, color: [155, 80, 80], note_x: 345, note_y: 705 },
                { name: "Library - VLAN 60", layer: 909, start_x: 620, start_y: 610, end_x: 770, end_y: 690, color: [112, 112, 64], note_x: 630, note_y: 625 },
                { name: "IoT Smart Campus - VLAN 70", layer: 910, start_x: 820, start_y: 420, end_x: 1120, end_y: 620, color: [75, 102, 140], note_x: 835, note_y: 435 },
                { name: "Guest Wireless - VLAN 80", layer: 911, start_x: 770, start_y: 610, end_x: 940, end_y: 760, color: [99, 72, 120], note_x: 785, note_y: 625 },
                { name: "Management - VLAN 90", layer: 912, start_x: 770, start_y: 520, end_x: 940, end_y: 600, color: [96, 96, 96], note_x: 785, note_y: 535 }
            ]
        }
    };

    function clone(value) {
        return JSON.parse(JSON.stringify(value));
    }

    function findVlan(vlanId) {
        var i = 0;
        for (i = 0; i < PROFILE.vlans.length; i++) {
            if (PROFILE.vlans[i].vlan_id === vlanId) {
                return clone(PROFILE.vlans[i]);
            }
        }
        return null;
    }

    function buildAreaNotes() {
        var notes = [];
        var i = 0;
        for (i = 0; i < PROFILE.canvas.areas.length; i++) {
            var area = PROFILE.canvas.areas[i];
            var vlan = null;
            if (area.name.indexOf("VLAN ") >= 0) {
                var vlanId = parseInt(area.name.split("VLAN ")[1], 10);
                if (!isNaN(vlanId)) {
                    vlan = findVlan(vlanId);
                }
            }
            notes.push({
                area_name: area.name,
                x: area.note_x,
                y: area.note_y,
                layer: area.layer + 0.1,
                text: vlan ? [
                    "Area: " + vlan.area_name,
                    "VLAN: " + vlan.vlan_id,
                    "Network: " + vlan.cidr,
                    "Mask: " + vlan.subnet_mask,
                    "Gateway: " + vlan.gateway,
                    "DHCP Pool: " + (vlan.dhcp_pool || "Static only"),
                    "Purpose: " + vlan.purpose,
                    "Restrictions: " + vlan.restrictions.join(", ")
                ].join("\n") : area.name
            });
        }
        return notes;
    }

    return {
        getProfile: function () { return clone(PROFILE); },
        getVlans: function () { return clone(PROFILE.vlans); },
        getDhcpPools: function () { return clone(PROFILE.servers.dhcp.pools); },
        getDnsRecords: function () { return clone(PROFILE.servers.dns.records); },
        getMailAccounts: function () { return clone(PROFILE.servers.mail.users); },
        getFtpUsers: function () { return clone(PROFILE.servers.ftp.users); },
        getWirelessPlan: function () { return clone(PROFILE.wireless); },
        getIoTDevices: function () { return clone(PROFILE.iot_devices); },
        getCanvasAreas: function () { return clone(PROFILE.canvas.areas); },
        buildAreaNotes: buildAreaNotes
    };
}());
