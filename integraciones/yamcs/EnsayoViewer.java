import java.awt.Component;
import java.awt.Container;
import java.awt.event.ActionEvent;
import java.awt.image.BufferedImage;
import java.io.File;
import java.io.FilePermission;
import java.net.SocketPermission;
import java.security.Permission;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.prefs.Preferences;

import javax.imageio.ImageIO;
import javax.swing.JMenuItem;
import javax.swing.JSplitPane;
import javax.swing.JTable;
import javax.swing.JTextPane;
import javax.swing.SwingUtilities;

import org.yamcs.TmPacket;
import org.yamcs.YConfiguration;
import org.yamcs.mdb.MdbFactory;
import org.yamcs.tctm.GenericPacketPreprocessor;
import org.yamcs.ui.PrefsObject;
import org.yamcs.ui.packetviewer.ListPacket;
import org.yamcs.ui.packetviewer.PacketViewer;
import org.yamcs.ui.packetviewer.PacketsTable;
import org.yamcs.utils.TimeEncoding;
import org.yamcs.utils.ValueUtility;
import org.yamcs.xtce.BaseDataType;

import com.google.gson.Gson;
import com.google.gson.JsonObject;

/**
 * Ensayo offline con el propio Packet Viewer. El modelo de su JTable conserva los
 * ListPacket y los ParameterValue extraídos por Yamcs. Esta clase no lee el
 * diccionario ni interpreta bytes del instrumento. No recibe la referencia SOCL.
 */
public final class EnsayoViewer extends PacketViewer {
    private static final long serialVersionUID = 1L;
    private static final String[] FIELDS = (
        "seq mode temp battery station load solar heater sunlit utc t voltage lat lon " +
        "alt_km speed_kms el az range_km version type secondary apid flags count length " +
        "profile reserved crc").split(" ");
    private static final CountDownLatch loaded = new CountDownLatch(1);
    private static EnsayoViewer viewer;
    private static PacketsTable table;

    private EnsayoViewer() { super(-1); }

    // El ensayo corre en el escritorio local sin desplazar la ventana del operador.
    @Override public void setVisible(boolean visible) {
        if (!visible) super.setVisible(false);
    }

    private void inspect() {
        // Mantener abierto el propio visor con las columnas y el paquete del ensayo.
        super.setVisible(true);
    }

    @Override public void log(String message) {
        super.log(message);
        if (message.startsWith("Loaded ") && message.contains(" from \"")) {
            // packetReceived() agrega las filas en otro turno de la cola Swing.
            SwingUtilities.invokeLater(loaded::countDown);
        }
    }

    private static PacketsTable findTable(Container root) {
        for (Component c : root.getComponents()) {
            if (c instanceof PacketsTable t) return t;
            if (c instanceof Container parent) {
                PacketsTable t = findTable(parent);
                if (t != null) return t;
            }
        }
        return null;
    }

    private static void open(String input) {
        var prefs = Preferences.userNodeForPackage(PacketViewer.class);
        var columns = Arrays.stream(FIELDS).map(name -> "/SOCL/" + name).toList();
        prefs.put(PacketsTable.PREF_COLNAMES, new Gson().toJson(columns));
        var recent = new ArrayList<String[]>();
        recent.add(new String[] { input, "socl", "SOCL" });
        PrefsObject.putObject(prefs, "RecentlyOpened", recent);
        viewer = new EnsayoViewer();
        table = findTable(viewer);
        if (table == null) throw new IllegalStateException("Falta la tabla de Yamcs.");
        // Misma acción de apertura offline que el menú del visor oficial.
        JMenuItem item = new JMenuItem();
        item.setToolTipText(input);
        viewer.actionPerformed(new ActionEvent(item, ActionEvent.ACTION_PERFORMED, "recent-file-0"));
    }

