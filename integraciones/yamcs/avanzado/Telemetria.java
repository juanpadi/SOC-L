import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.TreeMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import org.yamcs.TmPacket;
import org.yamcs.YamcsServer;
import org.yamcs.parameter.ParameterValue;
import org.yamcs.tctm.AbstractTmDataLink;
import org.yamcs.utils.TimeEncoding;
import org.yamcs.utils.ValueUtility;
import org.yamcs.xtce.DataSource;
import com.google.gson.JsonObject;

/** Un ordinal de transporte distinto de la secuencia física preserva retransmisiones en Yarch. */
public final class Telemetria extends AbstractTmDataLink {
    private final ScheduledExecutorService poll = Executors.newSingleThreadScheduledExecutor();
    private volatile boolean error;
    private volatile boolean groundError;
    private int receipt;
    private long latest, lastCheck, lastStamp, published, late, disorder, duplicates, gaps;
    private boolean previousLive;
    private final TreeMap<Integer,Integer> ranges = new TreeMap<>();

    @Override protected void doStart() {
        try {
            var saved = Canal.object("avance.json");
            receipt = saved.get("packets").getAsInt();
            if (saved.has("ranges")) {
                for (var item : saved.getAsJsonObject("ranges").entrySet())
                    ranges.put(Integer.valueOf(item.getKey()),item.getValue().getAsInt());
                latest = saved.get("latest").getAsLong();
                duplicates = saved.get("duplicates").getAsLong();
                disorder = saved.get("disorder").getAsLong();
                late = saved.get("late").getAsLong();
                gaps = saved.get("gaps").getAsLong();
            } else if (receipt>0 && Canal.config.has("ground")) {
                throw new IllegalStateException("El archivo previo carece del registro de secuencias.");
            }
            notifyStarted();
            poll.scheduleWithFixedDelay(this::receive, 100, 8, TimeUnit.MILLISECONDS);
        } catch (Exception e) { notifyFailed(e); }
    }
    @Override protected void doStop() {
        poll.shutdownNow();
        notifyStopped();
    }
    @Override protected Status connectionStatus() { return error || groundError ? Status.UNAVAIL : Status.OK; }

    // La unión de intervalos conserva huecos y distingue nuevas secuencias tardías
    // de repeticiones sin reservar memoria proporcional al valor del contador.
    private void track(JsonObject state, int seq, long utc, long received) {
        var lower = ranges.floorEntry(seq);
        var upper = ranges.ceilingEntry(seq);
        if (lower != null && lower.getValue() >= seq) {
            duplicates++;
        } else {
            if (upper != null) disorder++;
            int start = seq, end = seq;
            if (lower != null && lower.getValue() == seq-1) {
                start = lower.getKey();
                ranges.remove(start);
            }
            if (upper != null && upper.getKey()-1 == seq) {
                end = upper.getValue();
                ranges.remove(upper.getKey());
            }
            ranges.put(start,end);
        }
        latest = Math.max(latest, utc);
        if (received-utc > 5000L) late++;
        gaps = (long) ranges.lastEntry().getValue() - ranges.firstKey() + 1 - (receipt+1-duplicates);
        var spans = new JsonObject();
        ranges.forEach((first,last) -> spans.addProperty(first.toString(),last));
        state.add("ranges",spans);
        state.addProperty("latest",latest);
        state.addProperty("gaps",gaps);
        state.addProperty("duplicates",duplicates);
        state.addProperty("late",late);
        state.addProperty("disorder",disorder);
    }

