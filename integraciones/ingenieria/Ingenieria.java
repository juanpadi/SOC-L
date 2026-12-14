import java.io.File;
import java.io.FilePermission;
import java.net.SocketPermission;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.Permission;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonObject;
import org.yamcs.InstanceMetadata;
import org.yamcs.ProcessorConfig;
import org.yamcs.ProcessorFactory;
import org.yamcs.TmPacket;
import org.yamcs.YConfiguration;
import org.yamcs.YamcsServer;
import org.yamcs.YamcsService;
import org.yamcs.mdb.MdbFactory;
import org.yamcs.mdb.XtceTmExtractor;
import org.yamcs.tctm.CcsdsPacketInputStream;
import org.yamcs.tctm.GenericPacketPreprocessor;
import org.yamcs.utils.TimeEncoding;
import org.yamcs.utils.ValueUtility;
import org.yamcs.xtce.BaseDataType;
import org.yamcs.yarch.YarchDatabase;

/** Procesa una copia acotada. El lector recibe sólo XTCE y octetos, sin la referencia de SOCL. */
public final class Ingenieria {
    private static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("Condición de lectura Yamcs incumplida.");
    }

    @SuppressWarnings("removal")
    private static void denied(Permission permission) {
        var manager = System.getSecurityManager();
        check(manager != null);
        try {
            manager.checkPermission(permission);
        } catch (SecurityException expected) {
            return;
        }
        throw new SecurityException("Permiso inesperado");
    }

    private static void read(int count, int size) throws Exception {
        var cwd = Path.of("").toAbsolutePath().normalize();
        check(Runtime.version().feature() == 17 && cwd.getRoot().equals(Path.of(System.getProperty("java.home")).getRoot())
                && cwd.getFileName().toString().startsWith("ingenieria-")
                && cwd.getParent().endsWith(Path.of(".local", "tmp"))
                && cwd.resolve("tmp").equals(Path.of(System.getProperty("java.io.tmpdir")))
                && cwd.resolve("home").equals(Path.of(System.getProperty("user.home"))));
        check(count > 0 && count <= 2048 && size >= 42 && size <= 8192);
        denied(new SocketPermission("127.0.0.1:18090", "connect"));
        denied(new SocketPermission("127.0.0.1:8090", "listen"));
        denied(new FilePermission(cwd.getParent().resolve("fuera").toString(), "read"));
        YConfiguration.setupTool(new File("etc"));
        MdbFactory.setupTool(Path.of("cache"));
        var server = YamcsServer.getServer();
        server.validateMainConfiguration();
        var config = YConfiguration.getConfiguration("yamcs.socl");
        check(config.getList("services").isEmpty() && !config.containsKey("dataLinks"));
        var instance = server.addInstance("socl", new InstanceMetadata(), false, config);
        try {
            var mdb = instance.getMdb();
            check(instance.state().name().equals("INITIALIZED") && mdb.getMetaCommands().isEmpty());
            check(instance.getLinkManager().getLinks().isEmpty());
            check(instance.getLinkManager().getCommandStreams().isEmpty());
            check(server.getGlobalServices(YamcsService.class).isEmpty());
            check(instance.getServices().stream().allMatch(s -> "NEW".equals(s.getService().state().name())));
            check("/Austral6/TM".equals(mdb.getRootSequenceContainer().getQualifiedName()));
            var processor = ProcessorFactory.create("socl", "lote6", "TM", List.of(), "SOCL",
                    new ProcessorConfig(), null);
            check(processor.getCommandingManager() == null && processor.getCommandReleaser() == null);
            var checker = processor.getParameterProcessorManager().getAlarmChecker();
            check(checker != null);
            var extractor = new XtceTmExtractor(mdb, processor.getProcessorData());
            extractor.provideAll();
            var args = YConfiguration.getConfiguration("preprocesador");
            var pre = new GenericPacketPreprocessor("socl", args);
            try (var input = Files.newInputStream(Path.of("telemetria.bin"));
                    var packets = new CcsdsPacketInputStream();
                    var output = Files.newBufferedWriter(Path.of("resultado.jsonl"))) {
                packets.init(input, YConfiguration.wrap(Map.of("maxPacketLength", size)));
                for (int n = 0; n < count; n++) {
                    byte[] bytes = packets.readPacket();
                    check(bytes.length == size);
                    long reception = TimeEncoding.fromUnixMillisec(ByteBuffer.wrap(bytes).getLong(18));
                    var tm = pre.process(new TmPacket(reception, bytes));
                    check(!tm.isInvalid());
                    var result = extractor.processPacket(bytes, tm.getGenerationTime(), reception, tm.getSeqCount());
                    checker.performAlarmChecking(result, result.getParameterResult().iterator());
                    var row = new JsonObject();
                    var data = new JsonObject();
                    var units = new JsonObject();
                    var levels = new JsonObject();
                    for (var pv : result.getParameterResult()) {
                        var p = pv.getParameter();
                        var key = p.getName();
                        check(!data.has(key));
                        Object eng = ValueUtility.getYarchValue(pv.getEngValue());
                        if (pv.getEngValue().getType().name().equals("UINT32"))
                            data.addProperty(key, Integer.toUnsignedLong(pv.getEngValue().getUint32Value()));
                        else if (eng instanceof Number v) data.addProperty(key, v);
                        else if (eng instanceof String v) data.addProperty(key, v);
                        else if (eng instanceof Boolean v) data.addProperty(key, v);
                        else throw new IllegalStateException("Tipo de dato inesperado");
                        if (pv.getMonitoringResult() != null)
                            levels.addProperty(key, pv.getMonitoringResult().name());
                        if (n == 0) {
                            var list = ((BaseDataType) p.getParameterType()).getUnitSet();
                            if (list != null && !list.isEmpty()) {
                                check(list.size() == 1);
                                units.addProperty(key, list.get(0).getUnit());
                            }
                        }
                    }
                    check(data.get("utc").getAsLong() == TimeEncoding.toUnixMillisec(tm.getGenerationTime()));
                    check(data.get("seq").getAsInt() == tm.getSeqCount());
                    check(data.get("received").getAsLong() == TimeEncoding.toUnixMillisec(reception));
                    row.add("values", data);
                    row.add("limits", levels);
                    if (n == 0) {
                        row.add("units", units);
                        row.addProperty("java", Runtime.version().toString());
                        row.addProperty("commands", mdb.getMetaCommands().size());
                        row.addProperty("links", instance.getLinkManager().getLinks().size());
                    }
                    if (n == count - 1) {
                        Runtime runtime = Runtime.getRuntime();
                        row.addProperty("heap_after_bytes", runtime.totalMemory() - runtime.freeMemory());
                    }
                    output.write(row.toString());
                    output.newLine();
                }
                check(input.read() == -1);
            } finally {
                processor.quit();
                instance.removeProcessor("lote6");
            }
        } finally {
            instance.stop();
            YarchDatabase.removeInstance("socl");
            YarchDatabase.shutdownStorageEngines();
        }
        check(instance.state().name().equals("OFFLINE"));
    }

    public static void main(String[] args) {
        try {
            read(Integer.parseInt(args[0]), Integer.parseInt(args[1]));
            System.exit(0);
        } catch (Throwable exc) {
            exc.printStackTrace();
            System.exit(1);
        }
    }
}
