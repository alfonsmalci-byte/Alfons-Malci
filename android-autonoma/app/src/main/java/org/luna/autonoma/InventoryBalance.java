package org.luna.autonoma;

import java.math.BigDecimal;
import java.text.Normalizer;
import java.util.regex.Pattern;

/** Offline calculation from the user's labeled fields; no model, unit conversion or persistence. */
final class InventoryBalance {
    enum Unit {
        PIECE("unidades",true), BOX("cajas",true), ROLL("rollos",true),
        METER("metros",false), KILO("kg",false), LITER("litros",false);
        final String label;
        final boolean discrete;
        Unit(String label, boolean discrete){this.label=label;this.discrete=discrete;}
    }
    private static final Pattern DECIMAL=Pattern.compile("[0-9]{1,9}(?:[.,][0-9]{1,3})?");
    record Result(String item, Unit unit, BigDecimal ordered, BigDecimal delivered, BigDecimal difference) {
        String render(WorkFormat format) {
            String facts="Pedido: "+number(ordered)+" · Entregado: "+number(delivered)+" · Unidad: "+unit.label;
            if(difference.signum()<0)
                return "Diferencia en "+item+": se entregó de más ("+number(difference.negate())+" "+unit.label+").\n"+facts;
            String value=number(difference);
            if(format==WorkFormat.TABLE)
                return "Material | Cantidad pendiente | Unidad\n"+item+" | "+value+" | "+unit.label+"\n\n"+facts;
            return (format==WorkFormat.BULLETS?"• ":"")+item+": faltan "+value+" "+unit.label+".\n"+facts;
        }
    }

    private InventoryBalance(){}

    static Result compare(String label,String ordered,Unit orderedUnit,String delivered,Unit deliveredUnit) {
        String item=Normalizer.normalize(label==null?"":label.strip(),Normalizer.Form.NFC);
        if(item.isEmpty()||item.length()>100||!item.matches("[\\p{L}\\p{M}\\p{N} ()+.,/_'-]+"))
            throw new IllegalArgumentException("Escribe un nombre de material de hasta 100 caracteres.");
        if(orderedUnit==null||deliveredUnit==null)
            throw new IllegalArgumentException("Selecciona la unidad del pedido y de la entrega.");
        if(orderedUnit!=deliveredUnit)
            throw new IllegalArgumentException("Las dos unidades deben coincidir. Luna no convierte unidades en esta herramienta.");
        BigDecimal want=quantity(ordered,orderedUnit,"pedida");
        BigDecimal have=quantity(delivered,deliveredUnit,"entregada");
        return new Result(item,orderedUnit,want,have,want.subtract(have));
    }

    private static BigDecimal quantity(String text,Unit unit,String role) {
        String s=text==null?"":text.strip();
        if(!DECIMAL.matcher(s).matches())
            throw new IllegalArgumentException("Introduce la cantidad "+role+" sin unidades ni separadores de miles.");
        BigDecimal n=new BigDecimal(s.replace(',','.'));
        if(unit.discrete&&n.stripTrailingZeros().scale()>0)
            throw new IllegalArgumentException("Introduce una cantidad "+role+" entera para "+unit.label+".");
        return n;
    }

    private static String number(BigDecimal n){
        return n.stripTrailingZeros().toPlainString().replace('.',',');
    }
}
