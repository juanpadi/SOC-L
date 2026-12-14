import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.HexFormat;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Intercambio exclusivamente local. Cada dirección y nombre forman parte de la firma. */
final class Canal {
    static final JsonObject config;
    static final String run;
    static final Path dir;
    static final HexFormat hex = HexFormat.of();
    static final SecretKeySpec key;
    static {
        try {
            config = JsonParser.parseString(Files.readString(Path.of("etc/canal.json"))).getAsJsonObject();
            run = config.get("run").getAsString();
            check(run.matches("[0-9a-f]{12}"));
            dir = Path.of("data", run, "canal");
            byte[] raw = System.in.readNBytes(1024);
            check(raw.length > 0 && raw.length < 1024);
            var secrets = JsonParser.parseString(new String(raw, StandardCharsets.US_ASCII)).getAsJsonObject();
            Arrays.fill(raw,(byte)0);
            System.setProperty("socl.server",secrets.get("server").getAsString());
            System.setProperty("socl.client",secrets.get("client").getAsString());
            key = new SecretKeySpec(hex.parseHex(secrets.get("channel").getAsString()), "HmacSHA256");
        } catch (Exception error) {
            throw new ExceptionInInitializerError(error);
        }
    }

    static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("Contrato de canal inválido");
    }

    static byte[] tag(String name, byte[] body) throws Exception {
        var mac = Mac.getInstance("HmacSHA256");
        mac.init(key);
        mac.update((run + "/" + name + "\n").getBytes(StandardCharsets.UTF_8));
        return mac.doFinal(body);
    }

    static byte[] read(String name) throws Exception {
        Path path = dir.resolve(name);
        check(!Files.isSymbolicLink(path) && Files.size(path) <= 65536);
        byte[] frame = Files.readAllBytes(path);
        byte[] body = Arrays.copyOfRange(frame, 32, frame.length);
        check(MessageDigest.isEqual(Arrays.copyOf(frame, 32), tag(name, body)));
        return body;
    }

    static JsonObject object(String name) throws Exception {
        return JsonParser.parseString(new String(read(name), StandardCharsets.UTF_8)).getAsJsonObject();
    }

    static void write(String name, JsonObject value) throws Exception {
        byte[] body = value.toString().getBytes(StandardCharsets.UTF_8);
        Path file = dir.resolve(name), tmp = dir.resolve(name + ".part");
        try (var output = Files.newOutputStream(tmp, StandardOpenOption.CREATE, StandardOpenOption.TRUNCATE_EXISTING)) {
            output.write(tag(name, body));
            output.write(body);
        }
        Files.move(tmp, file, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }

    static String grant(String uid) {
        try {
            if (uid == null || !uid.matches("[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}")) return null;
            var grants = object("lectores.json");
            if (!grants.has(uid)) return null;
            var grant = grants.getAsJsonObject(uid);
            String epoch = grant.get("epoch").getAsString();
            if (!epoch.matches("[a-f0-9]{32}") || grant.get("until").getAsLong() <= System.currentTimeMillis())
                return null;
            return (grant.get("controller").getAsBoolean() ? "C" : "L") + epoch;
        } catch (Exception error) {
            return null;
        }
    }

    static boolean controller(String uid) {
        try {
            String permit = grant(uid);
            if (permit == null || !permit.startsWith("C")) return false;
            var roles = object("activos.json");
            return roles.has(uid) && roles.get(uid).getAsLong() >= System.currentTimeMillis();
        } catch (Exception error) {
            return false;
        }
    }
}
