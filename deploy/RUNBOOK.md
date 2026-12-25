# Silent Box — Phase 2 VM runbook

Subnet for this pair: **192.168.46.0/24** (XX = 46, the lower roll number, 25046).

| Role | Hostname | Host-only IP |
|---|---|---|
| Laptop | — | 192.168.46.1 |
| VM1 web | bscs25046-web | 192.168.46.10/24 |
| VM2 api | bscs25046-api | 192.168.46.20/24 |

Plain HTTP only. Host-only adapter has **no gateway**. Each VM also has NAT for `apt`.

---

## 0. Host-only network (laptop)

### VirtualBox

1. **File → Tools → Network Manager → Host-only Networks**.
2. Create an adapter if needed. Set:
   - IPv4 address: `192.168.46.1`
   - IPv4 network mask: `255.255.255.0`
3. **DHCP Server: Disable** (the VMs use static IPs).
4. For **each VM**: Adapter 1 = **NAT**. Adapter 2 = **Host-only Adapter** pointing at that network.

### VMware Workstation/Player

1. **Edit → Virtual Network Editor** (Player: enable it, or use `vmnetcfg`).
2. Use a host-only VMnet (often VMnet1). Set subnet `192.168.46.0/24`, host IP `192.168.46.1`, **DHCP off**.
3. Each VM: NIC 1 = NAT, NIC 2 = Host-only (that VMnet).

Confirm on the laptop (PowerShell):

```powershell
ping 192.168.46.1
```

The host-only NIC on Windows should be `192.168.46.1`.

Copy this repo onto both VMs after they have NAT (scp, shared folder, or USB). You can also wait and use `deploy/deploy.sh` once SSH works on the host-only IPs.

---

## 1. Ubuntu Server on both VMs

Install Ubuntu Server. During setup:

- Hostname: `bscs25046-web` on VM1, `bscs25046-api` on VM2.
- Install OpenSSH server.
- Let the first NIC stay on DHCP (NAT).

After first boot, on **each** VM:

```bash
sudo apt update
sudo apt install -y net-tools iputils-ping curl
ip -br link
ip -br addr
```

The NAT NIC usually has a `10.0.2.x` (VirtualBox) address. The host-only NIC often has **no IPv4 yet**. Note its name (`enp0s8`, `ens38`, …). Edit the matching `deploy/vm1/netplan.yaml` or `deploy/vm2/netplan.yaml` and replace `enp0s8` if needed.

**Do not** add a `gateway4` / `routes` default on the host-only NIC.

```bash
sudo cp /path/to/netplan.yaml /etc/netplan/99-lab-hostonly.yaml
sudo chmod 600 /etc/netplan/99-lab-hostonly.yaml
sudo netplan apply
ip -br addr
ip route
```

`ip route` on the host-only network should **not** show a default via 192.168.46.1. Default route should still be NAT (for apt).

Set hostname if you skipped it in the installer:

```bash
sudo hostnamectl set-hostname bscs25046-web   # or bscs25046-api
```

From the laptop, ping `.10` and `.20`. From each VM, ping the other and `192.168.46.1`.

Enable SSH key login from the laptop if you want `deploy.sh` to run without a password prompt.

---

## 2. VM1 — Nginx + Vue build (`bscs25046-web`)

```bash
sudo apt update
sudo apt install -y nginx

# Name resolution for the proxy_pass hostname (not the IP).
echo '192.168.46.20 api.lab.local' | sudo tee -a /etc/hosts
# (same line is in deploy/vm1/hosts-entry.txt)

ping -c 2 api.lab.local

sudo mkdir -p /var/www/app
sudo chown -R www-data:www-data /var/www/app

sudo cp deploy/vm1/nginx-lab.conf /etc/nginx/sites-available/lab
sudo ln -sfn /etc/nginx/sites-available/lab /etc/nginx/sites-enabled/lab
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl reload nginx
```

The dist files land in `/var/www/app` when you run `deploy/deploy.sh` from the laptop (step 4). Until then `/` may 403/empty; that is fine.

---

## 3. VM2 — PostgreSQL + API (`bscs25046-api`)

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip rsync

