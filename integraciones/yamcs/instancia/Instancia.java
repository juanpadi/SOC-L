import static org.yamcs.StandardTupleDefinitions.*;

import java.io.File;
import java.io.FilePermission;
import java.net.SocketPermission;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.Permission;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;

import org.yamcs.InstanceMetadata;
import org.yamcs.TmPacket;
import org.yamcs.YConfiguration;
import org.yamcs.YamcsServer;
import org.yamcs.YamcsServerInstance;
import org.yamcs.YamcsService;
import org.yamcs.mdb.MdbFactory;
import org.yamcs.mdb.XtceTmExtractor;
import org.yamcs.tctm.CcsdsPacketInputStream;
import org.yamcs.tctm.GenericPacketPreprocessor;
import org.yamcs.utils.TimeEncoding;
import org.yamcs.utils.ValueUtility;
import org.yamcs.yarch.Stream;
import org.yamcs.yarch.StreamSubscriber;
import org.yamcs.yarch.Tuple;
import org.yamcs.yarch.YarchDatabase;

import com.google.gson.Gson;
import com.google.gson.JsonObject;

/** Ensayo acotado de inicialización y paso de tuplas por un stream de Yarch. */
public final class Instancia implements StreamSubscriber {
    private static final String NAME = "socl";
    private final XtceTmExtractor extractor;
    private final MessageDigest digest;
    private final List<Integer> repeatedAt = new ArrayList<>();
    private int count;
    private long first, last;

    private static void check(boolean ok, String message) {
        if (!ok) throw new IllegalStateException(message);
    }

    @SuppressWarnings("removal")
    private static void requireDenied(Permission permission) {
        var manager = System.getSecurityManager();
        check(manager != null, "Falta la política local de Java 17.");
        try {
            manager.checkPermission(permission);
        } catch (SecurityException denied) {
            return;
        }
        throw new IllegalStateException("Permiso inesperado: " + permission);
    }

    private Instancia(YamcsServerInstance instance) throws Exception {
        var mdb = instance.getMdb();
        check("/SOCL/TM".equals(mdb.getRootSequenceContainer().getQualifiedName()), "Raíz XTCE");
        check(mdb.getMetaCommands().isEmpty(), "La base contiene definiciones de mando");
        extractor = new XtceTmExtractor(mdb);
        extractor.provideAll();
        digest = MessageDigest.getInstance("SHA-256");
    }

    @Override public void onTuple(Stream stream, Tuple tuple) {
        long generation = tuple.getColumn(GENTIME_COLUMN);
        int seq = tuple.getColumn(SEQNUM_COLUMN);
        byte[] packet = tuple.getColumn(TM_PACKET_COLUMN);
        var result = extractor.processPacket(packet, generation, generation, seq);
        var values = new JsonObject();
        for (var pv : result.getParameterResult()) {
            String name = pv.getParameter().getName();
            Object value = ValueUtility.getYarchValue(pv.getEngValue());
            check(!values.has(name) && value != null, "Parámetro ausente o repetido");
            if (value instanceof String s) values.addProperty(name, s);
            else if (value instanceof Boolean b) values.addProperty(name, b);
            else if (value instanceof Number n) values.addProperty(name, n);
            else throw new IllegalStateException("Tipo inesperado en " + name);
        }
        long utc = TimeEncoding.toUnixMillisec(generation);
        check(values.size() == 29 && values.get("apid").getAsInt() == 42, "Cantidad o APID");
        check(seq == count + 1 && values.get("seq").getAsInt() == seq, "Secuencia");
        check(values.get("count").getAsInt() == seq % 16384, "Contador SPP");
        check(values.get("utc").getAsLong() == utc && utc >= last, "UTC");
        if (seq == 93) check("SAFE".equals(values.get("mode").getAsString()), "TM 93");
        if (seq == 94) check("NOMINAL".equals(values.get("mode").getAsString()), "TM 94");
        if (seq == 180) check("USH".equals(values.get("station").getAsString()), "Readquisición");
        if (count == 0) first = utc;
        if (utc == last) repeatedAt.add(seq);
        last = utc;
        count++;
        digest.update(packet);
    }

