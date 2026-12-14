set -euo pipefail
export LC_ALL=C
umask 077
[[ $EUID == 0 && $(cat /etc/socl/entorno) == SOCL-Lab-v1 ]] || exit 40
work=$(mktemp -d /var/tmp/socl-recuperar.XXXXXXXX)
clean() {
    [[ "$work" == /var/tmp/socl-recuperar.???????? && ! -L "$work" ]] || exit 45
    rm -rf --one-file-system -- "$work"
}
trap clean EXIT
# La salida de PID 1 retira a todos los hijos, aun si aborta una comprobación.
# No se monta nada en el namespace de los productos en uso.
timeout --kill-after=8s 300s unshare --mount --propagation private --net --pid \
    --ipc --uts --fork --kill-child=KILL --mount-proc \
    /usr/bin/python3 -IB -c "$1" "$work"
