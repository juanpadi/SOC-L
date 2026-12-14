#!/bin/bash
# Sólo en la distribución de laboratorio ya aislada por el instalador.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l LC_ALL=C
cd /opt/socl/zabbix
[[ $(cat /etc/socl/entorno) == SOCL-Lab-v1 ]]
. /etc/os-release
[[ $EUID == 0 && $ID == ubuntu && $VERSION_ID == 24.04 ]]
[[ -x /usr/sbin/policy-rc.d ]]
policy=0
/usr/sbin/policy-rc.d nginx start >/dev/null 2>&1 || policy=$?
[[ $policy == 101 ]] || { echo "Falta la política de arranque manual del laboratorio." >&2; exit 1; }

apt=(apt-get -o DPkg::Lock::Timeout=240 -o Acquire::Retries=3 -o Acquire::Languages=none)
deps=(python3-yaml python3-bcrypt curl openssl gnupg ca-certificates procps iproute2 tar ed diffutils
      lsb-release libcap2-bin postgresql-16 nginx-light php8.3-fpm php8.3-pgsql)
"${apt[@]}" install -y --no-install-recommends "${deps[@]}"
if ! dpkg-query -W -f='${Version}' zabbix-server-pgsql 2>/dev/null | grep -qE '(^|:)7\.0\.'; then
    tmp=$(mktemp -d)
    trap 'rm -f "$tmp/release.deb" "$tmp/zabbix.gpg"; rmdir "$tmp"' EXIT
    file=zabbix-release_7.0-4+ubuntu24.04_all.deb
    curl -fsSL --retry 3 --max-time 45 "https://repo.zabbix.com/zabbix/7.0/ubuntu/pool/main/z/zabbix-release/$file" -o "$tmp/release.deb"
    echo "2ace651d475a94c1cda5215037fdce5a21f7438384176fff7f3ca8433b8ea561  $tmp/release.deb" | sha256sum -c -
    dpkg-deb --fsys-tarfile "$tmp/release.deb" | tar -xOf - ./usr/share/keyrings/zabbix.gpg >"$tmp/zabbix.gpg"
    install -m 0644 "$tmp/zabbix.gpg" /usr/share/keyrings/socl-zabbix.gpg
    echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/socl-zabbix.gpg] https://repo.zabbix.com/zabbix/7.0/ubuntu noble main' >/etc/apt/sources.list.d/socl-zabbix.list
    "${apt[@]}" -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/socl-zabbix.list -o Dir::Etc::sourceparts=- -o APT::Get::List-Cleanup=0 update
fi
packages=(zabbix-server-pgsql zabbix-frontend-php zabbix-sql-scripts zabbix-agent)
for pkg in "${packages[@]}"; do
    apt-cache policy "$pkg" | grep -E 'Candidate: ([1-9][0-9]*:)?7\.0\.' >/dev/null || { echo "Sin paquete 7.0 para $pkg" >&2; exit 1; }
done
"${apt[@]}" install -y --no-install-recommends "${packages[@]}"
systemctl disable nginx postgresql php8.3-fpm zabbix-server zabbix-agent
