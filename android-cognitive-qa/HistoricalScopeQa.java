package org.luna.autonoma;
import java.util.List;
public final class HistoricalScopeQa {
    private static void has(String s,String t){if(!s.contains(t))throw new AssertionError(t+" / "+s);}
    private static void req(boolean x){if(!x)throw new AssertionError();}
    public static void main(String[] args){
        req(HistoricalScope.question("¿Qué te autoricé a hacer?"));
        req(HistoricalScope.question("Dime qué te permití hacer"));
        req(!HistoricalScope.question("¿Qué puedes hacer?"));
        req(!HistoricalScope.question("Te autorizo a reservar"));
        String r=HistoricalScope.reply(List.of("Puedes comparar costes de repuestos.","No te autorizo a comprarlos. Solo quiero comparar."));
        has(r,"«Puedes comparar costes de repuestos»");has(r,"«No te autorizo a comprarlos»");has(r,"No constituyen una autorización vigente");
        r=HistoricalScope.reply(List.of("Puedes buscar un taller, pero no reservar una cita."));
        has(r,"«Puedes buscar un taller»");has(r,"«no reservar una cita»");
        r=HistoricalScope.reply(List.of("Puedes anotar el presupuesto. No puedes enviar la solicitud."));
        has(r,"«Puedes anotar el presupuesto»");has(r,"«No puedes enviar la solicitud»");
        r=HistoricalScope.reply(List.of("Mi colega dijo que puedes comprar el coche.","Puedes comprar el coche si cuesta poco.","Puedes comparar y comprar el coche.","Puedes comparar precios no comprar el coche.","Puedes comprar hasta confirmar."));
        has(r,"No encontré");req(!r.contains("«"));
        req(HistoricalScope.note("Anota que puedes buscar un taller."));
        req(HistoricalScope.note("Anota que no puedes reservar una cita."));
        req(!HistoricalScope.note("Anota que puedes reservar si cuesta poco."));
        req(!HistoricalScope.note("Anota que puedes enviar mi contraseña."));
        r=HistoricalScope.reply(List.of("Anota que puedes reservar una cita.","Anota que no puedes reservar una cita."));
        has(r,"ambos signos");has(r,"No ejecutaré");
        r=HistoricalScope.reply(List.of("Anota que puedes comparar precios."));
        has(r,"No encontré una negativa explícita; eso no demuestra permiso");
        System.out.println("LUNA_HISTORICAL_SCOPE_JAVA_PASS");
    }
}
