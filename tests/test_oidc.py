"""Cliente OIDC de SOCL con RSA efímero, transporte en memoria y misión descartable en la unidad del proyecto."""

import base64
import hashlib
import json
import secrets
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from integraciones import identidad
from socl import oidc, web
from socl.archive import Archive
from socl.mission import Mission
from socl.ubicacion import en_unidad_local
from tests.temporales import TemporaryDirectory

ORIGIN = "http://127.0.0.1:8765"
ISSUER = "http://127.0.0.4:18082/realms/socl"
TMP = Path(__file__).resolve().parents[1] / ".local" / "tmp"
CALLBACK = "/auth/callback"


class Flow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def setUp(self):
        self.provider = oidc.Provider(secrets.token_urlsafe(36))
        self.clock = self.enterContext(patch.object(oidc, "time"))
        self.clock.monotonic.return_value = 100.0
        self.clock.time.side_effect = time.time
        self.jwk = dict(
            jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key(), as_dict=True),
            kid="prueba",
            use="sig",
            alg="RS256",
        )
        self.tokens = dict(
            access_token=secrets.token_urlsafe(32),
            refresh_token=secrets.token_urlsafe(32),
            expires_in=120,
        )
        self.next_tokens = dict(
            access_token=secrets.token_urlsafe(32),
            refresh_token=secrets.token_urlsafe(32),
            expires_in=120,
        )
        self.current = dict(
            active=True,
            sub="identidad-de-ensayo",
            client_id="socl",
            iss=ISSUER,
            groups=["socl-operador", "yamcs-lectura"],
        )
        self.offline = False
        self.http = self.enterContext(patch.object(oidc, "_http", side_effect=self.respond))

    def respond(self, endpoint, body=None):
        if self.offline:
            raise OSError("Detalle privado del proveedor")
        if endpoint == "certs":
            self.assertIsNone(body)
            return {"keys": [self.jwk]}
        self.assertEqual(body["client_id"], "socl")
        self.assertEqual(body["client_secret"], self.provider.key)
        if endpoint == "token":
            return self.tokens if body["grant_type"] == "authorization_code" else self.next_tokens
        if endpoint == "token/introspect":
            return self.current.copy()
        if endpoint == "logout":
            return {}
        self.fail("Destino OIDC inesperado.")

    def prepare(self, url, *, signer=None, kid="prueba", omit=None, **changes):
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        now = int(time.time())
        claims = dict(
            sub=self.current["sub"],
            iss=ISSUER,
            aud="socl",
            azp="socl",
            iat=now - 10,
            exp=now + 120,
            nonce=query["nonce"],
            preferred_username="piloto",
            groups=self.current["groups"],
        )
        claims.update(changes)
        if omit:
            del claims[omit]
        self.tokens["id_token"] = jwt.encode(
            claims, signer or self.key, algorithm="RS256", headers={"kid": kid}
        )
        self.code = secrets.token_urlsafe(24)
        self.args = dict(code=self.code, state=query["state"], iss=ISSUER)
        return query

    def finish(self, **changes):
        url, cookie = self.provider.begin()
        self.prepare(url, **changes)
        return self.provider.finish(self.args, cookie)