    private void ground() {
        long tick = System.nanoTime();
        if (tick-lastCheck < 250_000_000L && lastCheck != 0) return;
        lastCheck = tick;
        try {
            if (!Files.exists(Canal.dir.resolve("reloj.json"))) return;
            var context = Canal.object("reloj.json");
            long now = context.get("now").getAsLong();
            long stamp = context.get("stamp").getAsLong();
            long ago = System.currentTimeMillis()-stamp;
            boolean live = ago >= -2000 && ago < 15000;
            if (stamp == lastStamp && published == receipt && live == previousLive && !groundError) return;
            long age = latest == 0 ? -1 : Math.max(0,now-latest);
            boolean contact = context.get("contact").getAsBoolean();
            boolean service = context.get("service").getAsBoolean();
            boolean stale = !live || age < 0 || age > 15000;
            boolean loss = live && contact && (!service || stale);
            var proc = YamcsServer.getServer().getInstance("austral").getProcessor("realtime");
            var manager = proc.getParameterProcessorManager().getSoftwareParameterManager(DataSource.LOCAL);
            var values = new ArrayList<ParameterValue>();
            var data = new JsonObject();
            data.addProperty("GND_NOW_MS",now);
            data.addProperty("GND_AGE_MS",age);
            data.addProperty("GND_LIVE",live ? 1 : 0);
            data.addProperty("GND_CONTACT",contact ? 1 : 0);
            data.addProperty("GND_SERVICE",service ? 1 : 0);
            data.addProperty("GND_STALE",stale ? 1 : 0);
            data.addProperty("GND_LOSS",loss ? 1 : 0);
            data.addProperty("GND_GAPS",gaps);
            data.addProperty("GND_DUPLICATES",duplicates);
            data.addProperty("GND_LATE",late);
            data.addProperty("GND_ORDER",disorder);
            data.addProperty("GND_COUNT",receipt);
            for (var entry : data.entrySet()) {
                var p = new ParameterValue(proc.getMdb().getParameter("/Austral6/"+entry.getKey()));
                p.setGenerationTime(TimeEncoding.fromUnixMillisec(now));
                p.setAcquisitionTime(TimeEncoding.getWallclockTime());
                p.setEngValue(ValueUtility.getSint64Value(entry.getValue().getAsLong()));
                values.add(p);
            }
            manager.updateParameters(values);
            lastStamp = stamp;
            published = receipt;
            previousLive = live;
            groundError = false;
        } catch (Exception ex) {
            if (!groundError) log.warn("Datos de tierra sin actualizar. Revisar el reloj local.");
            groundError = true;
        }
    }

    private void receive() {
        if (isDisabled() || !isRunning()) return;
        if (Canal.config.has("ground")) ground();
        if (error) return;
        try {
            String name = "entrada/" + (receipt+1) + ".tm";
            var path = Canal.dir.resolve(name);
            if (!Files.exists(path)) return;
            byte[] bytes = Canal.read(name);
            Canal.check(bytes.length == Canal.config.get("size").getAsInt());
            var frame = ByteBuffer.wrap(bytes);
            int seq = frame.getInt(6);
            long utc = frame.getLong(10), received = frame.getLong(18);
            Canal.check(frame.getShort(0)==43 && (frame.getShort(2)&65535)==(0xc000|(seq&16383))
                && frame.getShort(4)==bytes.length-7 && seq>0 && received>=utc && frame.get(34)==6
                && Integer.toUnsignedLong(frame.getInt(35))==Canal.config.get("schema").getAsLong());
            var tm = packetPreprocessor.process(new TmPacket(TimeEncoding.fromUnixMillisec(received), bytes));
            Canal.check(tm != null && !tm.isInvalid() && tm.getSeqCount() == seq
                && TimeEncoding.toUnixMillisec(tm.getGenerationTime()) == utc);
            tm.setSequenceCount(receipt+1);
            processPacket(tm);
            updateStats(bytes.length);
            var state = new JsonObject();
            state.addProperty("packets", receipt+1);
            state.addProperty("seq", seq);
            state.addProperty("utc", utc);
            state.addProperty("received", received);
            state.addProperty("wall", frame.getLong(26));
            if (Canal.config.has("ground")) track(state,seq,utc,received);
            Canal.write("avance.json", state);
            receipt++;
            Files.delete(path);
            error = false;
        } catch (Exception e) {
            if (!error) log.warn("Entrega local rechazada. Revisar la integridad de la entrada.");
            error = true;
        }
    }
}