# Database (edit the password)
sudo APP_DB_PASS='choose-a-db-password' bash deploy/vm2/postgres-setup.sh

# App user + dirs
sudo useradd --system --home /opt/silentbox --shell /usr/sbin/nologin silentbox || true
sudo mkdir -p /opt/silentbox/backend
sudo python3 -m venv /opt/silentbox/venv
```

Copy the backend tree (step 4) **or** rsync by hand:

```bash
sudo rsync -a --exclude '.env' --exclude 'venv' --exclude '__pycache__' \
  backend/ /opt/silentbox/backend/
```

Python env and secrets:

```bash
sudo /opt/silentbox/venv/bin/pip install -U pip
sudo /opt/silentbox/venv/bin/pip install -r /opt/silentbox/backend/requirements.txt

sudo cp deploy/vm2/.env.example /opt/silentbox/backend/.env
sudo nano /opt/silentbox/backend/.env
```

Fill:

- `DATABASE_URL=postgresql+psycopg2://silentbox_user:choose-a-db-password@127.0.0.1:5432/silentbox`
- `JWT_SECRET` — long random string
- `FERNET_KEY` — from:

```bash
sudo /opt/silentbox/venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

- `SERVER_IP=192.168.46.20`
- `COOKIE_SECURE=false`

```bash
sudo chown -R silentbox:silentbox /opt/silentbox
sudo chmod 600 /opt/silentbox/backend/.env

sudo cp deploy/vm2/backend.service /etc/systemd/system/backend.service
sudo systemctl daemon-reload
sudo systemctl enable --now backend
sudo systemctl status backend --no-pager
curl -sS http://192.168.46.20:8000/api/v1/health
```

`database` in that JSON must be `true`.

Optional staff account (on VM2):

```bash
cd /opt/silentbox/backend
sudo -u silentbox /opt/silentbox/venv/bin/python scripts/create_admin.py admin@silentbox.com
```

---

## 4. Laptop — build and copy (`deploy/deploy.sh`)

Git Bash or WSL, repo root. Install Node on the laptop if needed.

```bash
cd /path/to/ComputerNetworks_project
export VM1_USER=ubuntu VM2_USER=ubuntu   # SSH usernames on the VMs
export VM1_IP=192.168.46.10 VM2_IP=192.168.46.20
bash deploy/deploy.sh
```

Then on VM2:

```bash
sudo systemctl restart backend
```

On VM1:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Browser on the laptop: **http://192.168.46.10** (register / login). API calls stay on `/api/v1/...` so they go to Nginx, then to `api.lab.local:8000`.

---

## 5. Evidence screenshots

Prompt must show the hostname.

VM1:

```bash
bash deploy/evidence.sh web
```

VM2 (after curling whoami via the website):

```bash
bash deploy/evidence.sh api
```

Laptop:

```bash
ping 192.168.46.10
ping 192.168.46.20
curl http://192.168.46.10/api/v1/health
curl http://192.168.46.10/api/v1/whoami
```

`whoami` `client_host` / `client_ip` should be **192.168.46.10** (Nginx). `x_real_ip` should be the laptop (**192.168.46.1**). VM2 journal:

```bash
sudo journalctl -u backend -n 80 --no-pager
```

Look for `whoami client_host=192.168.46.10 x-real-ip=192.168.46.1`.

---

## 6. Reboot test checklist

On **both** VMs:

```bash
sudo reboot
```

After they come back, from the laptop:

1. `ping 192.168.46.10` and `ping 192.168.46.20` succeed without re-running netplan.
2. `curl http://192.168.46.20:8000/api/v1/health` → `database: true` (Postgres + gunicorn started alone).
3. On VM2: `systemctl is-enabled postgresql` and `systemctl is-enabled backend` are `enabled`.
4. `curl http://192.168.46.10/api/v1/health` works (Nginx enabled; `/etc/hosts` still has `api.lab.local`).
5. Open http://192.168.46.10 in the browser; login still works (HTTP cookies, `COOKIE_SECURE=false`).

You should **not** have to start gunicorn or PostgreSQL by hand after reboot.