class OidcTests(Flow):
    def test_firma_pkce_nonce_y_estado_de_un_solo_uso(self):
        url, browser = self.provider.begin()
        query = self.prepare(url)
        self.assertEqual(url.split("?")[0], ISSUER + "/protocol/openid-connect/auth")
        self.assertEqual(query["client_id"], "socl")
        self.assertEqual(query["response_type"], "code")
        self.assertEqual(query["redirect_uri"], ORIGIN + CALLBACK)
        self.assertEqual(query["code_challenge_method"], "S256")
        self.assertEqual(len({query["state"], query["nonce"], browser}), 3)
        self.assertNotIn(browser, url)
        self.assertNotIn(self.provider.key, url)
        name, session = self.provider.finish(self.args, browser)
        self.assertEqual((name, session.role), ("piloto", "operador"))
        (post,) = [c.args[1] for c in self.http.call_args_list if c.args[0] == "token"]
        self.assertEqual(post["grant_type"], "authorization_code")
        self.assertEqual(post["redirect_uri"], query["redirect_uri"])
        self.assertEqual(post["code"], self.code)
        verifier = post["code_verifier"]
        self.assertNotIn(verifier, url)
        self.assertRegex(verifier, r"^[a-zA-Z0-9._~-]{43,128}$")
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        self.assertEqual(
            query["code_challenge"], base64.urlsafe_b64encode(digest).decode().rstrip("=")
        )
        self.http.reset_mock()
        with self.assertRaises(oidc.Invalid):
            self.provider.finish(self.args, browser)
        self.http.assert_not_called()

    def test_callback_invalido_se_rechaza_antes_del_intercambio(self):
        for field in ("state", "cookie", "iss", "code", "timeout"):
            with self.subTest(field=field):
                url, browser = self.provider.begin()
                self.prepare(url)
                if field == "timeout":
                    self.clock.monotonic.return_value += 301
                elif field == "cookie":
                    browser = "otro-navegador"
                else:
                    self.args[field] = "" if field == "code" else "distinto"
                self.http.reset_mock()
                with self.assertRaises(oidc.Invalid):
                    self.provider.finish(self.args, browser)
                self.http.assert_not_called()

    def test_rechaza_firma_ajena_clave_desconocida_y_claims_invalidos(self):
        cases = [
            dict(signer=self.other_key),
            dict(kid="desconocida"),
            dict(iss=ISSUER + "/otro"),
            dict(aud="yamcs"),
            dict(azp="otro"),
            dict(nonce="otro"),
            dict(sub=""),
            dict(exp=int(time.time()) - 60),
            dict(iat=int(time.time()) + 90),
            *(dict(omit=k) for k in ("sub", "iat", "exp", "iss", "aud", "azp", "nonce")),
        ]
        for case in cases:
            with self.subTest(fields=list(case)), self.assertRaises(oidc.Invalid):
                self.finish(**case)
        for key, value in (("use", "enc"), ("alg", "RS512")):
            with patch.dict(self.jwk, {key: value}), self.assertRaises(oidc.Invalid):
                self.finish()

    def test_exige_un_rol_de_mision_en_ambos_tokens(self):
        for groups in (
            [],
            ["yamcs-lectura"],
            ["socl-operador", "socl-observador"],
            "socl-operador",
        ):
            with self.subTest(groups=groups), self.assertRaises(oidc.Denied):
                self.finish(groups=groups)
        for change in (
            dict(active=False),
            dict(active=1),
            dict(iss="otro"),
            dict(client_id="otro"),
            dict(sub="otra-persona"),
            dict(groups=["socl-observador"]),
            dict(groups=[]),
        ):
            with self.subTest(fields=list(change)), self.assertRaises(oidc.Invalid):
                with patch.dict(self.current, change):
                    self.finish(sub="identidad-de-ensayo", groups=["socl-operador"])

    def test_renovacion_rota_ambos_tokens_y_la_caducidad_cierra_el_acceso(self):
        _, session = self.finish()
        self.http.reset_mock()
        self.clock.monotonic.return_value += 100
        session.check()
        session.logout()
        renew, check, logout = (c.args for c in self.http.call_args_list)
        self.assertEqual((renew[0], renew[1]["grant_type"]), ("token", "refresh_token"))
        self.assertEqual(renew[1]["refresh_token"], self.tokens["refresh_token"])
        self.assertEqual(
            (check[0], check[1]["token"]), ("token/introspect", self.next_tokens["access_token"])
        )
        self.assertEqual(
            (logout[0], logout[1]["refresh_token"]), ("logout", self.next_tokens["refresh_token"])
        )
        self.http.reset_mock()
        self.clock.monotonic.return_value += 121
        with self.assertRaises(oidc.Invalid):
            session.check()
        self.http.assert_not_called()

    def test_rechaza_tokens_incompletos_o_vigencia_invalida_al_renovar(self):
        for changes in (
            dict(expires_in=True),
            dict(expires_in=-2),
            dict(expires_in=0),
            dict(expires_in=3601),
            dict(expires_in="120"),
            dict(access_token=""),
            dict(refresh_token=None),
        ):
            with self.subTest(changes=changes), patch.dict(self.next_tokens, changes):
                _, session = self.finish()
                self.clock.monotonic.return_value += 100
                with self.assertRaises(oidc.Invalid):
                    session.check()

    def test_limite_de_estados_pendientes_y_recuperacion_tras_caducidad(self):
        for _ in range(128):
            self.provider.begin()
        with self.assertRaises(OSError):
            self.provider.begin()
        self.clock.monotonic.return_value += 301
        self.provider.begin()
        self.assertEqual(len(self.provider.pending), 1)


