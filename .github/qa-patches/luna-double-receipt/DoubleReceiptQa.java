package org.luna.autonoma;
import java.util.*;
public class DoubleReceiptQa {
  static int checks=0;
  static final LunaBrain.Answerer forbidden=p->{throw new AssertionError("Unexpected model callback");};
  static final String Q="Ahora duplica ese resultado";
  static final String MISSING="No encuentro un cálculo anterior que pueda comprobar.";
  static String[] row(String operation){return new String[]{operation,LocalTools.route(operation)};}
  static String result(String q,List<String[]> history,String[] receipt)throws Exception{
    var out=LunaBrain.answer(q,history,forbidden,forbidden,receipt);
    if(out.route!=LunaBrain.Route.TOOL)throw new AssertionError(out.route);
    return out.text;
  }
  static void eq(String actual,String expected){
    if(!actual.equals(expected))throw new AssertionError("expected="+expected+" actual="+actual); checks++;
  }
  public static void main(String[] args)throws Exception{
    boolean baseline=args[0].equals("baseline");
    String[] previous=row("17+35×2");
    List<String[]> stale=Collections.singletonList(previous);
    eq(previous[1],"= 87");
    if(baseline){
      eq(result(Q,stale,null),"= 174");
      System.out.println("BASELINE_REPRODUCED: unacknowledged SQLite calculation 87 -> 174, no callbacks");
      return;
    }
    eq(result(Q,stale,null),MISSING);
    eq(result(Q,stale,previous),"= 174");
    eq(result("Duplica el resultado, responde solo con el número",stale,previous),"174");
    eq(result(Q,stale,new String[]{"17+35×2","= 88"}),MISSING);
    eq(result(Q,stale,new String[]{"Explica un ejemplo","= 87"}),MISSING);
    eq(result(Q,stale,new String[]{"\"17+35×2\"","= 87"}),MISSING);
    eq(result(Q,stale,new String[]{"17+35×2","= 87\n"}),MISSING);
    eq(result(Q,stale,row("10×4÷2")),"= 40");
    eq(result(Q,Collections.emptyList(),row("10×4÷2")),"= 40");
    eq(result(Q,stale,row("1/3")),MISSING);
    eq(result("17+35×2",stale,null),"= 87");
    eq(result("10×4÷2",stale,null),"= 20");
    eq(result("¿Cuál es la superficie total de las paredes? Responde solo con el resultado en m².",Collections.singletonList(new String[]{"Son 4 m, 6 m y 9 m de ancho, con 2 m de altura.","Entendido"}),null),"38 m²");
    System.out.println("CANDIDATE_PASS checks="+checks+" no model callbacks");
  }
}
