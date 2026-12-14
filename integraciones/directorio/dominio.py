"""Laboratorio desechable. Se invoca sólo en la raíz privada de aislar.py."""

import base64
import hashlib
import http.cookiejar
import json
import os
import re
import secrets
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

DOMAIN = "id.socl.test"
DC = "dc1." + DOMAIN
DN = "DC=id,DC=socl,DC=test"
IP = "192.0.2.12"
USER = "ensayo-persona"
GROUP = "Aula-Consulta"
BIND = "lector-federacion"
KC = Path("/srv/keycloak-26.8.2")
JDK = Path("/usr/lib/jvm/java-21-openjdk-amd64")
ORIGIN = "https://sso.id.socl.test:18443"
REALM = "directorio"
OIDC = "/realms/" + REALM + "/protocol/openid-connect"
ADMIN = "/admin/realms/" + REALM
LDAP = "ldaps://" + DC + ":636"
CALLBACK = "https://sso.id.socl.test:18083/retorno"
STAGE = "entorno"
ADMIN_CHANGES = []
LOG = Path("/root/estado.log")


def password():
    return "Zb8!" + secrets.token_urlsafe(36)


def check(value):
    if not value:
        raise ValueError(STAGE)


def emit(**data):
    print(json.dumps(data), flush=True)


def stage(value):
    global STAGE
    STAGE = value


def run(*args, stdin=None, timeout=60):
    task = subprocess.run(args, input=stdin or b"", capture_output=True, timeout=timeout)
    if task.returncode:
        # Sólo categorías de diagnóstico. Las salidas crudas pueden contener DN o secretos.
        text = task.stderr + task.stdout
        tags = [
            k
            for k in (
                "No such file",
                "Permission denied",
                "Cannot open",
                "not found",
                "invalid",
                "Unable",
                "already exists",
                "no such option",
                "Insufficient",
                "Traceback",
                "undefined symbol",
                "Operation not permitted",
                "Unknown",
                "ModuleNotFoundError",
                "Connection refused",
            )
            if k.encode() in text
        ]
        emit(codigo=task.returncode, diagnostico=tags)
        raise RuntimeError(STAGE)
    return task.stdout.decode("utf8", "replace")


def samba(*args):
    # Mismo punto de entrada que /usr/bin/samba-tool. Las claves no forman
    # parte de la línea de comando ni se heredan por el resto de los procesos.
    result = run(
        "python3",
        "-IB",
        "-c",
        "import json,sys; from samba.netcmd.main import samba_tool;sys.exit(samba_tool(*json.load(sys.stdin)))",
        stdin=json.dumps(args).encode(),
    )
    if args[:2] in (
        ("user", "create"),
        ("user", "disable"),
        ("user", "enable"),
        ("group", "add"),
        ("group", "addmembers"),
        ("group", "removemembers"),
    ):
        ADMIN_CHANGES.append(" ".join(args[:2]))
    return result


def begin(*args, **options):
    with LOG.open("ab") as log:
        return subprocess.Popen(
            args,
            stdout=log,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            **options,
        )


def stop(child):
    if child and child.poll() is None:
        os.killpg(child.pid, signal.SIGTERM)
        try:
            child.wait(18)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait(5)


def wait(test, child, seconds=60):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        check(child.poll() is None)
        try:
            if test():
                return
        except OSError:
            pass
        time.sleep(0.25)
    raise TimeoutError(STAGE)