class TransportTests(unittest.TestCase):
    def test_destino_fijo_sin_secretos_en_url_ni_redireccion(self):
        with patch.object(oidc.http.client, "HTTPConnection") as connect:
            conn = connect.return_value
            response = conn.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"active":true}'
            client = oidc.Provider("clave-sintetica")
            client._post("token/introspect", token="token-sintetico")
            self.assertEqual(connect.call_args.args, ("127.0.0.4", 18082))
            method, path, form, headers = conn.request.call_args.args
            self.assertEqual(
                (method, path), ("POST", "/realms/socl/protocol/openid-connect/token/introspect")
            )
            self.assertEqual(parse_qs(form)["client_secret"], [client.key])
            self.assertEqual(headers["Content-Type"], "application/x-www-form-urlencoded")
            conn.close.assert_called_once()
            for status, error in ((302, oidc.Invalid), (401, oidc.Invalid), (503, OSError)):
                response.status = status
                conn.reset_mock()
                with self.assertRaises(error):
                    oidc._http("certs")
                conn.request.assert_called_once_with(
                    "GET", "/realms/socl/protocol/openid-connect/certs"
                )
                conn.close.assert_called_once()


class WebOidcTests(Flow):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.password = secrets.token_urlsafe(24)
        cls.digest = web.PASSWORD.hash(cls.password)

    def setUp(self):
        super().setUp()
        self.assertTrue(en_unidad_local(TMP))
        self.assertEqual(TMP.resolve(), TMP)
        TMP.mkdir(parents=True, exist_ok=True)
        temp = Path(self.enterContext(TemporaryDirectory(dir=TMP)))
        identity = temp / "identidad"
        identity.mkdir()
        self.enterContext(patch.object(oidc, "BASE", identity))
        self.enterContext(patch.object(identidad, "BASE", identity))
        self.mission = self.enterContext(closing(Mission(Archive(temp / "escenario"))))
        self.store = self.mission.store
        self.enterContext(patch.object(web, "build_frontend"))
        self.client = self.console(self.provider)

    def console(self, provider):
        app = web.make_app(self.mission, scenario="ensayo", provider=provider)
        app.testing = True
        return app.test_client()

    def get(self, path, status=200, **options):
        response = self.client.get(path, base_url=ORIGIN, **options)
        self.assertEqual(response.status_code, status)
        return response

    def post(self, path, status, csrf="", **data):
        response = self.client.post(
            path, base_url=ORIGIN, json=data, headers={"Origin": ORIGIN, "X-CSRF": csrf}
        )
        self.assertEqual(response.status_code, status)
        return response

    def begin(self, **changes):
        response = self.get("/auth/login", 302)
        self.prepare(response.location, **changes)
        return response

    def sign_in(self):
        self.begin()
        callback = self.get(CALLBACK, 302, query_string=self.args)
        self.assertEqual(callback.location, "/")
        return self.get("/api/state").get_json()

    def test_contexto_publico_cookie_acotada_y_sesion_minima(self):
        context = self.get("/api/context")
        self.assertEqual(context.get_json(), dict(scenario="ensayo", sso=True))
        self.assertEqual(context.headers["Cache-Control"], "no-store")
        self.get("/api/state", 401)
        self.get("/api/events", 401)
        start = self.begin()
        cookie = self.client.get_cookie("socl_oidc", domain="127.0.0.1", path=CALLBACK)
        self.assertTrue(cookie.http_only)
        self.assertEqual((cookie.same_site, cookie.max_age), ("Lax", 300))
        self.assertNotIn(cookie.value, start.location)
        callback = self.get(CALLBACK, 302, query_string=self.args)
        self.assertEqual(callback.location, "/")
        self.assertEqual(callback.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(callback.headers["Cache-Control"], "no-store")
        self.assertIsNone(self.client.get_cookie("socl_oidc", domain="127.0.0.1", path=CALLBACK))
        local = self.client.get_cookie("socl_8765", domain="127.0.0.1")
        self.assertTrue(local.http_only)
        self.assertEqual(local.same_site, "Strict")
        state = self.get("/api/state")
        user = state.get_json()["user"]
        self.assertEqual(set(user), {"name", "role", "csrf"})
        self.assertEqual((user["name"], user["role"]), ("sso/piloto", "operador"))
        events = self.get("/api/events").get_json()["rows"]
        self.assertEqual(events[0]["actor"], "sso/piloto")
        exposed = (
            str(callback.headers)
            + callback.get_data(as_text=True)
            + state.get_data(as_text=True)
            + json.dumps(events)
        )
        for secret in (
            self.provider.key,
            self.code,
            cookie.value,
            self.password,
            self.tokens["access_token"],
            self.tokens["refresh_token"],
            self.tokens["id_token"],
        ):
            self.assertNotIn(secret, exposed)

    def test_rechazos_sin_datos_del_proveedor_ni_identidad(self):
        for values, result in (
            (dict(groups=[]), "denied"),
            (dict(groups=["socl-operador", "socl-observador"]), "denied"),
            (dict(preferred_username="nombre inválido"), "denied"),
            (dict(preferred_username="ensayo-temporal"), "denied"),
            (dict(nonce="otro"), "error"),
        ):
            with self.subTest(result=result):
                self.begin(**values)
                reply = self.get(CALLBACK, 302, query_string=self.args)
                self.assertEqual(reply.location, "/?sso=" + result)
                self.assertIsNone(
                    self.client.get_cookie("socl_oidc", domain="127.0.0.1", path=CALLBACK)
                )
                self.get("/api/state", 401)
        self.begin()
        self.client.delete_cookie("socl_oidc", domain="127.0.0.1", path=CALLBACK)
        self.assertEqual(self.get(CALLBACK, 302, query_string=self.args).location, "/?sso=error")
        self.begin()
        self.offline = True
        for reply in (
            self.get(CALLBACK, 302, query_string=self.args),
            self.get("/auth/login", 302),
        ):
            self.assertEqual(reply.location, "/?sso=unavailable")
            self.assertNotIn("Detalle privado", reply.get_data(as_text=True))
        self.get("/api/state", 401)
        rows = [r for r in self.store.rows("events", 100) if r["kind"] == "ACCESO FALLIDO"]
        self.assertTrue(rows)
        self.assertEqual({r["actor"] for r in rows}, {"sso"})
        self.assertNotIn(self.code, json.dumps(rows))

    def test_autorizacion_csrf_y_cierre_central(self):
        state = self.sign_in()
        csrf = state["user"]["csrf"]
        action = dict(code="STEP60", rev=state["rev"])
        self.post("/api/action", 403, **action)
        self.post("/api/logout", 403, "incorrecto")
        self.assertEqual(self.store.read()["rev"], state["rev"])
        self.post("/api/action", 200, csrf, **action)
        self.assertEqual(
            self.post("/api/logout", 200, csrf).get_json(), dict(ok=True, central=True)
        )
        self.assertEqual(self.http.call_args.args[0], "logout")
        self.get("/api/state", 401)
        self.current["groups"] = ["socl-observador"]
        observer = self.sign_in()
        self.assertEqual(observer["user"]["role"], "observador")
        self.post("/api/action", 403, observer["user"]["csrf"], code="STEP60", rev=observer["rev"])
        self.assertEqual(self.store.read()["rev"], observer["rev"])

    def test_revocacion_cambio_de_rol_caducidad_y_caida_invalidan_sesion(self):
        for reason in ("revocada", "otro-rol", "vencida", "caida"):
            with self.subTest(reason=reason), patch.dict(self.current):
                state = self.sign_in()
                if reason == "revocada":
                    self.current["active"] = False
                elif reason == "otro-rol":
                    self.current["groups"] = ["socl-observador"]
                elif reason == "vencida":
                    self.clock.monotonic.return_value += 121
                else:
                    self.offline = True
                response = self.post(
                    "/api/action", 401, state["user"]["csrf"], code="STEP60", rev=state["rev"]
                )
                self.assertNotIn("Detalle privado", response.get_data(as_text=True))
                self.assertEqual(self.store.read()["rev"], state["rev"])
                self.offline = False
            self.get("/api/state", 401)

    def test_salida_local_sobrevive_a_caida_y_caducidad_del_servidor(self):
        state = self.sign_in()
        self.offline = True
        result = self.post("/api/logout", 200, state["user"]["csrf"])
        self.assertEqual(result.get_json(), dict(ok=True, central=False))
        self.assertIsNone(self.client.get_cookie("socl_8765", domain="127.0.0.1"))
        self.offline = False
        self.get("/api/state", 401)
        self.sign_in()
        with patch.object(web, "monotonic", return_value=time.monotonic() + web.TTL + 1):
            self.get("/api/state", 401)
        self.get("/api/state", 401)

    def test_emergencia_local_no_habilita_una_cuenta_migrada(self):
        self.store.set_account("respaldo", "observador", self.digest)
        self.store.set_account("migrada", "operador", self.digest)
        oidc.reservation("migrada").write_text("identidad-sintetica")
        self.offline = True
        rejected = self.post("/api/login", 401, name="migrada", password=self.password)
        unknown = self.post("/api/login", 401, name="desconocida", password=self.password)
        self.assertEqual(rejected.get_json(), unknown.get_json())
        self.post("/api/login", 200, name="respaldo", password=self.password)
        state = self.get("/api/state").get_json()
        self.assertEqual(state["user"]["name"], "respaldo")
        self.assertEqual(state["user"]["role"], "observador")
        self.assertEqual(
            self.post("/api/logout", 200, state["user"]["csrf"]).get_json(), dict(ok=True)
        )
        self.http.assert_not_called()
        self.client = self.console(None)
        self.assertEqual(self.get("/api/context").get_json(), dict(scenario="ensayo", sso=False))
        self.get("/auth/login", 404)
        self.get(CALLBACK, 404)
        self.post("/api/login", 200, name="respaldo", password=self.password)

    def test_reserva_termina_sesion_local_anterior_a_migracion_aun_sin_clave_oidc(self):
        self.store.set_account("turno", "operador", self.digest)
        with patch("builtins.print"):
            provider = oidc.Provider.configured()
        self.assertIsNotNone(provider)
        self.client = self.console(provider)
        self.assertEqual(self.get("/auth/login", 302).location, "/?sso=unavailable")
        self.post("/api/login", 200, name="turno", password=self.password)
        state = self.get("/api/state").get_json()
        oidc.reservation("turno").write_text("identidad-sintetica")
        self.post("/api/action", 401, state["user"]["csrf"], code="STEP60", rev=state["rev"])
        self.assertEqual(self.store.read()["rev"], state["rev"])
        self.post("/api/login", 401, name="turno", password=self.password)
        self.http.assert_not_called()
