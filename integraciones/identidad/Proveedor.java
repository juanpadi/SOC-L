import java.nio.file.Files;
import java.nio.file.Path;

/** El cierre normal ejecuta los hooks de Quarkus y de la base embebida. */
public final class Proveedor {
    public static void main(String[] args) throws Throwable {
        var stop = Path.of("detener");
        var guard = new Thread(() -> {
            try {
                while (!Files.isRegularFile(stop)) Thread.sleep(300);
                System.exit(0);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }, "cierre-keycloak");
        guard.setDaemon(true);
        guard.start();
        io.quarkus.bootstrap.runner.QuarkusEntryPoint.main(args);
    }
}
