#!/usr/bin/env bash
# Run on VM2 as a user with sudo:  sudo APP_DB_PASS='yourpass' bash postgres-setup.sh
set -euo pipefail

APP_DB="${APP_DB:-silentbox}"
APP_USER="${APP_USER:-silentbox_user}"
APP_PASS="${APP_DB_PASS:-CHANGE_ME}"
PG_VER="${PG_VER:-16}"

export DEBIAN_FRONTEND=noninteractive

if ! apt-cache show "postgresql-${PG_VER}" >/dev/null 2>&1; then
  apt-get update
  apt-get install -y curl ca-certificates gnupg
  install -d /usr/share/postgresql-common/pgdg
  curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc \
    | gpg --dearmor -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg
  . /etc/os-release
  echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.gpg] http://apt.postgresql.org/pub/repos/apt ${VERSION_CODENAME}-pgdg main" \
    > /etc/apt/sources.list.d/pgdg.list
fi

apt-get update
apt-get install -y "postgresql-${PG_VER}"

CONF="/etc/postgresql/${PG_VER}/main/postgresql.conf"
HBA="/etc/postgresql/${PG_VER}/main/pg_hba.conf"

# Local sockets only — the API on this VM connects at 127.0.0.1.
sed -i "s/^#\\?listen_addresses.*/listen_addresses = 'localhost'/" "$CONF"

cat > "$HBA" <<EOF
# TYPE  DATABASE        USER            ADDRESS                 METHOD
local   all             postgres                                peer
local   all             all                                     peer
host    ${APP_DB}       ${APP_USER}     127.0.0.1/32            scram-sha-256
host    all             all             127.0.0.1/32            reject
host    all             all             ::1/128                 reject
EOF

systemctl enable --now postgresql
systemctl restart postgresql

if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='${APP_USER}'" | grep -q 1; then
  sudo -u postgres psql -c "CREATE ROLE ${APP_USER} LOGIN PASSWORD '${APP_PASS}';"
else
  sudo -u postgres psql -c "ALTER ROLE ${APP_USER} WITH LOGIN PASSWORD '${APP_PASS}';"
fi

if ! sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='${APP_DB}'" | grep -q 1; then
  sudo -u postgres createdb -O "${APP_USER}" "${APP_DB}"
fi
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE ${APP_DB} TO ${APP_USER};"

echo
echo "PostgreSQL ${PG_VER} is listening on localhost only and enabled on boot."
echo "DATABASE_URL=postgresql+psycopg2://${APP_USER}:${APP_PASS}@127.0.0.1:5432/${APP_DB}"
echo
echo "If APP_DB_PASS was still CHANGE_ME, set a real password and re-run this script."
