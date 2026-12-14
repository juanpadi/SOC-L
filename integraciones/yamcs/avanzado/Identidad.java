import java.util.Collections;
import java.util.Map;
import java.util.WeakHashMap;
import org.yamcs.YamcsServer;
import org.yamcs.http.auth.JwtHelper;
import org.yamcs.security.AuthenticationException;
import org.yamcs.security.AuthenticationInfo;
import org.yamcs.security.AuthenticationToken;
import org.yamcs.security.AuthorizationException;
import org.yamcs.security.AuthorizationInfo;
import org.yamcs.security.OpenIDAuthModule;
import org.yamcs.security.OpenIDAuthenticationInfo;
import org.yamcs.security.YamlAuthModule;

/** El módulo de Yamcs valida la firma OIDC antes de evaluar autorización. */
public final class Identidad extends OpenIDAuthModule {
    private static final Map<OpenIDAuthenticationInfo,String> permits =
            Collections.synchronizedMap(new WeakHashMap<>());

    private String role(OpenIDAuthenticationInfo info) {
        if (info.getAuthenticator()!=this || info.expiresAt<=System.currentTimeMillis()) return null;
        try {
            var claims=JwtHelper.decodeUnverified(info.idToken);
            var uid=claims.get("sub").getAsString();
            if (!uid.equals(info.getUsername()) || !uid.matches("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}"))
                return null;
            String name=claims.get("preferred_username").getAsString();
            if (name.startsWith("ensayo-")!=Canal.config.get("validation").getAsBoolean()
                    || name.startsWith("service-account-")) return null;
            var groups=claims.getAsJsonArray("socl_groups");
            boolean view=false,op=false;
            for (var item:groups) {
                String group=item.getAsString();
                if (group.equals("/socl-turno") && groups.size()!=1) return null;
                if (group.equals("/socl-operador") || group.equals("/socl-turno")) op=true;
                if (group.equals("/socl-observador")) view=true;
            }
            if (view==op) return null;
            String permit=Canal.grant(uid);
            if (permit==null || (permit.startsWith("C") && (!op || !Canal.controller(uid)))) return null;
            return permit;
        } catch (JwtHelper.JwtDecodeException | RuntimeException e) { return null; }
    }
    @Override public AuthenticationInfo getAuthenticationInfo(AuthenticationToken token) throws AuthenticationException {
        var auth=super.getAuthenticationInfo(token);
        if (auth==null) return null;
        if (auth instanceof OpenIDAuthenticationInfo oidc && role(oidc)!=null) return auth;
        throw new AuthenticationException("Se requiere una identidad de turno.");
    }
    @Override public AuthorizationInfo getAuthorizationInfo(AuthenticationInfo auth) throws AuthorizationException {
        var permissions=new AuthorizationInfo();
        if (auth instanceof OpenIDAuthenticationInfo oidc) {
            String permit=role(oidc);
            if (permit==null) throw new AuthorizationException("Sin acceso al turno.");
            permits.put(oidc,permit);
            permissions.addRole("Lector");
            if (permit.startsWith("C")) permissions.addRole("Emisor");
        } else if (!(auth.getAuthenticator() instanceof YamlAuthModule && "monitor_socl".equals(auth.getUsername()))) {
            throw new AuthorizationException("Identidad fuera de alcance.");
        }
        return permissions;
    }
    @Override public boolean verifyValidity(AuthenticationInfo auth) {
        if (!(auth instanceof OpenIDAuthenticationInfo oidc) || !super.verifyValidity(oidc)) return false;
        var current=role(oidc);
        return current!=null && current.equals(permits.get(oidc));
    }

    // Las suscripciones de navegador también reciben el evento nativo de fin de sesión.
    static void expireWithdrawn() {
        var manager=YamcsServer.getServer().getSecurityStore().getSessionManager();
        for (var session:manager.getSessions()) {
            if (session.getAuthenticationInfo() instanceof OpenIDAuthenticationInfo info) {
                String permit=permits.get(info);
                if (permit==null || !permit.equals(Canal.grant(info.getUsername()))) {
                    permits.remove(info);
                    manager.invalidateSession(session.getId());
                }
            }
        }
    }
}
