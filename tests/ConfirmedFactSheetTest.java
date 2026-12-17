package org.luna.autonoma;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class ConfirmedFactSheetTest {
    private static void check(boolean value,String name){if(!value)throw new AssertionError(name);}
    private static void invalid(String input){
        try{ConfirmedFactSheet.parse(input);}
        catch(IllegalArgumentException expected){return;}
        throw new AssertionError("Invalid request accepted");
    }
    public static void main(String[] args) throws Exception {
        var request=ConfirmedFactSheet.parse("Entrega\r\nPresupuesto\nFase\nMaterial");
        var data=new LinkedHashMap<>(Map.of("entrega","martes","presupuesto","80 EUR",
            "material","madera · Përshëndetje 🌙","otro","NO MOSTRAR"));
        data.put("entrega","jueves");
        byte[] serialized=ConfirmedFacts.encode(data);
        var read=ConfirmedFacts.decode(serialized);
        String report=ConfirmedFactSheet.render(request,read);
        check(report.equals("Entrega\nDato confirmado: jueves\n\nPresupuesto\nDato confirmado: 80 EUR"
                +"\n\nFase\nSin dato confirmado\n\nMaterial\nDato confirmado: madera · Përshëndetje 🌙"),
            "approved correction, currency, order, absent field and Unicode");
        check(read.equals(data)&&!report.contains("NO MOSTRAR")&&!report.contains("martes"),"no unrelated or stale data");
        check(ConfirmedFactSheet.render(ConfirmedFactSheet.parse("Etapa"),Map.of("etapa","Sin dato confirmado"))
                .equals("Etapa\nDato confirmado: Sin dato confirmado"),"confirmed literal distinguishable from missing status");
        check(ConfirmedFactSheet.parse("a\nb\nc\nd\ne\nf").size()==6,"six fields");
        check(ConfirmedFactSheet.parse(" MATERIAl ").get(0).key().equals("material"),"canonical key");
        invalid(null);invalid("\n \n");invalid("Precio\nPRECIO");invalid("Útil\nU\u0301til");
        invalid("a\nb\nc\nd\ne\nf\ng");invalid("a".repeat(49));invalid("en\u200bgaño");
        invalid("etiqueta\rsegunda");invalid("x".repeat(ConfirmedFactSheet.MAX_INPUT+1));
        System.out.println("luna_private_sheet=PASS exact confirmed correction, separation, bounds and missing fields");
    }
}
