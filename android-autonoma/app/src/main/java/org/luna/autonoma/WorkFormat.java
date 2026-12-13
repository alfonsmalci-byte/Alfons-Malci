package org.luna.autonoma;

/** Fixed values only: stored content cannot inject arbitrary system instructions. */
enum WorkFormat {
    NONE("Sin preferencia",""),
    BULLETS("Lista breve","usa una lista breve con viñetas"),
    TABLE("Tabla: material, cantidad, unidad","usa una tabla con las columnas material, cantidad y unidad separadas por |, un material por fila; no añadas texto fuera de la tabla");

    final String label;
    private final String instruction;
    WorkFormat(String label,String instruction){this.label=label;this.instruction=instruction;}

    static boolean applies(String request) {
        if(request==null||request.length()>2400)return false;
        String folded=java.text.Normalizer.normalize(request.toLowerCase(java.util.Locale.ROOT),
            java.text.Normalizer.Form.NFD).replaceAll("\\p{M}+","");
        return java.util.regex.Pattern.compile("\\b(?:lista|listado|inventario)\\s+(?:de\\s+)?material(?:es)?\\b")
            .matcher(folded).find();
    }

    String localGuidance() {
        if(this==NONE)return "";
        return "\nPreferencia local: solo si se pide preparar una lista de materiales, "
            +instruction+". Prima lo que se pida ahora. No inventes cantidades, unidades ni precios.\n";
    }
}
