import java.io.FilePermission;
import java.net.SocketPermission;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.StandardCopyOption;
import java.security.Permission;
import java.util.ArrayList;
import java.util.UUID;
import org.yamcs.YamcsServer;
import org.yamcs.plists.ParameterList;
import org.yamcs.plists.ParameterListService;

public final class Centro {
    @SuppressWarnings("removal")
    private static void denied(Permission permission) {
        var manager=System.getSecurityManager();
        Canal.check(manager!=null);
        try { manager.checkPermission(permission); }
        catch (SecurityException expected) { return; }
        throw new IllegalStateException("Permiso excesivo");
    }
    private static void start() throws Exception {
        Path home=Path.of("").toRealPath();
        Canal.check(home.getRoot().equals(Path.of(System.getProperty("java.home")).getRoot()) && Runtime.version().feature()==17
            && home.resolve("tmp").equals(Path.of(System.getProperty("java.io.tmpdir")))
            && home.resolve("home").equals(Path.of(System.getProperty("user.home"))));
        denied(new FilePermission(home.resolveSibling("fuera").toString(),"read"));
        denied(new FilePermission(home.resolve("etc/yamcs.yaml").toString(),"write"));
        denied(new SocketPermission("127.0.0.2:18090","connect"));
        denied(new SocketPermission("127.0.0.7:8766","connect"));
        try (var file=FileChannel.open(Path.of("proceso.lock"), StandardOpenOption.CREATE,
                StandardOpenOption.WRITE); var lock=file.tryLock()) {
            Canal.check(lock!=null);
            Files.deleteIfExists(Path.of("detener"));
            Files.deleteIfExists(Path.of("listo"));
            String pid=Long.toString(ProcessHandle.current().pid());
            YamcsServer.main(new String[]{"--no-stream-redirect", "--no-color"});
            Canal.check(YamcsServer.getServer().getGlobalService(Servidor.class).checked);
            System.clearProperty("socl.server");
            System.clearProperty("socl.client");
            java.util.logging.Logger.getLogger("org.yamcs.security.SessionManager").setFilter(record -> {
                String msg=record.getMessage();
                if (msg!=null && (msg.startsWith("Session invalidated:") || msg.startsWith("Session expired:"))) {
                    record.setMessage(msg.substring(0,msg.indexOf(':')));
                    record.setParameters(null);
                }
                return true;
            });
            var instance=YamcsServer.getServer().getInstance("austral");
            Canal.check(instance.getMdb().getMetaCommands().size()==16);
            var links=instance.getLinkManager().getLinks();
            Canal.check(links.size()==2 && instance.getLinkManager().getCommandStreams().size()==1);
            var db=instance.getServices(ParameterListService.class).get(0).getParameterListDb();
            for (var entry:Canal.config.getAsJsonObject("lists").entrySet()) {
                String name=entry.getKey();
                var id=UUID.nameUUIDFromBytes(("austral/"+name).getBytes(StandardCharsets.UTF_8));
                var list=new ParameterList(id,name);
                var params=new ArrayList<String>();
                for (var parameter:entry.getValue().getAsJsonArray()) {
                    Canal.check(instance.getMdb().getParameter(parameter.getAsString())!=null);
                    params.add(parameter.getAsString());
                }
                list.setPatterns(params);
                list.setDescription("ÑANDÚ-1 · Simulación · "+Canal.run);
                if (db.getById(id)==null) db.insert(list); else db.update(list);
            }
            Files.writeString(Path.of("listo.tmp"), pid);
            Files.move(Path.of("listo.tmp"), Path.of("listo"), StandardCopyOption.ATOMIC_MOVE);
            int ticks=0;
            while (true) {
                Thread.sleep(200);
                if (++ticks % 5 == 0) Identidad.expireWithdrawn();
                if (Files.isRegularFile(Path.of("detener")) && pid.equals(Files.readString(Path.of("detener")))) {
                    Files.deleteIfExists(Path.of("listo"));
                    System.exit(0);
                }
            }
        }
    }
    public static void main(String[] args) {
        try { start(); }
        catch (Throwable e) { e.printStackTrace(); System.exit(1); }
    }
}
