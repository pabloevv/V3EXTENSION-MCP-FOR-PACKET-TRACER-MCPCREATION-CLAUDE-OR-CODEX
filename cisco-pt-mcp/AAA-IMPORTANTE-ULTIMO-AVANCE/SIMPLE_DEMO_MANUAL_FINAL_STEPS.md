# Simple Demo Manual Final Steps

This file is the click-by-click Packet Tracer finish guide for the small demo topology.

## Goal

Finish the remaining manual parts so the topology behaves close to the intended result.

## 1. Reload the bridge first

Before doing more tests:

- stop the current Packet Tracer bridge session
- start it again
- reconnect MCP bridge

Reason:

- latest repo fixes are not guaranteed to be active in the currently loaded Packet Tracer session

## 2. Verify base topology exists

You should already see:

- `CORE-DEMO`
- `EDGE-DEMO`
- `ISP-DEMO`
- `SW-USERS`
- `SW-SRV`
- `DHCP-SRV`
- `DNS-SRV`
- `MAIL-SRV`
- `WEB-FTP-SRV`
- `IOT-SRV`
- `ADMIN-PC1`
- `LAB-PC1`

If any are missing, rebuild the simple demo first.

## 3. Configure DHCP manually

Open `DHCP-SRV`.

Go to:

- `Services > DHCP`

Turn service ON.

Create these pools:

### ADMIN

- Default Gateway: `10.20.10.1`
- DNS Server: `10.20.100.11`
- Start IP Address: `10.20.10.50`
- Subnet Mask: `255.255.255.0`
- Maximum Number of Users: `101`

### LABS

- Default Gateway: `10.20.30.1`
- DNS Server: `10.20.100.11`
- Start IP Address: `10.20.30.50`
- Subnet Mask: `255.255.255.0`
- Maximum Number of Users: `101`

### IOT

- Default Gateway: `10.20.60.1`
- DNS Server: `10.20.100.11`
- Start IP Address: `10.20.60.50`
- Subnet Mask: `255.255.255.0`
- Maximum Number of Users: `101`

### GUEST

- Default Gateway: `10.20.70.1`
- DNS Server: `10.20.100.11`
- Start IP Address: `10.20.70.50`
- Subnet Mask: `255.255.255.0`
- Maximum Number of Users: `101`

### STAFF

- Default Gateway: `10.20.80.1`
- DNS Server: `10.20.100.11`
- Start IP Address: `10.20.80.50`
- Subnet Mask: `255.255.255.0`
- Maximum Number of Users: `101`

## 4. Verify DNS

Open `DNS-SRV`.

Go to:

- `Services > DNS`

Verify service is ON.

Verify these records exist:

- `www.demo.local` -> `10.20.100.13`
- `ftp.demo.local` -> `10.20.100.13`
- `mail.demo.local` -> `10.20.100.12`
- `iot.demo.local` -> `10.20.100.14`
- `dns.demo.local` -> `10.20.100.11`

## 5. Verify mail

Open `MAIL-SRV`.

Go to:

- `Services > EMAIL`

Verify:

- SMTP ON
- POP3 ON
- Domain: `demo.local`

Verify users:

- `admin` / `Cisco123`
- `lab` / `Cisco123`

## 6. Configure web page manually

Open `WEB-FTP-SRV`.

Go to:

- `Services > HTTP`

Turn ON:

- HTTP
- HTTPS if available

Set page text to:

```html
<html><body><h1>Feature Demo</h1><p>DNS, Mail, FTP, IoT, Canvas, Wireless.</p></body></html>
```

## 7. Verify FTP

Open `WEB-FTP-SRV`.

Go to:

- `Services > FTP`

Verify FTP ON.

Verify users:

- `adminftp` / `Cisco123` / `RWLDN`
- `labftp` / `Cisco123` / `RL`

## 8. Configure IoT registration manually

Open `IOT-SRV`.

Go to:

- `Services > IoT`

Turn registration service ON.

