import org.yamcs.http.auth.JwtHelper;
import org.yamcs.security.AuthenticationException;
import org.yamcs.security.AuthenticationInfo;
import org.yamcs.security.AuthenticationToken;
import org.yamcs.security.AuthorizationException;
import org.yamcs.security.AuthorizationInfo;
import org.yamcs.security.OpenIDAuthModule;
import org.yamcs.security.OpenIDAuthenticationInfo;
import org.yamcs.security.YamlAuthModule;

/** El módulo oficial verifica firma, emisor, audiencia y tiempos antes de evaluar el grupo. */
public final class ConsultaOIDC extends OpenIDAuthModule {
    private boolean permitido(OpenIDAuthenticationInfo info) {
        if (info.getAuthenticator() != this || info.expiresAt <= System.currentTimeMillis()) {
            return false;
        }
        try {
            // Este ID token ya fue verificado por super.getAuthenticationInfo o super.verifyValidity.
            var claims = JwtHelper.decodeUnverified(info.idToken);
            String sub = claims.get("sub").getAsString();
            if (!sub.matches("[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}") || !sub.equals(info.getUsername())) {
                return false;
            }
            var groups = claims.get("socl_groups");
            if (groups == null || !groups.isJsonArray()) return false;
            for (var group : groups.getAsJsonArray()) {
                if (group.isJsonPrimitive() && group.getAsJsonPrimitive().isString()
                        && "/yamcs-lectura".equals(group.getAsString())) return true;
            }
        } catch (JwtHelper.JwtDecodeException | RuntimeException e) {
            return false;
        }
        return false;
    }

    @Override
    public AuthenticationInfo getAuthenticationInfo(AuthenticationToken token) throws AuthenticationException {
        var info = super.getAuthenticationInfo(token);
        if (info == null) return null;
        if (info instanceof OpenIDAuthenticationInfo oidc && permitido(oidc)) return oidc;
        // Rechazar antes de que SecurityStore dé de alta un usuario en el directorio.
        throw new AuthenticationException("Identidad sin acceso a Yamcs.");
    }

    @Override
    public AuthorizationInfo getAuthorizationInfo(AuthenticationInfo info) throws AuthorizationException {
        var permissions = new AuthorizationInfo();
        if (info instanceof OpenIDAuthenticationInfo oidc && permitido(oidc)) {
            permissions.addRole("Consulta");
        } else if (!(info.getAuthenticator() instanceof YamlAuthModule)
                || !("consulta".equals(info.getUsername()) || "estado_socl".equals(info.getUsername()))) {
            throw new AuthorizationException("Identidad sin acceso a Yamcs.");
        }
        // Para las dos cuentas locales, los roles los proporciona el módulo YAML.
        return permissions;
    }

    @Override
    public boolean verifyValidity(AuthenticationInfo info) {
        return info instanceof OpenIDAuthenticationInfo oidc && super.verifyValidity(oidc) && permitido(oidc);
    }
}
