import java.util.HashMap;
import java.util.Map;
import java.util.prefs.AbstractPreferences;
import java.util.prefs.Preferences;
import java.util.prefs.PreferencesFactory;

/** Evita que Swing y Packet Viewer persistan preferencias en el registro de Windows. */
public final class Preferencias implements PreferencesFactory {
    private final Preferences user = new Node(null, "");
    private final Preferences system = new Node(null, "");

    public Preferences userRoot() { return user; }
    public Preferences systemRoot() { return system; }

    private static final class Node extends AbstractPreferences {
        private final Map<String, String> data = new HashMap<>();

        Node(Node parent, String name) { super(parent, name); }

        protected void putSpi(String k, String v) { data.put(k, v); }
        protected String getSpi(String k) { return data.get(k); }
        protected void removeSpi(String k) { data.remove(k); }
        protected void removeNodeSpi() { data.clear(); }
        protected String[] keysSpi() { return data.keySet().toArray(String[]::new); }
        protected String[] childrenNamesSpi() { return new String[0]; }
        protected AbstractPreferences childSpi(String name) { return new Node(this, name); }
        protected void syncSpi() {}
        protected void flushSpi() {}
    }
}