Create account:

- Username: `iotadmin`
- Password: `Cisco123`

## 9. Add wireless demo devices manually

If APs do not already exist, add:

- `AP-STAFF`
- `AP-GUEST`
- `AP-IOT`

Connect them to `SW-USERS`:

- `AP-STAFF` -> `Fa0/10`
- `AP-GUEST` -> `Fa0/11`
- `AP-IOT` -> `Fa0/12`

Configure:

### AP-STAFF

- SSID: `DEMO-STAFF`
- Security: `WPA2-PSK`
- Password: `StaffCisco123`

### AP-GUEST

- SSID: `DEMO-GUEST`
- Security: `WPA2-PSK`
- Password: `GuestCisco123`

### AP-IOT

- SSID: `DEMO-IOT`
- Security: `WPA2-PSK`
- Password: `IoTCisco123`

## 10. Add wireless clients if needed

Add:

- `STAFF-WIFI-LAP1`
- `GUEST-WIFI-LAP1`

Connect them wirelessly:

- `STAFF-WIFI-LAP1` -> `DEMO-STAFF`
- `GUEST-WIFI-LAP1` -> `DEMO-GUEST`

Set both to DHCP.

## 11. Add IoT demo devices manually

Add at least:

- `IOT-LIGHT-01`
- `IOT-DOOR-01`

Connect them to `DEMO-IOT` if needed.

Register them with:

- Server: `10.20.100.14` or `iot.demo.local`
- Username: `iotadmin`
- Password: `Cisco123`

## 12. Final client tests

### ADMIN-PC1

Go to:

- `Desktop > IP Configuration`
- click `DHCP`

Expected:

- IP in `10.20.10.x`
- gateway `10.20.10.1`
- DNS `10.20.100.11`

Test:

- `ping 10.20.10.1`
- `ping 10.20.100.11`
- `ping 10.20.100.12`
- `ping 10.20.100.13`
- `ping 10.20.100.14`
- `ping 8.8.8.8`

### LAB-PC1

Go to:

- `Desktop > IP Configuration`
- click `DHCP`

Expected:

- IP in `10.20.30.x`
- gateway `10.20.30.1`
- DNS `10.20.100.11`

Test:

- `ping 10.20.30.1`
- `ping www.demo.local`
- `ping mail.demo.local`
- `ping ftp.demo.local`
- `ping 8.8.8.8`

## 13. Web test

From `LAB-PC1`:

- open browser
- go to `http://www.demo.local`

Expected:

- page shows `Feature Demo`

## 14. FTP test

From `LAB-PC1`:

- open command prompt
- run `ftp ftp.demo.local`

Use:

- username: `labftp`
- password: `Cisco123`

Expected:

- successful login

## 15. Email test

From `LAB-PC1`:

- open `Desktop > Email`

Verify existing profile:

- user: `lab`
- address: `lab@demo.local`
- incoming: `mail.demo.local`
- outgoing: `mail.demo.local`

If needed, create another profile on `ADMIN-PC1`:

- user: `admin`
- address: `admin@demo.local`
- incoming: `mail.demo.local`
- outgoing: `mail.demo.local`
- password: `Cisco123`

Send test email:

- from `lab@demo.local`
- to `admin@demo.local`

## 16. Guest restriction test

After `GUEST-WIFI-LAP1` exists and gets DHCP:

Test:

- it should reach `10.20.70.1`
- it should reach public/NAT destination
- it should not reach internal sensitive VLANs

## 17. IoT restriction test

After IoT device exists and is registered:

Test:

- it should reach `10.20.60.1`
- it should reach `10.20.100.14`
- it should not reach admin/lab internal targets

## 18. If you want full retry after reload

After reloading bridge, retry this order:

1. `pt_build_simple_feature_demo` with execution
2. `configure_all_server_services`
3. `create_canvas_rectangles`
4. `create_canvas_notes`
5. `configure_wireless`
6. `create_iot_devices`
7. `register_iot_devices`

