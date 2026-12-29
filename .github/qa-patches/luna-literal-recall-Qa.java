package org.luna.autonoma;
import java.util.List;
import java.util.ArrayList;
final class LiteralRecallQa {
    private static int checks=0;
    private static void has(String out,String m){if(!out.contains(m))throw new AssertionError(m+" missing: "+out);checks++;}
    private static void no(String out,String m){if(out.contains(m))throw new AssertionError(m+" leaked: "+out);checks++;}
    static String recall(String q,String... texts){return LiteralEvidence.reply(q,List.of(texts));}
    public static void main(String[] args){
        if(args[0].equals("baseline")){
            String old=recall("año","El ano es una parte del cuerpo.","El año del proyecto fue 2025.");
            has(old,"El ano es una parte del cuerpo.");has(old,"El año del proyecto fue 2025.");
            old=recall("fată","La palabra fata está en la hoja.","La palabra fată está en el cuaderno.");
            has(old,"La palabra fata está en la hoja.");has(old,"La palabra fată está en el cuaderno.");
            has(recall("montana","La montaña era alta."),"La montaña era alta.");
            no(recall("montana","La montaña era alta."),"aproximada");
            System.out.println("BASELINE_COLISION_DIACRITICOS_Y_FALLBACK_SIN_ETIQUETA "+checks);return;
        }
        String exact=recall("año","El ano es una parte del cuerpo.","El año del proyecto fue 2025.");
        has(exact,"El año del proyecto fue 2025.");no(exact,"El ano es una parte del cuerpo.");no(exact,"aproximada");
        exact=recall("fată","La palabra fata está en la hoja.","La palabra fată está en el cuaderno.");
        has(exact,"La palabra fată está en el cuaderno.");no(exact,"La palabra fata está en la hoja.");
        exact=recall("città","La palabra citta sin acento aparece.","La città de prueba es Roma.");
        has(exact,"La città de prueba es Roma.");no(exact,"La palabra citta sin acento aparece.");
        exact=recall("shëtitje","El texto contiene shetitje.","Hice una shëtitje en la ciudad.");
        has(exact,"Hice una shëtitje en la ciudad.");no(exact,"El texto contiene shetitje.");
        exact=recall("AÑO","Una fila contiene año del proyecto.","Otra fila solo contiene ano.");
        has(exact,"Una fila contiene año del proyecto.");no(exact,"Otra fila solo contiene ano.");
        exact=recall("montana","La montaña era alta.");
        has(exact,"La montaña era alta.");has(exact,"aproximada sin distinguir acentos");has(exact,"no equivale a una coincidencia exacta");
        exact=recall("montaña","La montana escrita sin acento.","La montaña es verde.");
        has(exact,"La montaña es verde.");no(exact,"La montana escrita sin acento.");no(exact,"aproximada");
        exact=recall("año proyecto","El ano de este proyecto.","El año del proyecto fue 2025.","El año de la obra anterior.");
        has(exact,"El año del proyecto fue 2025.");no(exact,"El ano de este proyecto.");no(exact,"El año de la obra anterior.");
        exact=recall("año presupuesto","El año fue bueno.","No hay presupuesto todavía.");
        has(exact,"coincidencias parciales");has(exact,"El año fue bueno.");has(exact,"No hay presupuesto todavía.");
        exact=recall("montana ruta","La montaña tenía una ruta.","La otra montaña no consta.");
        // Exact tokens (ruta) exist; never add accent-folded rows in that case.
        has(exact,"La montaña tenía una ruta.");no(exact,"La otra montaña no consta.");
        exact=recall("montana donde","La montaña fue alta.","Escribe donde la respuesta.");
        has(exact,"La montaña fue alta.");has(exact,"aproximada");
        exact=recall("proveedor","Mi proveedor usa un token falso.","Luna: proveedor inventado","Proveedor de laboratorio es empresa de prueba.");
        no(exact,"token falso");no(exact,"proveedor inventado");has(exact,"Proveedor de laboratorio es empresa de prueba.");
        exact=recall("planta","¿Qué te dije sobre planta?","La planta es verde.","Escribe sobre planta roja.");
        no(exact,"¿Qué te dije sobre planta?");has(exact,"La planta es verde.");
        has(recall("montaña","Sin coincidencias."),"otros mensajes");
        ArrayList<String> many=new ArrayList<>();for(int i=0;i<220;i++)many.add("Proyecto fila "+i);
        exact=LiteralEvidence.reply("proyecto",many);has(exact,"Proyecto fila 0");has(exact,"Proyecto fila 3");no(exact,"Proyecto fila 4");no(exact,"Proyecto fila 200");
        System.out.println("LUNA_EXACT_RECALL_ACCENT_BOUNDARIES_PASS "+checks);
    }
}