def certificates():
    stage("certificados")
    p = Path("/etc/samba/tls")
    p.mkdir(mode=0o700, exist_ok=True)
    p.chmod(0o700)
    run(
        "openssl",
        "req",
        "-x509",
        "-newkey",
        "rsa:3072",
        "-sha256",
        "-nodes",
        "-days",
        "2",
        "-subj",
        "/CN=CA efimera SOCL",
        "-addext",
        "basicConstraints=critical,CA:TRUE",
        "-keyout",
        "/root/ca.key",
        "-out",
        p / "ca.crt",
    )
    run(
        "openssl",
        "req",
        "-new",
        "-newkey",
        "rsa:3072",
        "-nodes",
        "-subj",
        "/CN=" + DC,
        "-keyout",
        p / "dc.key",
        "-out",
        "/root/pedido",
    )
    Path("/root/ext").write_text(
        f"basicConstraints=critical,CA:FALSE\nsubjectAltName=DNS:{DC}\nextendedKeyUsage=serverAuth\n"
    )
    run(
        "openssl",
        "x509",
        "-req",
        "-sha256",
        "-days",
        "1",
        "-in",
        "/root/pedido",
        "-CA",
        p / "ca.crt",
        "-CAkey",
        "/root/ca.key",
        "-set_serial",
        "1",
        "-extfile",
        "/root/ext",
        "-out",
        p / "dc.crt",
    )
    (p / "dc.key").chmod(0o600)
    shutil.copyfile(p / "ca.crt", "/srv/ca.crt")
    Path("/srv/ca.crt").chmod(0o644)
    run(
        "openssl",
        "req",
        "-new",
        "-newkey",
        "rsa:3072",
        "-nodes",
        "-subj",
        "/CN=sso.id.socl.test",
        "-keyout",
        "/srv/sso.key",
        "-out",
        "/root/pedido",
    )
    Path("/root/ext").write_text(
        "basicConstraints=critical,CA:FALSE\nsubjectAltName=DNS:sso.id.socl.test\nextendedKeyUsage=serverAuth\n"
    )
    run(
        "openssl",
        "x509",
        "-req",
        "-sha256",
        "-days",
        "1",
        "-in",
        "/root/pedido",
        "-CA",
        p / "ca.crt",
        "-CAkey",
        "/root/ca.key",
        "-set_serial",
        "2",
        "-extfile",
        "/root/ext",
        "-out",
        "/srv/sso.crt",
    )
    for name in ("/srv/sso.crt", "/srv/sso.key"):
        os.chown(name, 65534, 65534)
        Path(name).chmod(0o600)
    Path("/root/ca.key").unlink()


def tls(name=DC, ca="/srv/ca.crt"):
    context = ssl.create_default_context(cafile=ca)
    with socket.create_connection((IP, 636), timeout=2) as conn:
        with context.wrap_socket(conn, server_hostname=name) as channel:
            return channel.version()


def prove_tls():
    stage("identidad LDAPS")
    proto = tls()
    check(proto in ("TLSv1.2", "TLSv1.3"))
    for opts in (dict(name="ajeno.id.socl.test"), dict(ca=None)):
        try:
            tls(**opts)
        except ssl.SSLCertVerificationError:
            continue
        raise RuntimeError(STAGE)
    return proto


