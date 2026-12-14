import java.io.FilePermission;
import java.net.SocketPermission;
import java.nio.channels.FileChannel;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.StandardCopyOption;
import java.security.Permission;

import org.yamcs.YamcsServer;

/** Ejecuta el servidor oficial. Una señal en disco solicita el cierre normal de la JVM. */
public final class ServidorLocal {
    // Probar permisos abstractos. No se abre ningún archivo ni conexión.
    @SuppressWarnings("removal")
    private static void exigirDenegado(Permission permiso) {
        var control = System.getSecurityManager();
        if (control == null) throw new IllegalStateException("Falta la política exclusiva.");
        try {
            control.checkPermission(permiso);
        } catch (SecurityException esperado) {
            return;
        }
        throw new IllegalStateException("Permiso excesivo: " + permiso);
    }

    public static void main(String[] args) throws Exception {
        Path home = Path.of("").toRealPath();
        if (!home.getRoot().equals(Path.of(System.getProperty("java.home")).getRoot()) || Runtime.version().feature() != 17
                || !home.resolve("tmp").equals(Path.of(System.getProperty("java.io.tmpdir")))
                || !home.resolve("home").equals(Path.of(System.getProperty("user.home")))) {
            throw new IllegalStateException("Entorno fuera del laboratorio.");
        }
        exigirDenegado(new FilePermission(home.resolveSibling("fuera-del-servidor").toString(), "read"));
        exigirDenegado(new FilePermission(home.resolve("acceso.json").toString(), "read"));
        exigirDenegado(new FilePermission(home.resolve("etc/yamcs.yaml").toString(), "write"));
        exigirDenegado(new SocketPermission("127.0.0.1:8090", "connect"));
        try (var channel = FileChannel.open(Path.of("proceso.lock"), StandardOpenOption.CREATE,
                StandardOpenOption.WRITE); var lock = channel.tryLock()) {
            if (lock == null) throw new IllegalStateException("Instancia activa.");
            Files.deleteIfExists(Path.of("detener"));
            Files.deleteIfExists(Path.of("listo"));
            String pid = Long.toString(ProcessHandle.current().pid());
            System.out.println("SOCL Java 17: política activa, 4 permisos denegados según lo previsto.");
            YamcsServer.main(new String[]{"--no-stream-redirect", "--no-color"});
            var instance = YamcsServer.getServer().getInstance("socl");
            if (!instance.getMdb().getMetaCommands().isEmpty()
                    || !instance.getLinkManager().getCommandStreams().isEmpty()
                    || instance.getLinkManager().getLinks().size() != 1) {
                System.exit(2);
            }
            Files.writeString(Path.of("listo.tmp"), pid);
            Files.move(Path.of("listo.tmp"), Path.of("listo"), StandardCopyOption.ATOMIC_MOVE);
            while (true) {
                Thread.sleep(350);
                if (Files.isRegularFile(Path.of("detener")) && pid.equals(Files.readString(Path.of("detener")))) {
                    Files.deleteIfExists(Path.of("listo"));
                    System.exit(0);
                }
            }
        } catch (Exception error) {
            error.printStackTrace();
            System.exit(1);
        }
    }
}
