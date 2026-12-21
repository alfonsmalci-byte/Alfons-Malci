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
        System.out.println("PROFILE_OVERVIEW_HOST_PASS");
    }
}