class Domain:
    def account_enabled(self):
        return enabled()

    def __init__(self):
        self.bind = password()
        self.secret = password()
        self.child = None
        self.copy = Path("/root/inicial.tar")

    def provision(self):
        stage("aprovisionamiento AD")
        for folder in (
            "run/samba",
            "var/lib/samba",
            "var/cache/samba",
            "var/log/samba",
            "etc/samba",
        ):
            Path("/" + folder).mkdir(exist_ok=True, parents=True)
        config = Path("/etc/samba/smb.conf")
        config.unlink(missing_ok=True)
        samba(
            "domain",
            "provision",
            "--realm=" + DOMAIN.upper(),
            "--domain=SOCLLAB",
            "--server-role=dc",
            "--dns-backend=SAMBA_INTERNAL",
            "--host-name=dc1",
            "--host-ip=" + IP,
            "--use-rfc2307",
            "--adminpass=" + password(),
        )
        certificates()
        block = """
    interfaces = lo
    bind interfaces only = yes
    ldap server require strong auth = yes
    tls enabled = yes
    tls keyfile = /etc/samba/tls/dc.key
    tls certfile = /etc/samba/tls/dc.crt
    tls cafile = /etc/samba/tls/ca.crt
    log level = 1 auth_audit:3 dsdb_audit:5
"""
        text = re.sub(r"(?im)^\s*dns forwarder\s*=.*$", "", config.read_text())
        check(text.count("[global]") == 1)
        config.write_text(text.replace("[global]", "[global]\n" + block))
        shutil.copyfile("/var/lib/samba/private/krb5.conf", "/etc/krb5.conf")
        stage("política de dominio")
        samba(
            "domain",
            "passwordsettings",
            "set",
            "--complexity=on",
            "--history-length=12",
            "--min-pwd-length=14",
            "--max-pwd-age=90",
            "--account-lockout-threshold=5",
            "--account-lockout-duration=15",
            "--reset-account-lockout-after=15",
        )
        stage("unidades organizativas")
        for unit in ("Personas", "Servicios", "Grupos"):
            samba("ou", "create", "OU=" + unit)
        stage("altas del ensayo")
        samba("user", "create", BIND, self.bind, "--userou=OU=Servicios")
        samba(
            "user",
            "create",
            USER,
            self.secret,
            "--userou=OU=Personas",
            "--given-name=Persona",
            "--surname=Sintetica",
            "--mail-address=persona@id.socl.test",
        )
        samba("group", "add", GROUP, "--groupou=OU=Grupos")
        samba("group", "addmembers", GROUP, USER)
        check(USER in samba("group", "listmembers", GROUP))
        stage("resguardo detenido")
        run(
            "tar",
            "--acls",
            "--xattrs",
            "--xattrs-include=*",
            "--numeric-owner",
            "-cpf",
            self.copy,
            "-C",
            "/",
            "var/lib/samba",
            "etc/samba",
            "var/cache/samba",
        )
        self.digest = self.hash()
        emit(
            dominio=DOMAIN, samba=run("samba", "--version").strip(), unidades=3, perfil_lector=True
        )

    def hash(self):
        with self.copy.open("rb") as f:
            return hashlib.file_digest(f, "sha256").digest()

    def restore(self):
        self.stop()
        stage("restauración en frío")
        check(self.hash() == self.digest)
        for folder in ("var/lib/samba", "etc/samba", "var/cache/samba"):
            old = Path("/root/retiro-" + secrets.token_hex(6))
            Path("/" + folder).rename(old)
        run(
            "tar",
            "--acls",
            "--xattrs",
            "--xattrs-include=*",
            "--numeric-owner",
            "-xpf",
            self.copy,
            "-C",
            "/",
        )
        check(USER in samba("group", "listmembers", GROUP))
        self.start()

    def start(self):
        stage("arranque AD")
        if self.child is None:
            self.child = begin("/usr/sbin/samba", "-i", "-M", "single", "--no-process-group")
        wait(tls, self.child, 24)
        proto = prove_tls()
        stage("DNS del laboratorio")
        srv = run(
            "dig", "@" + IP, "+short", "+tries=1", "+timeout=3", "_ldap._tcp." + DOMAIN, "SRV"
        )
        check(DC in srv)
        emit(ldaps=proto, dns_srv=True, ca_ajena="denegada", nombre_ajeno="denegado")

    def stop(self):
        stop(self.child)
        self.child = None


class Form(HTMLParser):
    action = None

    def handle_starttag(self, tag, attrs):
        params = dict(attrs)
        if tag == "form" and params.get("id") == "kc-form-login":
            self.action = params["action"]


class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Ninguna respuesta puede ampliar los destinos del cliente.
        if newurl.startswith(ORIGIN + "/"):
            return super().redirect_request(req, fp, code, msg, headers, newurl)
        return None


