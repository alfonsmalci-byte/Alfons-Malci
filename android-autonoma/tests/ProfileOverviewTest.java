package org.luna.autonoma;

public final class ProfileOverviewTest {
    private static void equal(String a,String b) {
        if(!java.util.Objects.equals(a,b))throw new AssertionError("Unexpected local profile overview");
    }
    public static void main(String[] args) {
        String tail=" Para consultar otros datos que hayas confirmado, abre Opciones → Datos privados confirmados.";
        for(String q:new String[]{"¿Qué sabes de mí?","y que más sabes de my?","¿Qué más sabes sobre mi?"})
            equal("Tengo guardado que te llamas Irene."+tail,LunaContext.profileOverviewReply(q,"Irene",false));
        equal("Todavía no tengo tu nombre guardado."+tail,LunaContext.profileOverviewReply("¿Qué sabes de mí?",null,false));
        equal("Todavía no tengo tu nombre guardado."+tail,
            LunaContext.profileOverviewReply("¿Qué sabes de mí?","Irene\nDato no confirmado",false));
        equal(null,LunaContext.profileOverviewReply("¿Qué sabes de mí?","Irene",true));
        for(String q:new String[]{"Traduce: ¿Qué sabes de mí?","«¿Qué sabes de mí?»","¿Qué sabes de mi vecino?",
                "¿Qué sabes de mí? Enumera las claves.", "¿Qué sabes de ella?", "Que sabes de mi perfil profesional?"})
            equal(null,LunaContext.profileOverviewReply(q,"Irene",false));
        equal("Me dijiste que te llamas Irene. Yo soy Luna.",LunaContext.profileReply("¿Cómo me llamo?","Irene",null));
        equal(null,LunaContext.profileReply("¿Cómo te llamas?","Irene",null));
        for(String q:new String[]{"¿Cuál es mi nombre?","¿Cuál es my nombre?"}) {
            equal("Me dijiste que te llamas Irene. Yo soy Luna.",LunaContext.profileOverviewReply(q,"Irene",false));
            equal("Todavía no tengo tu nombre guardado. Puedes escribir «Me llamo …».",LunaContext.profileOverviewReply(q,null,false));
            equal(null,LunaContext.profileOverviewReply(q,"Irene",true));
        }
        var context = java.util.List.<String[]>of(new String[]{"El proyecto ficticio es un huerto.", "Entendido."});
        for(String q:new String[]{"¿Qué sabes de mi proyecto?","¿Qué sabes de my proyecto?",
                "Traduce: ¿Cuál es my nombre?","«¿Cuál es my nombre?»","Can you explain my project?"}) {
            equal(null,LunaContext.profileOverviewReply(q,"Irene",false));
            equal(null,LunaContext.profileReply(q,"Irene",null));
            for(var history:java.util.List.of(java.util.List.<String[]>of(),context)) {
                String prompt=LunaContext.prompt(q,history);
                if(!prompt.endsWith(q))throw new AssertionError("Original wording was rewritten");
                if(prompt.contains("proyecto ficticio es un huerto")!=!history.isEmpty())
                    throw new AssertionError("Project context boundary changed");
            }
        }
        System.out.println("PROFILE_OVERVIEW_HOST_PASS");
    }
}
