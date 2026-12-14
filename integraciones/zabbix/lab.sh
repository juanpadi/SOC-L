#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && $(cat /etc/socl/entorno) == SOCL-Lab-v1 ]] || exit 1
export PYTHONDONTWRITEBYTECODE=1
cd /opt/socl/zabbix
case "${1:-}" in
    instalar)
        bash paquetes.sh
        python3 configurar.py instalar
        ;;
    iniciar)
        systemctl start postgresql@16-main
        systemctl start zabbix-agent zabbix-server php8.3-fpm nginx
        systemctl start socl-zabbix
        ;;
    detener)
        systemctl stop socl-zabbix
        systemctl stop zabbix-agent zabbix-server php8.3-fpm nginx
        systemctl stop postgresql@16-main
        ;;
    estado|credenciales|credenciales-admin|validar|comprobar)
        python3 configurar.py "$1"
        ;;
    *)
        echo "Uso del laboratorio Zabbix: lab.sh instalar|iniciar|detener|estado|credenciales|credenciales-admin|validar|comprobar" >&2
        exit 2
        ;;
esac
