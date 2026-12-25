package org.luna.autonoma;
import java.util.List;
public final class BudgetDialogueQa {
    static final String FIRST="En un ejemplo tengo siete cajas de ocho euros cada una y solo cincuenta euros. ¿Cuánto cuestan todas juntas?";
    static final String FOLLOW="¿Y cuánto me falta?";
    static final String CORRECT="Perdona, eran seis cajas. ¿Me sobra o me falta dinero ahora y cuánto?";
    private static void has(String s,String t){if(s==null||!s.contains(t))throw new AssertionError(t+" / "+s);}
    private static void req(boolean x){if(!x)throw new AssertionError();}
    public static void main(String[] args){
        String r=BudgetDialogue.reply(FIRST,List.of());
        has(r,"56 €");has(r,"Faltan 6 €");has(r,"No he comprado nada");
        r=BudgetDialogue.reply(FOLLOW,List.of(FIRST));has(r,"último cálculo guardado");has(r,"Faltan 6 €");
        r=BudgetDialogue.reply(CORRECT,List.of(FIRST,FOLLOW));has(r,"6 cajas");has(r,"48 €");has(r,"sobran 2 €");
        r=BudgetDialogue.reply("¿Y cuánto me sobra?",List.of(FIRST,FOLLOW,CORRECT));has(r,"sobran 2 €");has(r,"48 €");
        String decimal="Tengo 10 euros y compro 3 unidades a 2,35 euros cada una";
        r=BudgetDialogue.reply("¿Y cuánto me sobra?",List.of(FIRST,decimal));has(r,"7.05 €");has(r,"sobran 2.95 €");
        r=BudgetDialogue.reply("Perdona, eran seis botellas. ¿Me alcanza?",List.of(FIRST));has(r,"Confírmame");req(!r.contains("48 €"));
        r=BudgetDialogue.reply("Tengo 1.200 euros y compro 7 cajas a 8 euros cada una",List.of());has(r,"Importe ambiguo");req(!r.contains("Coste:"));
        req(BudgetDialogue.reply(FOLLOW,List.of(FIRST,"Cuéntame algo interesante."))==null);
        req(BudgetDialogue.reply(FOLLOW,List.of(FIRST,"«Tengo 100 euros»"))==null);
        has(BudgetDialogue.reply(FOLLOW,List.of("Cuéntame algo interesante.",FIRST)),"Faltan 6 €");
        for(String invalid:List.of("Compra 6 cajas por 48 euros","Si tengo 50 euros y compro 7 cajas a 8 euros, ¿cuánto me falta?","Tengo 50 euros y compro 7 cajas a 8 euros y contrata el plan","Mi amigo tiene 50 euros y compra 7 cajas a 8 euros"))req(BudgetDialogue.intent(invalid)==null);
        has(BudgetDialogue.reply("Tengo 50 euros y compro 0 cajas a 8 euros",List.of()),"cantidad debe ser positiva");
        System.out.println("LUNA_BUDGET_DIALOGUE_JAVA_PASS");
    }
}