def request(path, method="GET", data=None, auth=None, form=False, client=None):
    check(path.startswith("/") and not path.startswith("//"))
    headers = {}
    if auth:
        headers["Authorization"] = "Bearer " + auth
    if data is not None:
        data = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
        headers["Content-Type"] = (
            "application/x-www-form-urlencoded" if form else "application/json"
        )
    req = urllib.request.Request(ORIGIN + path, data=data, headers=headers, method=method)
    if not client:
        client = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            LocalOnly(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile="/srv/ca.crt")),
        )
    try:
        response = client.open(req, timeout=12)
    except urllib.error.HTTPError as e:
        response = e
    with response:
        return response.status, response.headers, response.read(1 << 20)


class Federation:
    def __init__(self, domain):
        self.ad = domain
        self.emergency = password()
        self.client = password()
        self.child = None
        self.token = None

    def start(self):
        stage("Java de la copia")
        for p in (KC / "bin").glob("*.sh"):
            p.chmod(0o755)
        for p in (KC, *KC.rglob("*")):
            os.chown(p, 65534, 65534)
        # El JRE extraído sin postinst no genera cacerts automáticamente.
        store = JDK / "lib/security/cacerts"
        if not store.exists():
            store = store.resolve()
            store.parent.mkdir(parents=True, exist_ok=True)
            Path("/root/jks").write_text(password())
            run(
                JDK / "bin/keytool",
                "-J-XX:-UsePerfData",
                "-importcert",
                "-noprompt",
                "-alias",
                "socl",
                "-keystore",
                store,
                "-storetype",
                "JKS",
                "-storepass:file",
                "/root/jks",
                "-file",
                "/srv/ca.crt",
            )
            Path("/root/jks").unlink()
            store.chmod(0o644)
        stage("Keycloak privado")
        env = {
            **os.environ,
            "HOME": str(KC),
            "JAVA_HOME": str(JDK),
            "KC_BOOTSTRAP_ADMIN_USERNAME": "rescate-local",
            "KC_BOOTSTRAP_ADMIN_PASSWORD": self.emergency,
            "JAVA_OPTS_APPEND": "-Xms64m -Xmx384m -XX:ActiveProcessorCount=2 -XX:-UsePerfData",
        }
        self.child = begin(
            str(KC / "bin/kc.sh"),
            "start-dev",
            "--http-host=127.0.0.1",
            "--http-enabled=false",
            "--https-port=18443",
            "--https-certificate-file=/srv/sso.crt",
            "--https-certificate-key-file=/srv/sso.key",
            "--hostname=" + ORIGIN,
            "--cache=local",
            "--truststore-paths=/srv/ca.crt",
            "--log-level=warn",
            user=65534,
            group=65534,
            extra_groups=[],
            cwd=KC,
            env=env,
        )
        wait(lambda: request("/realms/master")[0] == 200, self.child, 110)
        self.recover()

    def recover(self):
        stage("cuenta de rescate")
        status, _, body = request(
            "/realms/master/protocol/openid-connect/token",
            "POST",
            dict(
                client_id="admin-cli",
                grant_type="password",
                username="rescate-local",
                password=self.emergency,
            ),
            form=True,
        )
        check(status == 200)
        self.bearer = json.loads(body)["access_token"]

    def admin(self, method, path, data=None):
        route = "/admin/realms" if path is None else ADMIN + path
        status, headers, body = request(route, method, data, self.bearer)
        if status == 401:
            self.recover()
            status, headers, body = request(route, method, data, self.bearer)
        if status not in (200, 201, 204):
            emit(http=status)
            raise RuntimeError(STAGE)
        return json.loads(body) if body else headers.get("Location", "").split("/")[-1]

    def configure(self):
        stage("realm descartable")
        self.admin(
            "POST",
            None,
            dict(
                realm=REALM,
                enabled=True,
                sslRequired="all",
                registrationAllowed=False,
                eventsEnabled=True,
                adminEventsEnabled=True,
                adminEventsDetailsEnabled=False,
                accessTokenLifespan=120,
                bruteForceProtected=True,
            ),
        )
        self.admin(
            "POST",
            "/clients",
            dict(
                clientId="comprobacion",
                enabled=True,
                protocol="openid-connect",
                standardFlowEnabled=True,
                implicitFlowEnabled=False,
                directAccessGrantsEnabled=False,
                publicClient=False,
                fullScopeAllowed=False,
                serviceAccountsEnabled=False,
                secret=self.client,
                redirectUris=[CALLBACK],
                webOrigins=[],
                protocolMappers=[
                    dict(
                        name="audiencia-prueba",
                        protocol="openid-connect",
                        protocolMapper="oidc-audience-mapper",
                        config={
                            "included.client.audience": "comprobacion",
                            "access.token.claim": "true",
                            "introspection.token.claim": "true",
                            "id.token.claim": "false",
                        },
                    )
                ],
                attributes={"pkce.code.challenge.method": "S256"},
            ),
        )
        stage("federación LDAPS")
        config = {
            "enabled": "true",
            "importEnabled": "true",
            "vendor": "ad",
            "editMode": "READ_ONLY",
            "syncRegistrations": "false",
            "cachePolicy": "NO_CACHE",
            "connectionUrl": LDAP,
            "usersDn": "OU=Personas," + DN,
            "authType": "simple",
            "bindDn": "CN=" + BIND + ",OU=Servicios," + DN,
            "bindCredential": self.ad.bind,
            "searchScope": "1",
            "usernameLDAPAttribute": "sAMAccountName",
            "rdnLDAPAttribute": "cn",
            "uuidLDAPAttribute": "objectGUID",
            "userObjectClasses": "person, organizationalPerson, user",
            "trustEmail": "false",
            "startTls": "false",
            "useTruststoreSpi": "always",
            "connectionPooling": "false",
            "connectionTimeout": "2000",
            "readTimeout": "3000",
            "pagination": "true",
            "fullSyncPeriod": "-1",
            "changedSyncPeriod": "-1",
        }
        ldap_id = self.admin(
            "POST",
            "/components",
            dict(
                name="Samba-laboratorio",
                providerId="ldap",
                providerType="org.keycloak.storage.UserStorageProvider",
                parentId=self.admin("GET", "")["id"],
                config={k: [v] for k, v in config.items()},
            ),
        )
        stage("mapeo de grupos")
        mapper = {
            "groups.dn": "OU=Grupos," + DN,
            "group.name.ldap.attribute": "cn",
            "group.object.classes": "group",
            "preserve.group.inheritance": "false",
            "ignore.missing.groups": "false",
            "membership.ldap.attribute": "member",
            "membership.attribute.type": "DN",
            "membership.user.ldap.attribute": "sAMAccountName",
            "mode": "READ_ONLY",
            "user.roles.retrieve.strategy": "LOAD_GROUPS_BY_MEMBER_ATTRIBUTE",
            "memberof.ldap.attribute": "memberOf",
            "drop.non.existing.groups.during.sync": "true",
        }
        mapper_id = self.admin(
            "POST",
            "/components",
            dict(
                name="Grupos-AD",
                providerId="group-ldap-mapper",
                providerType="org.keycloak.storage.ldap.mappers.LDAPStorageMapper",
                parentId=ldap_id,
                config={k: [v] for k, v in mapper.items()},
            ),
        )
        self.admin(
            "POST", f"/user-storage/{ldap_id}/mappers/{mapper_id}/sync?direction=fedToKeycloak"
        )
        stage("identidad federada")
        users = self.admin("GET", "/users?exact=true&username=" + USER)
        check(len(users) == 1 and users[0].get("federationLink") == ldap_id)
        self.uid = users[0]["id"]
        check(not self.admin("GET", "/users?exact=true&username=" + BIND))
        check(self.member())
        mappers = self.admin("GET", "/components?parent=" + ldap_id)
        emit(
            keycloak="26.8.2",
            modo="READ_ONLY",
            grupo=True,
            lector_fuera_del_realm=True,
            control_ad=any(
                c.get("providerId") == "msad-user-account-control-mapper" for c in mappers
            ),
        )

    def member(self):
        return any(g["name"] == GROUP for g in self.admin("GET", f"/users/{self.uid}/groups"))

    def login(self):
        stage("autorización OIDC")
        state = secrets.token_urlsafe(24)
        verifier = secrets.token_urlsafe(48)
        challenge = (
            base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
            .rstrip(b"=")
            .decode()
        )
        client = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            LocalOnly(),
            urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile="/srv/ca.crt")),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        )
        args = dict(
            client_id="comprobacion",
            redirect_uri=CALLBACK,
            response_type="code",
            scope="openid",
            state=state,
            code_challenge=challenge,
            code_challenge_method="S256",
        )
        status, _, body = request(OIDC + "/auth?" + urllib.parse.urlencode(args), client=client)
        check(status == 200)
        parser = Form()
        parser.feed(body.decode())
        check(parser.action and parser.action.startswith(ORIGIN + "/realms/" + REALM + "/"))
        status, headers, body = request(
            parser.action[len(ORIGIN) :],
            "POST",
            dict(username=USER, password=self.ad.secret),
            form=True,
            client=client,
        )
        location = headers.get("Location", "")
        if status not in (302, 303) or not location.startswith(CALLBACK + "?"):
            tags = [
                s
                for s in (
                    "kc-form-login",
                    "kc-update-profile-form",
                    "kc-register-form",
                    "invalid",
                    "disabled",
                    "Invalid",
                    "required",
                    "Update Account",
                    "Cookies",
                    "cookie",
                    "unexpected",
                    "Unauthorized",
                    "Verify Email",
                )
                if s.encode() in body
            ]
            return dict(autorizado=False, http=status, marcas=tags)
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
        check(query.get("state") == [state] and len(query["code"]) == 1)
        status, _, body = request(
            OIDC + "/token",
            "POST",
            dict(
                client_id="comprobacion",
                client_secret=self.client,
                grant_type="authorization_code",
                redirect_uri=CALLBACK,
                code=query["code"][0],
                code_verifier=verifier,
            ),
            form=True,
        )
        check(status == 200)
        self.token = json.loads(body)["access_token"]
        introspection = self.active()
        if not introspection["activo"]:
            emit(introspeccion=introspection)
        check(introspection.get("activo") is True)
        return dict(autorizado=True, http=status, grupo=self.member())

    def active(self):
        if not self.token:
            return dict(activo=False)
        status, _, body = request(
            OIDC + "/token/introspect",
            "POST",
            dict(client_id="comprobacion", client_secret=self.client, token=self.token),
            form=True,
        )
        return dict(activo=json.loads(body)["active"] if status == 200 else None, http=status)

    def revoke(self):
        stage("revocación")
        self.admin("POST", f"/users/{self.uid}/logout")
        check(not self.admin("GET", f"/users/{self.uid}/sessions"))
        state = self.active()
        check(state["activo"] is False)
        return state

    def access(self):
        # Una sesión previa puede seguir activa tras deshabilitar al usuario.
        active = self.active()["activo"] is True
        online = bool(self.ad.child and self.ad.child.poll() is None)
        member = self.member() if online else None
        account = bool(self.ad.account_enabled()) if online else None
        allowed = active and member is True and account is True
        result = dict(
            token_activo=active, pertenece_al_grupo=member, habilitado=account, lectura=allowed
        )
        if allowed:
            result["parte"] = "Práctica de directorio · Consulta autorizada"
        return result


