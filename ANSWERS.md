# Phase 2 short answers (subnet 192.168.46.0/24)

## Q1. Network, broadcast, usable hosts, on-link vs default gateway

- **Network address:** `192.168.46.0`
- **Broadcast:** `192.168.46.255`
- **Mask:** `/24` → 256 addresses, **254 usable** (`192.168.46.1`–`192.168.46.254`). We used `.1` (laptop), `.10` (web), `.20` (api).
- Hosts in the same `/24` are **on-link**: the OS sends ARP for the destination MAC and frames go on the host-only switch. There is **no router** on this adapter, so there is **no default gateway** for 192.168.46.0/24. A default route on that NIC would point at a next hop that does not exist. NAT keeps its own default route so `apt` still works.

## Q2. nsswitch.conf lookup order and DNS

`/etc/nsswitch.conf` has a line like `hosts: files dns`. **files** is `/etc/hosts` first; **dns** is used only if the name is not there. VM1 maps `api.lab.local` → `192.168.46.20` in `/etc/hosts`, so Nginx’s `proxy_pass http://api.lab.local:8000` never needs a DNS server. If you added a DNS server and put `dns` before `files`, the same name would be asked of DNS first and could fail or change unless that zone existed.

## Q3. 127.0.0.1 vs 0.0.0.0 vs a specific IP

- **127.0.0.1:** loopback only. Other machines cannot connect. Used for **PostgreSQL** (`listen_addresses = 'localhost'`) because only gunicorn on VM2 should talk to the DB, via `DATABASE_URL` …`@127.0.0.1:5432/silentbox`.
- **0.0.0.0:** listen on every NIC (NAT + host-only). Unwanted here: the API would also be reachable on the NAT address.
- **Specific IP `192.168.46.20`:** listen only on the host-only NIC. That is what **gunicorn `--bind 192.168.46.20:8000`** uses, so only the lab LAN (VM1/laptop) can reach the API.

## Q4. Why the backend sees VM1’s IP, and X-Real-IP / X-Forwarded-For

The TCP client of gunicorn is **Nginx on VM1** (`192.168.46.10`), not the browser. So `request.client.host` is `.10`. Nginx adds:

- **X-Real-IP:** `$remote_addr` → the laptop (`192.168.46.1`)
- **X-Forwarded-For:** `$proxy_add_x_forwarded_for` → original client, then each proxy

`/api/v1/whoami` returns all three and logs them so `journalctl -u backend` shows both the socket peer and the forwarded client.

## Q5. Why the browser never talks to VM2 directly

The site is served at **http://192.168.46.10**. The Vue app calls only relative URLs (`/api/v1/...`). The browser therefore opens HTTP to VM1. Nginx either serves static files or, for `/api/`, proxies to `api.lab.local:8000` (VM2). Same origin means no CORS. The laptop does not need to open port 8000 for normal use; VM2:8000 is an implementation detail behind Nginx.