    private JsonObject read(YamcsServerInstance instance) throws Exception {
        var stream = YarchDatabase.getInstance(NAME).getStream("tm_lote");
        check(stream != null, "No se creó el stream de telemetría.");
        var config = YConfiguration.getConfiguration("preprocesador");
        var preprocessor = new GenericPacketPreprocessor(NAME, config);
        stream.addSubscriber(this);
        try (var input = Files.newInputStream(Path.of("telemetria.bin"));
                var packets = new CcsdsPacketInputStream()) {
            packets.init(input, YConfiguration.wrap(Map.of("maxPacketLength", 76)));
            for (int i = 1; i <= 180; i++) {
                byte[] raw = packets.readPacket();
                check(raw.length == 76, "Longitud incorrecta");
                var tm = preprocessor.process(new TmPacket(0L, raw));
                check(!tm.isInvalid(), "CRC incorrecto");
                stream.emitTuple(new Tuple(TM, new Object[] {
                    tm.getGenerationTime(), tm.getSeqCount(), tm.getGenerationTime(),
                    tm.getStatus(), raw, null, null, null, "/SOCL/TM"
                }));
                check(count == i, "No se recibió la tupla");
            }
            check(input.read() == -1 && repeatedAt.equals(List.of(32, 63, 94)), "Lote inesperado");
        } finally {
            stream.removeSubscriber(this);
        }
        JsonObject out = new JsonObject();
        out.addProperty("java_version", Runtime.version().toString());
        out.addProperty("state", instance.state().name());
        out.addProperty("stream", stream.getName());
        out.addProperty("rows", count);
        out.addProperty("parameters_per_packet", 29);
        out.addProperty("first_utc_ms", first);
        out.addProperty("last_utc_ms", last);
        out.add("same_utc_as_previous", new Gson().toJsonTree(repeatedAt));
        out.addProperty("sha256_at_subscriber", HexFormat.of().formatHex(digest.digest()));
        out.addProperty("data_links", instance.getLinkManager().getLinks().size());
        out.addProperty("command_definitions", instance.getMdb().getMetaCommands().size());
        out.addProperty("global_services", YamcsServer.getServer().getGlobalServices(YamcsService.class).size());
        out.addProperty("command_streams", instance.getLinkManager().getCommandStreams().size());
        out.addProperty("processors", instance.getProcessors().size());
        out.addProperty("started_services", instance.getServices().stream()
                .filter(s -> !"NEW".equals(s.getService().state().name())).count());
        return out;
    }

    private static JsonObject run() throws Exception {
        Path cwd = Path.of("").toAbsolutePath().normalize();
        check(Runtime.version().feature() == 17 && cwd.getRoot().equals(Path.of(System.getProperty("java.home")).getRoot())
              && cwd.getFileName().toString().startsWith("instancia-")
              && cwd.getParent().endsWith(Path.of(".local", "tmp"))
              && cwd.resolve("tmp").equals(Path.of(System.getProperty("java.io.tmpdir")))
              && cwd.resolve("home").equals(Path.of(System.getProperty("user.home"))), "Entorno de ensayo");
        // Consultar permisos no crea sockets ni abre ficheros ajenos al ensayo.
        requireDenied(new SocketPermission("127.0.0.1:8765", "connect"));
        requireDenied(new SocketPermission("127.0.0.1:8090", "listen"));
        requireDenied(new FilePermission(Path.of("../fuera").toAbsolutePath().normalize().toString(), "read"));
        YConfiguration.setupTool(new File("etc"));
        MdbFactory.setupTool(Path.of("cache"));
        var server = YamcsServer.getServer();
        server.validateMainConfiguration();
        var local = YConfiguration.getConfiguration("yamcs." + NAME);
        check(local.getList("services").isEmpty() && !local.containsKey("dataLinks"), "Configuración");
        // false exige init() y no start(). El estado esperado es INITIALIZED.
        var instance = server.addInstance(NAME, new InstanceMetadata(), false, local);
        JsonObject result;
        try {
            check("INITIALIZED".equals(instance.state().name()), "Estado inesperado");
            check(server.getGlobalServices(YamcsService.class).isEmpty(), "Servicios globales");
            check(instance.getLinkManager().getLinks().isEmpty(), "Hay enlaces");
            check(instance.getLinkManager().getCommandStreams().isEmpty(), "Hay mandos");
            check(instance.getProcessors().isEmpty(), "Hay procesadores");
            check(instance.getServices().stream().allMatch(s -> "NEW".equals(s.getService().state().name())),
                    "Se inició un servicio");
            result = new Instancia(instance).read(instance);
        } finally {
            instance.stop();
            YarchDatabase.removeInstance(NAME);
            YarchDatabase.shutdownStorageEngines();
        }
        check("OFFLINE".equals(instance.state().name()), "No cerró la instancia");
        result.addProperty("final_state", instance.state().name());
        return result;
    }

    public static void main(String[] args) {
        try {
            Files.writeString(Path.of("resultado.json"), run().toString());
            System.exit(0);
        } catch (Throwable error) {
            error.printStackTrace();
            System.exit(1);
        }
    }
}
