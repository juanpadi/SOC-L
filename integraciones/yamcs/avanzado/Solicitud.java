import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import com.google.gson.JsonObject;
import org.yamcs.cmdhistory.CommandHistoryPublisher;
import org.yamcs.cmdhistory.CommandHistoryPublisher.AckStatus;
import org.yamcs.commanding.PreparedCommand;
import org.yamcs.protobuf.Commanding.CommandId;
import org.yamcs.tctm.AbstractTcDataLink;
import org.yamcs.utils.ValueUtility;

/** Deposita solicitudes del catálogo. No hay transporte externo ni ejecutor de telemandos. */
public final class Solicitud extends AbstractTcDataLink {
    private final ScheduledExecutorService poll = Executors.newSingleThreadScheduledExecutor();
    private volatile boolean error;
    @Override protected void doStart() {
        notifyStarted();
        poll.scheduleWithFixedDelay(this::checkReplies, 250, 100, TimeUnit.MILLISECONDS);
    }
    @Override protected void doStop() { poll.shutdownNow(); notifyStopped(); }
    @Override protected Status connectionStatus() { return error ? Status.UNAVAIL : Status.OK; }

    @Override public synchronized boolean sendCommand(PreparedCommand pc) {
        var cmd = pc.getCommandId();
        try {
            Canal.check(isRunning() && !isDisabled() && !pc.isRaw() && pc.getMetaCommand()!=null);
            Canal.check(Canal.controller(pc.getUsername()));
            String name = pc.getMetaCommand().getQualifiedName();
            Canal.check(name.equals(cmd.getCommandName()) && name.matches("/Austral6/[A-Z_]+"));
            var args = new JsonObject();
            if (pc.getArgAssignment()!=null) for (var assignment:pc.getArgAssignment().entrySet()) {
                String key = assignment.getKey().getName();
                Object value = ValueUtility.getYarchValue(assignment.getValue().getEngValue());
                if (value instanceof String s) args.addProperty(key,s);
                else if (value instanceof Boolean b) args.addProperty(key,b);
                else if (value instanceof Number n) args.addProperty(key,n);
                else throw new IllegalArgumentException();
            }
            String id = Canal.hex.formatHex(MessageDigest.getInstance("SHA-256").digest(cmd.toByteArray()));
            String file = "pedidos/" + id + ".json";
            Canal.check(!Files.exists(Canal.dir.resolve(file)));
            var request = new JsonObject();
            request.addProperty("id",id);
            request.addProperty("uid",pc.getUsername());
            request.addProperty("code",pc.getMetaCommand().getName());
            request.addProperty("issued",System.currentTimeMillis());
            request.addProperty("run",Canal.run);
            request.addProperty("cid",Base64.getEncoder().encodeToString(cmd.toByteArray()));
            request.add("args",args);
            Canal.write(file,request);
            commandHistoryPublisher.publish(cmd,"SolicitudSOCL",id);
            commandHistoryPublisher.publish(cmd,"EjercicioSOCL",Canal.run);
            dataOut(1,0);
            ackCommand(cmd);
        } catch (Exception e) {
            failedCommand(cmd,"Se requiere control de turno vigente y un comando definido.");
        }
        return true;
    }

    private void checkReplies() {
        if (isDisabled() || !isRunning()) return;
        try (var files=Files.list(Canal.dir.resolve("acuse"))) {
            for (var path:files.filter(p->p.getFileName().toString().endsWith(".json")).sorted().toList()) {
                var reply=Canal.object("acuse/"+path.getFileName());
                var cmd=CommandId.parseFrom(Base64.getDecoder().decode(reply.get("cid").getAsString()));
                var stage=reply.get("estado").getAsString();
                Canal.check(stage.matches("[A-Za-z]{1,35}"));
                String message=reply.get("detalle").getAsString();
                var status=reply.get("ok").getAsBoolean()?AckStatus.OK:AckStatus.NOK;
                long time=getCurrentTime();
                commandHistoryPublisher.publishAck(cmd,"Verifier_"+stage,time,status,message);
                if (reply.get("final").getAsBoolean()) {
                    commandHistoryPublisher.publishAck(cmd,CommandHistoryPublisher.CommandComplete_KEY,time,status,message);
                }
                Files.delete(path);
            }
            error=false;
        } catch (Exception e) {
            if (!error) log.warn("No se pudo incorporar una respuesta del turno.");
            error=true;
        }
    }
}
