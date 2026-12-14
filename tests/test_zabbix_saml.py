"""Contratos SAML sin WSL, servidores ni credenciales de usuario."""

import base64
import sys
import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import Mock, patch

from integraciones.zabbix import cliente_saml as client

ROOT = Path(__file__).resolve().parents[1]
# Muestra de transporte. Sólo OpenSSL en el SP valida el certificado X.509.
CERT = base64.b64encode(b"0" + bytes(300)).decode("ascii")


def guest_module():
    spec = spec_from_file_location("saml", ROOT / "integraciones" / "zabbix" / "saml.py")
    module = module_from_spec(spec)
    with patch.dict(sys.modules, {"configurar": Mock()}):
        spec.loader.exec_module(module)
    return module


class SamlTest(unittest.TestCase):
    def test_local_destinations_and_mandatory_signatures(self):
        config = client.cliente(CERT)
        self.assertEqual(config["clientId"], guest_module().SP)
        self.assertEqual(config["redirectUris"], [client.SP + "?acs", client.SP + "?sls"])
        self.assertFalse(config["fullScopeAllowed"])
        self.assertEqual(config["defaultClientScopes"], [])
        attrs = config["attributes"]
        for required in ("client.signature", "server.signature", "assertion.signature", "encrypt"):
            self.assertEqual(attrs["saml." + required], "true")
        self.assertTrue(attrs["saml.encryption.algorithm"].endswith("#aes256-gcm"))
        self.assertEqual(attrs["saml.signature.algorithm"], "RSA_SHA256")
        self.assertFalse(any("private" in k for k in attrs))

    def test_immutable_principal_separate_from_local_usernames(self):
        identity, membership = client.cliente(CERT)["protocolMappers"]
        self.assertEqual(identity["protocolMapper"], "saml-user-property-mapper")
        self.assertEqual(identity["config"]["user.attribute"], "id")
        self.assertEqual(identity["config"]["attribute.name"], "kc_id")
        self.assertEqual(membership["protocolMapper"], "saml-group-membership-mapper")
        self.assertEqual(membership["config"]["full.path"], "false")
        self.assertEqual(membership["config"]["attribute.name"], "groups")

    def test_reject_ambiguous_or_disabled_idp_key(self):
        entry = {"kid": "active", "status": "ACTIVE", "use": "SIG", "certificate": CERT}
        keys = {"active": {"RS256": "active"}, "keys": [entry]}
        self.assertEqual(client.idp_cert(keys), CERT)
        for values in (
            [],
            [entry, entry],
            [dict(entry, use="ENC")],
            [dict(entry, status="DISABLED")],
            [dict(entry, kid="old")],
            [dict(entry, certificate="bad!")],
        ):
            with self.subTest(count=len(values)), self.assertRaises(ValueError):
                client.idp_cert(dict(keys, keys=values))

    def test_refuse_to_replace_another_saml_directory(self):
        module = guest_module()
        api = Mock(return_value=[{"name": "otro directorio"}])
        with self.assertRaises(RuntimeError):
            module.activate(api)
        self.assertEqual(api.call_count, 1)
        self.assertEqual(api.call_args.args[0], "userdirectory.get")

    def test_defaults_alone_do_not_remove_existing_permissions(self):
        module = guest_module()
        rules = {
            k: "0"
            for k in (
                "api.access",
                "ui.default_access",
                "actions.default_access",
                "modules.default_access",
                "services.read.mode",
                "services.write.mode",
            )
        }
        rules.update(
            ui=[{"name": name, "status": "1"} for name in module.UI],
            actions=[{"name": "execute_scripts", "status": "0"}],
            modules=[],
        )
        api = Mock(return_value=[{"type": "1", "rules": rules}])
        self.assertTrue(module.restricted(api))
        rules["actions"][0]["status"] = "1"
        self.assertFalse(module.restricted(api))
        rules["actions"][0]["status"] = "0"
        rules["api.access"] = "1"
        self.assertFalse(module.restricted(api))

    def test_reject_broader_host_rights_or_group_match(self):
        module = guest_module()
        rights = [{"id": "23", "permission": "2"}]
        match = {"name": "zabbix-lectura", "roleid": "5", "user_groups": [{"usrgrpid": "15"}]}
        row = {
            "provision_status": "1",
            "username_attribute": "kc_id",
            "group_name": "groups",
            "provision_groups": [match],
        }

        def mapped():
            api = Mock(
                side_effect=[
                    [{"roleid": "5"}],
                    [
                        {
                            "users_status": "0",
                            "usrgrpid": "15",
                            "hostgroup_rights": rights,
                            "templategroup_rights": [],
                        }
                    ],
                    [{"groupid": "23"}],
                    [{"usrgrpid": "9"}],
                ]
            )
            return module.mapped(api, row, "9")

        self.assertTrue(mapped())
        match["name"] = "*"
        self.assertFalse(mapped())
        match["name"] = "zabbix-lectura"
        rights[0]["permission"] = "3"
        self.assertFalse(mapped())
