"""Alcance del cliente SAML. No utiliza Keycloak ni WSL."""

import base64
import unittest

from integraciones.wazuh import cliente_saml as saml


class WazuhSAML(unittest.TestCase):
    def setUp(self):
        self.config = saml.client_config(base64.b64encode(b"0" * 400).decode())
        self.groups = [{"id": "g1", "name": saml.GROUP}, {"id": "g2", "name": "otro"}]
        self.roles = []
        self.mapping = []
        self.writes = 0

    def request(self, method, path, data=None):
        if path == "/groups" and method == "GET":
            return self.groups
        if method == "POST":
            self.writes += 1
        if path == "/clients/c1/roles":
            if method == "POST":
                self.roles.append(dict(data, id="r1", clientRole=True))
                return
            return self.roles
        if path == "/clients/c1/roles/" + saml.GROUP and method == "GET":
            return self.roles[0]
        if path == "/groups/g1/role-mappings/clients/c1":
            if method == "POST":
                self.mapping.extend(data)
                return
            return self.mapping
        self.fail(f"Operación inesperada {method} {path}")

    def test_scoped_signed_assertion(self):
        saml.verify_client(self.config)
        attrs = self.config["attributes"]
        self.assertEqual(attrs["saml.signature.algorithm"], "RSA_SHA256")
        self.assertEqual(attrs["saml_name_id_format"], "persistent")
        self.assertEqual(attrs["saml.assertion.lifespan"], "120")
        for name in ("saml.client.signature", "saml.server.signature", "saml.assertion.signature"):
            self.assertEqual(attrs[name], "true")
        with self.assertRaises(ValueError):
            saml.client_config("corto")

    def test_reject_scope_and_unexpected_bindings(self):
        for field, value in (
            ("clientId", "otro"),
            ("protocol", "openid-connect"),
            ("fullScopeAllowed", True),
            ("optionalClientScopes", ["roles"]),
            ("defaultClientScopes", ["roles"]),
            ("protocolMappers", self.config["protocolMappers"] * 2),
            ("redirectUris", ["https://localhost:18443/*"]),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                saml.verify_client(self.config | {field: value})

    def test_authorized_group_idempotent(self):
        saml.bind_role(self.request, "c1")
        saml.bind_role(self.request, "c1")
        self.assertEqual(self.writes, 2)
        self.assertEqual(len(self.mapping), 1)
        self.assertEqual(self.mapping[0]["name"], "wazuh-lectura")

    def test_no_new_mapping_in_an_ambiguous_scope(self):
        self.groups.append(dict(self.groups[0], id="g3"))
        with self.assertRaises(ValueError):
            saml.bind_role(self.request, "c1")
        self.groups.pop()
        for roles in (
            [{"name": "admin"}],
            [{"name": saml.GROUP}, {"name": "invitado"}],
            [{"name": saml.GROUP, "composite": True, "clientRole": True}],
            [{"name": saml.GROUP, "composite": False, "clientRole": False}],
        ):
            self.roles = roles
            with self.assertRaises(ValueError):
                saml.bind_role(self.request, "c1")
        self.assertEqual(self.writes, 0)