def audit(kc):
    stage("auditoría")
    events = kc.admin("GET", "/events?max=200")
    actions = kc.admin("GET", "/admin-events?max=200")
    # Sólo agregados de la práctica. El registro de Samba puede rotar en sesiones largas.
    data = LOG.read_text(errors="replace")
    return dict(
        inicios=sum(e["type"] == "LOGIN" for e in events),
        fallidos=sum(e["type"] == "LOGIN_ERROR" for e in events),
        cambios=len(actions),
        autenticaciones_samba=data.count("Auth:"),
        registros_dsdb=data.count("DSDB Change:"),
        operaciones_locales=ADMIN_CHANGES,
    )


def enabled():
    text = samba("user", "show", USER, "--attributes=userAccountControl")
    flags = int(re.search(r"userAccountControl: (\d+)", text)[1])
    return not flags & 2


def accounts(on):
    stage("estado de cuenta")
    samba("user", "enable" if on else "disable", USER)
    check(enabled() is on)
    return dict(habilitado=on)


def group(kc, on):
    stage("cambio de grupo")
    exists = USER in samba("group", "listmembers", GROUP).splitlines()
    if exists != on:
        samba("group", "addmembers" if on else "removemembers", GROUP, USER)
    check((USER in samba("group", "listmembers", GROUP).splitlines()) == on)
    current = kc.member()
    return dict(grupo_samba=on, grupo_keycloak=current)


