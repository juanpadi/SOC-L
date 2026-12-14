set -euo pipefail
export LC_ALL=C
umask 077
[[ $EUID == 0 && $(cat /etc/socl/entorno) == SOCL-Lab-v1 ]] || exit 40
services=(wazuh-indexer wazuh-manager wazuh-dashboard filebeat socl-zabbix
          zabbix-agent zabbix-server postgresql@16-main php8.3-fpm nginx socl-monitor)
stopped() {
    local name
    for name in "${services[@]}"; do
        [[ $(systemctl show "$name" -p ActiveState --value) == inactive ]] || exit 42
    done
    [[ ! -e /var/lib/postgresql/16/main/postmaster.pid ]] || exit 42
    /usr/lib/postgresql/16/bin/pg_controldata /var/lib/postgresql/16/main |
        grep -Eq '^Database cluster state: +shut down$' || exit 42
    [[ -z $(ls -A /var/lib/postgresql/16/main/pg_tblspc) ]] || exit 43
}
stopped
packages=(wazuh-indexer wazuh-manager wazuh-dashboard filebeat postgresql-16
          zabbix-server-pgsql zabbix-frontend-php zabbix-agent php8.3-fpm nginx)
paths=(
    etc/socl opt/socl var/lib/socl var/lib/socl-zabbix
    etc/systemd/system/{filebeat.service.d,socl-monitor.service,socl-zabbix.service}
    etc/systemd/system/{wazuh-dashboard,wazuh-dashboard.service}
    usr/lib/systemd/system/{filebeat,wazuh-indexer,wazuh-manager}.service
    etc/{wazuh-indexer,wazuh-dashboard,filebeat} etc/default/{wazuh-dashboard,wazuh-indexer}
    var/ossec var/lib/{wazuh-indexer,filebeat} usr/share/wazuh-dashboard/{config,data}
    usr/share/filebeat/module/wazuh var/cache/socl/wazuh/wazuh-template.json
    etc/{zabbix,postgresql,postgresql-common,nginx,php/8.3} var/lib/postgresql
    etc/ssl/{private/ssl-cert-snakeoil.key,certs/ssl-cert-snakeoil.pem}
)
temp=$(mktemp -d /var/tmp/socl-copia.XXXXXXXX)
trap 'rm -f "$temp/socl-versiones.tsv"; rmdir "$temp"' EXIT
dpkg-query -W -f='${Package}\t${Version}\n' "${packages[@]}" > "$temp/socl-versiones.tsv"
tar -C / -cpf - --numeric-owner --acls --xattrs --warning=no-file-ignored \
    --exclude='var/ossec/tmp/*' "${paths[@]}" -C "$temp" socl-versiones.tsv | gzip -1c
stopped
