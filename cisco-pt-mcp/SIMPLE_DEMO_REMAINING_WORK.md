# Simple Feature Demo Remaining Work

This file tracks what is still missing for the `simple_feature_demo` topology to work the way you want inside Cisco Packet Tracer.

## What is already done

- Simple demo topology was created in Packet Tracer.
- Core, edge, ISP, user switch, and server switch exist.
- Router and switch CLI base config was pushed.
- VLANs, SVIs, trunks, default route, NAT, and ACL base config exist.
- Server static IP addresses were set.
- DNS service was configured on `DNS-SRV`.
- Mail service was configured on `MAIL-SRV`.
- FTP service was configured on `WEB-FTP-SRV`.
- Canvas area outlines were created.
- Canvas notes were created.
- Repo now contains reusable automation for the simple demo:
  - `server/simple_feature_demo.py`
  - `pt_build_simple_feature_demo`
  - `create_simple_feature_demo_topology`

## What is still missing

### 1. Bridge reload required

The currently loaded Packet Tracer bridge session was not restarted after the latest code fixes.

Because of that, live Packet Tracer may still be using older bridge logic for:

- richer canvas note formatting
- smarter Smart University profile handling
- better wireless/AP handling
- improved validation behavior

### 2. DHCP automation is still blocked by Packet Tracer API

The bridge capability probe showed that `DhcpServer` is not exposed on `Server-PT` in this runtime.

That means DHCP pools cannot currently be created automatically through the bridge API, even though the topology and helper-address config are ready.

Manual work still needed:

- Open `DHCP-SRV`
- Go to `Services > DHCP`
- Turn DHCP service ON
- Create pools for:
  - `ADMIN`
  - `LABS`
  - `IOT`
  - `GUEST`
  - `STAFF`

For the simple demo, use:

- `ADMIN`: `10.20.10.50 - 10.20.10.150`, gateway `10.20.10.1`, DNS `10.20.100.11`
- `LABS`: `10.20.30.50 - 10.20.30.150`, gateway `10.20.30.1`, DNS `10.20.100.11`
- `IOT`: `10.20.60.50 - 10.20.60.150`, gateway `10.20.60.1`, DNS `10.20.100.11`
- `GUEST`: `10.20.70.50 - 10.20.70.150`, gateway `10.20.70.1`, DNS `10.20.100.11`
- `STAFF`: `10.20.80.50 - 10.20.80.150`, gateway `10.20.80.1`, DNS `10.20.100.11`

### 3. Web page automation is still unreliable

HTTP/HTTPS server process exists, but the live bridge call to write web content returned:

- `File not exist:`

Manual work still needed:

- Open `WEB-FTP-SRV`
- Go to `Services > HTTP`
- Turn `HTTP` ON
- Turn `HTTPS` ON if available
- Set page content to:

```html
<html><body><h1>Feature Demo</h1><p>DNS, Mail, FTP, IoT, Canvas, Wireless.</p></body></html>
```

### 4. IoT account automation is only partial

The bridge can reach IoT-related processes, but the live runtime does not expose enough methods to verify account creation cleanly.

Current limitation reported:

- `IoeServer process does not expose enable/disable methods in the current API.`
- `IoT account creation could not be verified through validateIoeUser().`

Manual work still needed:

- Open `IOT-SRV`
- Go to `Services > IoT`
- Turn IoT registration ON
- Create account:
  - username: `iotadmin`
  - password: `Cisco123`

### 5. Wireless AP and wireless client automation is still unreliable

Current live session showed:

- AP model discovery improved
- AP devices can be added in some cases
- AP linking/configuration still fails in this loaded session
- wireless join flow can hit PT runtime errors like `invalid vector subscript`

Manual work still needed for the simple demo:

- Add or verify `AP-STAFF`, `AP-GUEST`, `AP-IOT`
- Connect them to `SW-USERS`
  - `Fa0/10` for staff
  - `Fa0/11` for guest
  - `Fa0/12` for IoT
- Configure:
  - `DEMO-STAFF` / `StaffCisco123`
  - `DEMO-GUEST` / `GuestCisco123`
  - `DEMO-IOT` / `IoTCisco123`
- Add wireless clients if desired:
  - `STAFF-WIFI-LAP1`
  - `GUEST-WIFI-LAP1`

### 6. IoT endpoint placement/registration is still unreliable

The current PT API did not allow reliable scripted placement of IoT endpoint models in the live session.

Manual work still needed:

- Add IoT devices from the PT IoT palette, for example:
  - Smart Light
  - Smart Door
- Connect them to `DEMO-IOT` if wireless-capable
- Register them to:
  - server: `10.20.100.14` or `iot.demo.local`
  - user: `iotadmin`
  - password: `Cisco123`

### 7. Validation is not yet end-to-end complete

Because DHCP, web content, wireless, and IoT registration are not fully completed yet, full validation is still incomplete.

Still needed:

- confirm `ADMIN-PC1` receives DHCP correctly
- confirm `LAB-PC1` receives DHCP correctly
- test `ping 10.20.10.1`
- test `ping 10.20.30.1`
- test DNS resolution for:
  - `www.demo.local`
  - `mail.demo.local`
  - `ftp.demo.local`
  - `iot.demo.local`
- test browser access to `http://www.demo.local`
- test FTP login on `ftp.demo.local`
- test email send/receive from `LAB-PC1`
- test NAT with `ping 8.8.8.8`
- test guest restriction after guest wireless client exists
- test IoT restriction after IoT device exists

## Fastest path to finish

1. Reload/restart the Packet Tracer bridge so latest bridge code is active.
2. Re-run the simple demo automation tools.
3. Manually configure DHCP on `DHCP-SRV`.
4. Manually configure HTTP page on `WEB-FTP-SRV`.
5. Manually enable IoT registration on `IOT-SRV`.
6. Manually place/configure APs and IoT endpoints if bridge still fails.
7. Run final validation tests.

## Main reason it is not fully automatic yet

Main blockers are not topology design problems. Main blockers are Packet Tracer runtime/API limitations in the currently exposed bridge environment:

- no usable DHCP server automation path
- unreliable HTTP file write path
- incomplete IoT account/runtime API
- unreliable AP and wireless client scripting path
- unreliable IoT endpoint add/register path

## Recommended next action

Reload the Packet Tracer bridge first.

After reload, attempt again in this order:

1. `create_simple_feature_demo_topology`
2. `configure_all_server_services`
3. `create_canvas_rectangles`
4. `create_canvas_notes`
5. `configure_wireless`
6. `create_iot_devices`
7. `register_iot_devices`