def acceptance(kc):
    ad = kc.ad
    first = kc.login()
    emit(inicio=first)
    if not first["autorizado"]:
        events = kc.admin("GET", "/events?max=5")
        errors = [
            s
            for s in (
                "invalid_user_credentials",
                "user_not_found",
                "user_disabled",
                "cookie_not_found",
                "invalid_code",
                "expired_code",
                "invalid_redirect_uri",
                "user_temporarily_disabled",
                "invalid_request",
            )
            if any(e.get("error") == s for e in events)
        ]
        emit(eventos=len(events), errores=errors)
    check(first["autorizado"] and first["grupo"])
    check(kc.access()["lectura"])
    lower = group(kc, False)
    emit(retiro=lower, sesion=kc.active())
    check(not lower["grupo_keycloak"])
    check(not kc.access()["lectura"])
    back = group(kc, True)
    check(back["grupo_keycloak"])
    emit(reincorporacion=back)
    accounts(False)
    denied = kc.login()
    emit(baja=denied, previa=kc.active())
    check(not denied["autorizado"])
    emit(revocacion=kc.revoke())
    accounts(True)
    check(kc.login()["autorizado"])
    stage("indisponibilidad")
    ad.stop()
    try:
        tls()
    except ConnectionRefusedError:
        pass
    else:
        raise RuntimeError(STAGE)
    previous = kc.active()
    failed = kc.login()
    check(not failed["autorizado"])
    kc.recover()
    emit(sin_directorio=failed, previa=previous, rescate_local=True)
    ad.start()
    check(kc.login()["autorizado"])
    emit(recuperado=True)
    accounts(False)
    ad.restore()
    check(enabled() and kc.login()["autorizado"])
    emit(restaurado=True, sesion=kc.revoke())
    totals = audit(kc)
    check(totals["inicios"] and totals["fallidos"] and totals["cambios"])
    emit(auditoria=totals)


