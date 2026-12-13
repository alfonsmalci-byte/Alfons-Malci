package org.luna.autonoma;
import static org.luna.autonoma.InventoryBalance.Unit.*;

final class InventoryBalanceTest {
    public static void main(String[] args) {
        check("2",InventoryBalance.compare("Cinta","9",ROLL,"7",ROLL).difference().toPlainString());
        check("7",InventoryBalance.compare("Cinta","9",ROLL,"2",ROLL).difference().toPlainString());
        String extra=InventoryBalance.compare("Cinta","7",ROLL,"9",ROLL).render(WorkFormat.TABLE);
        if(!extra.contains("de más (2 rollos)")||extra.contains("faltan"))throw new AssertionError(extra);
        reject(()->InventoryBalance.compare("Cajas","9",BOX,"7",PIECE),"coincidir");
        reject(()->InventoryBalance.compare("Cajas","9",BOX,"7",null),"Selecciona");
        check("1",InventoryBalance.compare("Cajas","8",BOX,"7",BOX).difference().toPlainString());
        check("3.275",InventoryBalance.compare("Cable","10,525",METER,"7.250",METER).difference().toPlainString());
        reject(()->InventoryBalance.compare("Cable","1,5.6",METER,"1",METER),"pedida");
        reject(()->InventoryBalance.compare("Cajas","1,5",BOX,"1",BOX),"entera");
        reject(()->InventoryBalance.compare("Pintura","2",LITER,"-1",LITER),"entregada");
        reject(()->InventoryBalance.compare("Cinta | Pirata","2",ROLL,"1",ROLL),"material");
        var due=InventoryBalance.compare("Tapones de prueba","12",BOX,"10",BOX);
        String table=due.render(WorkFormat.TABLE), bullets=due.render(WorkFormat.BULLETS);
        if(!table.contains("Tapones de prueba | 2 | cajas")||!bullets.contains("faltan 2 cajas")
           ||!table.contains("Pedido: 12 · Entregado: 10"))throw new AssertionError("format changed facts");
        check("0",InventoryBalance.compare("Tornillos","2",PIECE,"2",PIECE).difference().toPlainString());
        System.out.println("Inventory balance host checks passed");
    }
    private static void reject(Runnable op,String message) {
        try {op.run();throw new AssertionError("accepted invalid input");}
        catch(IllegalArgumentException ex){if(!ex.getMessage().contains(message))throw new AssertionError(ex);}
    }
    private static void check(String expected,String actual){if(!expected.equals(actual))throw new AssertionError(actual);}
}
