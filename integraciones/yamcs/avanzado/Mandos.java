import com.google.gson.JsonObject;
import com.google.protobuf.Value;
import com.google.protobuf.Value.KindCase;
import org.yamcs.api.Observer;
import org.yamcs.http.BadRequestException;
import org.yamcs.http.Context;
import org.yamcs.http.ForbiddenException;
import org.yamcs.http.api.CommandsApi;
import org.yamcs.protobuf.IssueCommandRequest;
import org.yamcs.protobuf.IssueCommandResponse;
import org.yamcs.security.ObjectPrivilegeType;
import org.yaml.snakeyaml.util.UriEncoder;

/** El procesador XTCE de Yamcs 5.14.2 ignora claves adicionales al construir un comando. */
public final class Mandos extends CommandsApi {
    private static boolean valid(JsonObject rule, Value value) {
        var kind = value.getKindCase();
        switch (rule.get("kind").getAsString()) {
        case "bool":
            return kind == KindCase.BOOL_VALUE;
        case "int":
            // El formulario oficial de Yamcs envía el entero como cadena decimal.
            double n;
            if (kind == KindCase.NUMBER_VALUE) n = value.getNumberValue();
            else if (kind == KindCase.STRING_VALUE && value.getStringValue().matches("0|[1-9][0-9]{0,8}"))
                n = Double.parseDouble(value.getStringValue());
            else return false;
            return n == Math.rint(n) && n >= rule.get("min").getAsInt() && n <= rule.get("max").getAsInt();
        case "str":
            return kind == KindCase.STRING_VALUE && value.getStringValue().matches(rule.get("pattern").getAsString());
        case "enum":
            if (kind == KindCase.STRING_VALUE)
                for (var choice : rule.getAsJsonArray("choices"))
                    if (choice.getAsString().equals(value.getStringValue())) return true;
            return false;
        default:
            return false;
        }
    }

    @Override
    public void issueCommand(Context ctx, IssueCommandRequest request, Observer<IssueCommandResponse> observer) {
        String path = UriEncoder.decode(request.getName());
        if (!path.startsWith("/")) path = "/" + path;
        ctx.checkObjectPrivileges(ObjectPrivilegeType.Command, path);
        if (!Canal.controller(ctx.user.getName())) throw new ForbiddenException("Perfil sin autorización vigente");
        var catalog = Canal.config.getAsJsonObject("commands");
        var code = path.substring(path.lastIndexOf('/')+1);
        if (!path.equals("/Austral6/"+code) || !catalog.has(code) || !request.getInstance().equals("austral")
                || !request.getProcessor().equals("realtime")) throw new BadRequestException("Destino incompatible");
        var rules = catalog.getAsJsonObject(code);
        var args = request.getArgs().getFieldsMap();
        if (!args.keySet().equals(rules.keySet())) throw new BadRequestException("Argumentos incompatibles");
        for (var e : args.entrySet())
            if (!valid(rules.getAsJsonObject(e.getKey()), e.getValue()))
                throw new BadRequestException("Valor fuera de catálogo");
        super.issueCommand(ctx, request, observer);
    }
}