def command(kc, action):
    ad = kc.ad
    stage("consola")
    if action == "estado":
        return dict(
            dominio=DOMAIN,
            activo=bool(ad.child and ad.child.poll() is None),
            habilitado=enabled(),
            miembro=USER in samba("group", "listmembers", GROUP).splitlines(),
        )
    if action == "usuarios":
        names = samba("user", "list").splitlines()
        return {"samba-tool user list": [n for n in names if n in (USER, BIND)]}
    if action == "grupos":
        members = samba("group", "listmembers", GROUP).splitlines()
        return {"samba-tool group listmembers " + GROUP: [n for n in members if n == USER]}
    if action == "politica":
        lines = samba("domain", "passwordsettings", "show").splitlines()
        return {
            "samba-tool domain passwordsettings show": [
                s for s in lines if ": " in s and "domain" not in s
            ]
        }
    if action == "auditoria":
        return audit(kc)
    if action == "medir":
        # Sonda de TLS con validación del certificado. No exportar DN ni registros crudos.
        try:
            ok = tls() in ("TLSv1.2", "TLSv1.3")
        except OSError:
            ok = False
        totals = audit(kc)
        return dict(
            ldaps=ok,
            lectura=ok and kc.access()["lectura"],
            autenticaciones=totals["inicios"],
            fallidos=totals["fallidos"],
            cambios=len(ADMIN_CHANGES),
        )
    if action == "sesion":
        return kc.active()
    if action == "acceso":
        return kc.access()
    if action == "rescate":
        kc.recover()
        return dict(rescate_local=True)
    if action == "ingresar":
        return kc.login()
    if action in ("deshabilitar", "habilitar"):
        return accounts(action == "habilitar")
    if action in ("retirar", "asignar"):
        return group(kc, action == "asignar")
    if action == "revocar":
        return kc.revoke()
    if action == "interrumpir":
        ad.stop()
    elif action == "recuperar":
        ad.start()
    elif action == "restaurar":
        ad.restore()
    else:
        raise ValueError(STAGE)
    return dict(servicio=bool(ad.child and ad.child.poll() is None))


