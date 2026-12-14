#!/bin/bash
# Operaciones locales y explícitas. No habilita unidades para el arranque del sistema.
set -euo pipefail
test "$(id -u)" = 0 && test "$(cat /etc/socl/entorno)" = SOCL-Lab-v1 || exit 2
cd /opt/socl/wazuh
export PYTHONDONTWRITEBYTECODE=1
detener() {
    systemctl stop wazuh-dashboard wazuh-manager
    systemctl stop filebeat
    systemctl stop wazuh-indexer
}
esperar() {
    local intento
    for intento in {1..90}; do
        if python3 control.py estado | grep -q '"connected": true'; then
            return
        fi
        sleep 1
    done
    python3 control.py estado >&2
    return 1
}
iniciar() {
    systemctl start wazuh-indexer
    systemctl start wazuh-manager filebeat wazuh-dashboard
    esperar
}
instalar() {
    if systemctl is-active --quiet wazuh-indexer wazuh-manager wazuh-dashboard filebeat; then
        detener
    fi
    bash paquetes.sh
    python3 configurar.py
    systemctl start wazuh-indexer
    (
        cd /etc/socl/wazuh
        export JAVA_HOME=/usr/share/wazuh-indexer/jdk OPENSEARCH_CONF_DIR=/etc/wazuh-indexer
        bash /usr/share/wazuh-indexer/plugins/opensearch-security/tools/securityadmin.sh \
            -cd /etc/wazuh-indexer/opensearch-security -cacert root-ca.pem -cert admin.pem \
            -key admin-key.pem -icl -h 127.0.0.1 -p 9200
    )
    python3 control.py preparar
    iniciar
    python3 control.py visor
}

case "${1:-}" in
    instalar) instalar ;;
    iniciar) iniciar ;;
    detener) detener ;;
    estado|credenciales) exec python3 control.py "$1" ;;
    logtest|ensayo|persistencia) exec python3 ensayo.py "$@" ;;
    *) echo 'Uso: lab.sh instalar|iniciar|detener|estado|credenciales|logtest|ensayo|persistencia ID' >&2
       exit 2 ;;
esac
