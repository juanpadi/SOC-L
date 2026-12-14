#!/bin/bash
# Sólo SOCL-Lab, Ubuntu 24.04 amd64. Se ejecuta desde lab.sh.
set -euo pipefail
test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1
cache=/var/cache/socl/wazuh
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l
apt-get -q -y -o DPkg::Lock::Timeout=180 --no-install-recommends install \
    python3-yaml python3-bcrypt ca-certificates curl openssl lsb-release libcap2-bin
install -d -m 0700 "$cache"
cd "$cache"
cat > SHA256SUMS <<'EOF'
dc47340830b37007d18c86c779d480a4bfc86f2da43d4476a0b439d002f9e14b  filebeat_7.10.2-2_amd64.deb
9f70dcdb74ea984d724ac4e7892dcc09084d8eb501ed5cdda8a73d0030fb6853  wazuh-dashboard_4.14.11-1_amd64.deb
da539e3153b7b0a7b847ada90ec963eeda7932ebbd92ebfcdeb1bdedb69fdd25  wazuh-indexer_4.14.11-1_amd64.deb
73608547eb1b7d5c5c0bf9effb014b5757fbfefdea60554f3000d6a5e7bfb167  wazuh-manager_4.14.11-1_amd64.deb
b2d182f49cc68957849e77fd2d79528fd2273ebaec1106c9661c9e320577a089  wazuh-template.json
7a8c67c47b22f89ab271b7e35f108f18b2215b7aa411cdd23c9994393070d38d  wazuh-filebeat-0.5.tar.gz
EOF
while read -r sha file; do
    case "$file" in
        wazuh-template.json) url=https://raw.githubusercontent.com/wazuh/wazuh/v4.14.11/extensions/elasticsearch/7.x/wazuh-template.json ;;
        wazuh-filebeat-0.5.tar.gz) url="https://packages.wazuh.com/4.x/filebeat/$file" ;;
        *.deb)
            name=${file%%_*}
            url="https://packages.wazuh.com/4.x/apt/pool/main/${name:0:1}/$name/$file" ;;
        *) exit 1 ;;
    esac
    if ! [ -f "$file" ] || ! echo "$sha  $file" | sha256sum --check --status; then
        curl -q --proto '=https' --fail --silent --show-error --retry 3 -o "$file.part" "$url"
        echo "$sha  $file.part" | sha256sum --check
        mv -- "$file.part" "$file"
    fi
done < SHA256SUMS
sha256sum --check SHA256SUMS
# 4.14.11 pide reiniciar systemd-sysctl en postinst. El kernel WSL es compartido.
# Enmascarar exclusivamente el fichero del producto y omitir esa llamada de dpkg.
ln -sfn /dev/null /etc/sysctl.d/wazuh-indexer.conf
install -d -m 0700 skip-sysctl
cat > skip-sysctl/systemctl <<'SYSTEMCTL'
#!/bin/bash
if [[ "$*" == "restart systemd-sysctl.service" ]]; then exit 0; fi
exec /usr/bin/systemctl "$@"
SYSTEMCTL
chmod 0700 skip-sysctl/systemctl
while read -r sha file; do
    [[ "$file" == *.deb ]] || continue
    package=${file%%_*}
    if [ "$(dpkg-query -W -f='${db:Status-Status} ${Version}' "$package" 2>/dev/null || :)" != "installed $(dpkg-deb -f "$file" Version)" ]; then
        PATH="$cache/skip-sysctl:$PATH" dpkg -i "$file"
    fi
    systemctl disable "$package"
done < SHA256SUMS
systemctl disable wazuh-indexer-performance-analyzer
tar -xzf wazuh-filebeat-0.5.tar.gz -C /usr/share/filebeat/module --no-same-owner
systemctl daemon-reload
