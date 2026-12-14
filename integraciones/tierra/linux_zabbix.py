"""Controles adicionales a los del rol nativo de Zabbix del escenario."""

import json
from urllib.parse import parse_qs

ACTIONS = frozenset(
    {
        "dashboard.view",
        "dashboard.list",
        "dashboard.config.hash",
        "dashboard.print",
        "host.view",
        "host.view.refresh",
        "host.dashboard.view",
        "charts.view",
        "charts.view.json",
        "problem.view",
        "problem.view.csv",
        "problem.view.refresh",
        "latest.view",
        "latest.view.refresh",
        "widget.item.view",
        "widget.itemhistory.view",
        "widget.graph.view",
        "notifications.get",
        "softwareversioncheck.get",
        "menu.popup",
        "popup.generic",
        "timeselector.calc",
        # Estado temporal de los filtros del propio lector. No cambia datos observados.
        "timeselector.update",
        "tabfilter.profile.update",
        "profile.update",
    }
)
RPC = frozenset(
    {
        "zabbix.status",
        "screen.get",
        "trigger.get",
        "multiselect.get",
        "item_value_type.get",
        "patternselect.get",
    }
)
MULTI = frozenset({"hostGroup", "hosts", "items", "graphs", "triggers", "dashboard"})


def permit(method, path, media, body):
    endpoint, _, query = path.partition("?")
    if method not in ("GET", "POST") or (method == "GET" and body):
        return False
    if endpoint not in ("/zabbix.php", "/jsrpc.php", "/history.php", "/tr_events.php"):
        return method == "GET"
    try:

        def decode(raw):
            return {
                k: values[-1] if len(values) == 1 else None
                for k, values in parse_qs(raw, keep_blank_values=True, max_num_fields=256).items()
            }

        params = decode(query)
        if body:
            form = media.partition(";")[0].strip().lower()
            if form in ("application/json", "application/json-rpc", "application/jsonrequest"):
                extra = json.loads(body)
            elif form == "application/x-www-form-urlencoded":
                extra = decode(body.decode())
            else:
                return False
            if type(extra) is not dict or any(
                name in extra and name in params for name in ("action", "method", "object_name")
            ):
                return False
            params.update(extra)
        if endpoint == "/jsrpc.php":
            return params.get("method") in RPC and params.get("object_name", "hosts") in MULTI
        if endpoint == "/history.php":
            return params.get("action", "showgraph") in {
                "showgraph",
                "showvalues",
                "showlatest",
                "showplain",
            }
        if endpoint == "/tr_events.php":
            return method == "GET"
        return params.get("action") in ACTIONS and (
            params["action"] != "popup.generic"
            or params.get("srctbl") in {"hosts", "host_groups", "items", "graphs", "triggers"}
        )
    except (TypeError, ValueError, RecursionError):
        return False