def main():
    check(os.getpid() == 1 and os.geteuid() == 0 and socket.gethostname() == "dc1")
    check(socket.if_nameindex() == [(1, "lo")] and socket.gethostbyname(DC) == IP)
    check(
        not any(Path("/mnt").glob("[a-z]/Repositorios"))
        and not Path("/run/systemd/private").exists()
    )
    check(
        not any(
            r.split()[1] == "00000000" for r in Path("/proc/net/route").read_text().splitlines()[1:]
        )
    )
    os.umask(0o077)
    emit(interfaces=["lo"], ruta_por_defecto=False, raiz_privada=True)
    ad = Domain()
    kc = Federation(ad)
    try:
        ad.provision()
        ad.start()
        kc.start()
        kc.configure()
        while True:
            emit(menu=True)
            action = sys.stdin.readline(60).strip()
            if action in ("", "salir"):
                break
            if action == "ensayar":
                acceptance(kc)
                break
            try:
                emit(operacion=action, resultado=command(kc, action))
            except (OSError, ValueError, RuntimeError):
                emit(operacion=action, indisponible=STAGE)
    finally:
        stop(kc.child)
        ad.stop()
    emit(cierre=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        lines = [f.lineno for f in traceback.extract_tb(e.__traceback__) if f.filename == __file__]
        log = LOG.read_text(errors="replace") if LOG.exists() else ""
        # Lista cerrada. Jamás se imprimen las líneas originales.
        tags = [
            s
            for s in (
                "No such file",
                "Permission denied",
                "Cannot open",
                "not found",
                "invalid",
                "already exists",
                "Operation not permitted",
                "Unknown option",
                "ModuleNotFoundError",
                "Unable to load",
                "Failed to start",
                "Access denied",
                "SSLHandshakeException",
                "Failed to bind",
                "ClassNotFound",
                "Error occurred during initialization",
                "No such process",
                "uncaught exception",
                "Bind failed",
                "Failed to load",
                "No IPv4 address",
                "No IPv4 interfaces",
                "Failed to initialize",
                "no network interfaces",
                "failed to bind",
                "LDAPException",
                "invalidCredentials",
                "SSLException",
                "PKIX",
                "No subject alternative",
                "AuthenticationException",
                "CommunicationException",
                "NoClassDefFoundError",
                "IllegalArgumentException",
                "Unable to connect",
                "ValueException",
                "trustAnchors",
                "OutOfMemoryError",
                "FATAL",
            )
            if s in log
        ]
        emit(error=STAGE, kind=type(e).__name__, lineas=lines, diagnostico=tags)
        sys.exit(1)
