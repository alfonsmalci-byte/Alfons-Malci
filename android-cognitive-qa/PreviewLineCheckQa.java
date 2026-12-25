package org.luna.autonoma;

final class PreviewLineCheckQa {
    private static int checked;
    private static void has(String out,String... parts){
        for(String p:parts)if(!out.contains(p))throw new AssertionError(out+" no contiene "+p);
        checked++;
    }
    private static void no(String out,String... parts){
        for(String p:parts)if(out.contains(p))throw new AssertionError(out+" contiene "+p);
        checked++;
    }
    public static void main(String[] args){
        String excerpt="Línea de prueba\nPrecio EXACTO 47 EUR\nPrecio EXACTO 147 EUR\nPrecio EXACTO 47 EUR\nMarca SENSIBLE_QA";
        has(PreviewLineCheck.compare(excerpt,false,"Precio EXACTO 47 EUR"),"exacta: 2","extraída: 2.");
        has(PreviewLineCheck.compare(excerpt,false,"Precio EXACTO 147 EUR"),"exacta: 1","extraída: 3.");
        has(PreviewLineCheck.compare(excerpt,false,"47 EUR"),"No hay coincidencia");
        has(PreviewLineCheck.compare(excerpt,false,"precio EXACTO 47 EUR"),"No hay coincidencia");
        has(PreviewLineCheck.compare(excerpt,false,"Linea de prueba"),"No hay coincidencia");
        has(PreviewLineCheck.compare(excerpt,false,"Línea de prueba"),"exacta: 1","extraída: 1.");
        has(PreviewLineCheck.compare(excerpt,false,"Precio EXACTO 47 EUR "),"No hay coincidencia");
        has(PreviewLineCheck.compare(excerpt,true,"Marca SENSIBLE_QA"),"No hay coincidencia","última línea");
        has(PreviewLineCheck.compare(excerpt,true,"Precio EXACTO 47 EUR"),"exacta: 2","última línea");
        has(PreviewLineCheck.compare("Precio EXACTO 47 EUR",true,"Precio EXACTO 47 EUR"),"No hay coincidencia","última línea");
        no(PreviewLineCheck.compare(excerpt,false,"Marca SENSIBLE_QA"),"SENSIBLE_QA");
        has(PreviewLineCheck.compare(excerpt,false,""),"Escribe una sola línea");
        has(PreviewLineCheck.compare(excerpt,false,"Precio EXACTO\n47 EUR"),"Escribe una sola línea");
        has(PreviewLineCheck.compare(excerpt,false,"Precio"+(char)0x202e),"Escribe una sola línea");
        has(PreviewLineCheck.compare(excerpt,false,"Precio"+(char)0),"Escribe una sola línea");
        has(PreviewLineCheck.compare(excerpt,false,"X".repeat(241)),"Escribe una sola línea");
        has(PreviewLineCheck.compare("X".repeat(6001),false,"X"),"No puedo comprobar");
        has(PreviewLineCheck.compare(excerpt,false,"no registrado"),"No confirma ni descarta","Sin modelo ni chat");
        if(checked!=18)throw new AssertionError("checks "+checked);
        System.out.println("LUNA_PREVIEW_LINE_HOST_18_PASS");
    }
}
