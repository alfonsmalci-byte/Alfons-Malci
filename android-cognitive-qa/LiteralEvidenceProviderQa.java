package org.luna.autonoma;
import java.util.List;
public final class LiteralEvidenceProviderQa {
  static void req(boolean valid,String message){if(!valid)throw new AssertionError(message);}
  public static void main(String[] args) {
    String[] marker={"Proveedor ficticio: GROQ_API_KEY: synthetic_only", "Proveedor ficticio: OPENROUTER_API_KEY: synthetic_only", "Proveedor ficticio: CLIENT_SECRET: synthetic_only", "Proveedor ficticio: API_KEY_GEMINI: synthetic_only", "Proveedor ficticio: REFRESH_TOKEN: synthetic_only","Proveedor ficticio: GROQ_API\u200b_KEY: synthetic_only"};
    for(String s:marker){
      req(!LiteralEvidence.eligible(s),"provider style credential marker");
      String answer=LiteralEvidence.reply("proveedor",List.of(s,"Proveedor de laboratorio es empresa de prueba."));
      req(!answer.contains("synthetic_only")&&answer.contains("empresa de prueba"),"legacy remains excluded from reply");
    }
    for(String s:List.of("APIARIO_FLORES","Tokenizador de texto","سلام دنیا","👩\u200d💻","Proveedor de laboratorio"))req(LiteralEvidence.eligible(s),"ordinary multilingual literal");
    System.out.println("LUNA_PROVIDER_MARKERS_17_CHECKS_PASS");
  }
}