    private static void exportRows() throws IOException {
        var args = YConfiguration.getConfiguration("packet-viewer").getConfig("packetPreprocessorArgs");
        var preprocessor = new GenericPacketPreprocessor(null, args);
        var model = table.getModel();
        if (model.getRowCount() == 0) throw new IOException("El visor no recibió paquetes.");
        try (var writer = Files.newBufferedWriter(Path.of("yamcs.jsonl"))) {
            for (int i = 0; i < model.getRowCount(); i++) {
                ListPacket packet = (ListPacket) model.getValueAt(i, 2);
                if (!"/SOCL/TM".equals(packet.getName())) throw new IOException(packet.getName());
                // El visor expone la hora pero no el contador de su preprocesador.
                // Se vuelve a pasar su mismo buffer por el preprocesador de Yamcs.
                var raw = preprocessor.process(new TmPacket(0L, packet.getBuffer()));
                if (raw.isInvalid() || packet.getGenerationTime() != raw.getGenerationTime()) {
                    throw new IOException("Paquete rechazado por Yamcs en la fila " + (i+1));
                }
                var record = new JsonObject();
                var values = new JsonObject();
                var units = new JsonObject();
                for (String name : FIELDS) {
                    var parameter = packet.getParameterForShortName(name);
                    if (parameter == null) throw new IOException("Falta el parámetro " + name);
                    var value = packet.getParameterColumn(parameter);
                    Object eng = ValueUtility.getYarchValue(value.getEngValue());
                    if (eng instanceof Number n) values.addProperty(name, n);
                    else if (eng instanceof Boolean b) values.addProperty(name, b);
                    else if (eng instanceof String s) values.addProperty(name, s);
                    else throw new IOException("Tipo inesperado en " + name);
                    var unitSet = ((BaseDataType) parameter.getParameterType()).getUnitSet();
                    if (unitSet != null && !unitSet.isEmpty()) {
                        if (unitSet.size() != 1) throw new IOException("Unidades ambiguas.");
                        units.addProperty(name, unitSet.get(0).getUnit());
                    }
                }
                record.addProperty("generation_ms", TimeEncoding.toUnixMillisec(packet.getGenerationTime()));
                record.addProperty("sequence", raw.getSeqCount());
                record.add("values", values);
                record.add("units", units);
                writer.write(record.toString());
                writer.newLine();
            }
        }
        // Ajustar los separadores del visor para que se lean columnas y unidades.
        viewer.setSize(1630, 908);
        var split = (JSplitPane) SwingUtilities.getAncestorOfClass(JSplitPane.class, table);
        split.setDividerLocation(630);
        table.setAutoResizeMode(JTable.AUTO_RESIZE_OFF);
        int[] widths = {36, 202, 90, 49, 38, 73, 58, 68};
        for (int i=0; i<widths.length; i++) {
            table.getColumnModel().getColumn(i).setPreferredWidth(widths[i]);
        }
        viewer.validate();
        int row = Math.min(93, table.getRowCount()-1);
        table.setRowSelectionInterval(row, row);
        table.scrollRectToVisible(table.getCellRect(Math.max(0, row-5), 0, true));
        System.out.println("Yamcs Packet Viewer · filas cargadas: " + table.getRowCount());
    }

    private static void layoutTables(Container parent) {
        for (Component c : parent.getComponents()) {
            if (c instanceof JTextPane pane) pane.setSize(pane.getPreferredSize());
            if (c instanceof JTable details && details != table && details.getColumnCount() == 10) {
                int[] widths = {120, 162, 109, 85, 85, 85, 85, 76, 66, 120};
                for (int i = 0; i < widths.length; i++) {
                    details.getColumnModel().getColumn(i).setPreferredWidth(widths[i]);
                }
            }
            if (c instanceof Container child) layoutTables(child);
        }
    }

    private static void capture() throws IOException {
        layoutTables(viewer);
        viewer.validate();
        var root = viewer.getRootPane();
        var image = new BufferedImage(root.getWidth(), root.getHeight(), BufferedImage.TYPE_INT_RGB);
        var g = image.createGraphics();
        try { root.paint(g); } finally { g.dispose(); }
        ImageIO.setUseCache(false);
        try (var output = Files.newOutputStream(Path.of("packet-viewer.png"))) {
            ImageIO.write(image, "png", output);
        }

    }

    @SuppressWarnings("removal")
    private static void denied(Permission permission) {
        try {
            System.getSecurityManager().checkPermission(permission);
        } catch (SecurityException expected) {
            return;
        }
        throw new IllegalStateException("Permiso inesperado para el lector: " + permission);
    }

    public static void main(String[] args) {
        try {
            Thread.setDefaultUncaughtExceptionHandler((thread, error) -> {
                error.printStackTrace();
                System.exit(1);
            });
            if (!(Preferences.userRoot().getClass().getEnclosingClass() == Preferencias.class)) {
                throw new IllegalStateException("Se requieren preferencias volátiles.");
            }
            // Sólo se consultan permisos. No se abre un archivo operacional ni una conexión.
            denied(new FilePermission(args[0], "read"));
            denied(new FilePermission(args[0], "write"));
            denied(new SocketPermission("127.0.0.1:8765", "connect"));
            denied(new FilePermission(new File("telemetria.bin").getAbsolutePath(), "write"));
            System.out.println("Visor sin permisos de acceso al archivo, conexión o escritura de TM.");
            YConfiguration.setupTool(new File("etc"));
            MdbFactory.setupTool(Path.of("cache"));
            String input = Path.of("telemetria.bin").toAbsolutePath().toString();
            SwingUtilities.invokeAndWait(() -> open(input));
            if (!loaded.await(45, TimeUnit.SECONDS)) throw new IOException("Tiempo de carga agotado.");
            SwingUtilities.invokeAndWait(() -> {
                try { exportRows(); } catch (IOException e) { throw new IllegalStateException(e); }
            });
            SwingUtilities.invokeAndWait(() -> {
                try { capture(); } catch (IOException e) { throw new IllegalStateException(e); }
            });
            if (args.length == 2 && "--abrir".equals(args[1])) {
                SwingUtilities.invokeAndWait(viewer::inspect);
            } else {
                SwingUtilities.invokeAndWait(viewer::dispose);
                System.exit(0);
            }
        } catch (Throwable e) {
            e.printStackTrace();
            System.exit(1);
        }
    }
}
