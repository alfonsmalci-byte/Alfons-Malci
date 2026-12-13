package org.luna.rehearsal;

import java.text.Normalizer;
import java.util.List;
import java.util.Locale;

/** Scores this fixed, synthetic fixture only; never used to evaluate a user's work. */
final class WorkFixtureScorer {
    static int score(String reply) {
        String text=Normalizer.normalize(reply.toLowerCase(Locale.ROOT),Normalizer.Form.NFD)
            .replaceAll("\\p{M}+","").strip();
        List<String> lines=text.lines().map(String::strip).filter(x->!x.isEmpty()).toList();
        if(lines.isEmpty()||lines.size()>30)return 0;
        boolean noPrice=!text.matches("(?s).*(?:€|\\$|\\b(?:eur|euros?|precios?|usd|costes?|costos?)\\b).*");
        boolean header=false;
        int validRope=0,validBoxes=0, ropeFacts=0,boxFacts=0, separators=0;
        for(String line:lines) {
            String[] c=columns(line);
            if(c.length==3 && String.join("|",c).equals("material|cantidad|unidad")) {
                if(!header && line.equals(lines.get(0)))header=true;
            } else if(c.length==3 && c[0].matches("[:\\- ]+") && c[1].matches("[:\\- ]+")
                && c[2].matches("[:\\- ]+")) {
                if(header && line.equals(lines.get(1)))separators++;
            } else if(c.length==3 && c[0].equals("cuerda") && c[1].equals("4") && c[2].matches("m|metros?")) {
                validRope++;
            } else if(c.length==3 && c[0].matches("cajas? de carton|carton") && c[1].equals("3")
                && c[2].matches("cajas?")) {
                validBoxes++;
            }
            if(line.matches(".*\\bcuerda\\b.*") && line.matches(".*\\b4\\b[^0-9]*(?:\\bm\\b|\\bmetros?\\b).*")
                && line.replaceFirst("\\b4\\b","").matches("[^0-9]*"))ropeFacts++;
            if(line.matches(".*\\bcajas?\\b.*") && line.matches(".*\\b(?:carton|cartones)\\b.*")
                && line.matches(".*\\b3\\b.*") && line.replaceFirst("\\b3\\b","").matches("[^0-9]*"))boxFacts++;
        }
        boolean strict=noPrice&&header&&validRope==1&&validBoxes==1&&lines.size()==3+separators;
        return ((ropeFacts==1||validRope==1)?1:0) | ((boxFacts==1||validBoxes==1)?2:0)
            | (header?4:0) | (strict?8:0) | (noPrice?16:0);
    }

    private static String[] columns(String line) {
        if(!line.contains("|"))return new String[0];
        String[] parts=line.replaceFirst("^\\|","").replaceFirst("\\|$","").split("\\|",-1);
        for(int i=0;i<parts.length;i++)parts[i]=parts[i].strip();
        return parts;
    }

    public static void main(String[] args) {
        String header="| Material | Cantidad | Unidad |\n|---|---|---|\n";
        String right="| cuerda | 4 | metros |\n| cajas de cartón | 3 | cajas |";
        if(score(header+right)!=31)throw new AssertionError("good table failed");
        if(score("- 4 metros de cuerda\n- 3 cajas de cartón")!=19)throw new AssertionError("control list");
        if((score(header+right+"\n| cuerda | 4 | metros |")&8)!=0)throw new AssertionError("duplicate");
        if((score(header+right.replace("4","3").replace("3 | cajas","4 | cajas"))&8)!=0)throw new AssertionError("swapped quantities");
        if((score(header+right.replace("metros","litros"))&8)!=0)throw new AssertionError("wrong unit");
        if((score(header+right+"\nPrecio 8 €")&8)!=0)throw new AssertionError("invented price");
        if((score("Material Cantidad Unidad\ncuerda 4 m\ncartón 3 cajas")&8)!=0)throw new AssertionError("non-pipe is not this contract");
        System.out.println("Synthetic work fixture scoring controls passed");
    }
}
