import org.yamcs.api.Api;
import org.yamcs.http.Context;
import org.yamcs.http.HttpServer;
import org.yamcs.http.api.CommandsApi;

/** Mantiene el registro y las rutas oficiales con un control previo de argumentos. */
public final class Servidor extends HttpServer {
    boolean checked;

    @Override
    public void addApi(Api<Context> api) {
        if (api instanceof CommandsApi) {
            Canal.check(!checked);
            super.addApi(new Mandos());
            checked = true;
        } else {
            super.addApi(api);
        }
    }
}
