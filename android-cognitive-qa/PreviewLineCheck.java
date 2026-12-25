package org.luna.autonoma;

/** Literal comparison of one line in the transient DOCX extraction, never the source file itself.
 * No normalisation, interpretation, model, persistence or network. */
final class PreviewLineCheck {
    static final int MAX_QUERY=240;
    private static final String LIMIT="Escribe una sola línea de hasta 240 caracteres, sin caracteres de control.";
    private PreviewLineCheck(){}
    static String compare(String extracted,boolean clipped,String query){
        if(query==null||query.isBlank()||query.length()>MAX_QUERY) return LIMIT;
        for(int i=0;i<query.length();){
            int cp=query.codePointAt(i);
            int kind=Character.getType(cp);
            if(Character.isISOControl(cp)||kind==Character.FORMAT||
                kind==Character.LINE_SEPARATOR||kind==Character.PARAGRAPH_SEPARATOR||
                kind==Character.SURROGATE) return LIMIT;
            i+=Character.charCount(cp);
        }
        if(extracted==null||extracted.length()>6000)
            return "No puedo comprobar el extracto local.";
        String[] lines=extracted.split("\n",-1);
        // The extraction strips outer whitespace. If clipped, we cannot establish
        // whether its final line is complete, even when it appears to be intact.
        int checked=clipped?lines.length-1:lines.length;
        int count=0,first=0;
        for(int i=0;i<checked;i++){
            if(!lines[i].equals(query))continue;
            count++;
            if(first==0)first=i+1;
        }
        String result=count==0?"No hay coincidencia de línea exacta en este extracto.":
            "Coincidencias de línea exacta: "+count+". Primera línea extraída: "+first+".";
        return result+"\n"+(clipped?"Fragmento limitado; no se comprueba su última línea.\n":"")+
            "No confirma ni descarta el dato en el documento completo ni su veracidad. Sin modelo ni chat.";
    }
}
