package org.luna.autonoma;
import java.io.*;
import java.util.*;
import java.util.zip.*;
import java.nio.charset.StandardCharsets;

public final class DocxTextQa {
    private static final String NS="http://schemas.openxmlformats.org/wordprocessingml/2006/main";
    private static String doc(String body){return "<?xml version=\"1.0\" encoding=\"UTF-8\"?><w:document xmlns:w=\""+NS+"\"><w:body>"+body+"</w:body></w:document>";}
    private static String p(String t){return "<w:p><w:r><w:t>"+t+"</w:t></w:r></w:p>";}
    private static byte[] zip(String xml,String name,byte[] extra)throws IOException{
        ByteArrayOutputStream data=new ByteArrayOutputStream();
        try(ZipOutputStream z=new ZipOutputStream(data)){
            put(z,"[Content_Types].xml","<Types/>".getBytes(StandardCharsets.UTF_8));
            put(z,"word/document.xml",xml.getBytes(StandardCharsets.UTF_8));
            if(name!=null)put(z,name,extra);
        }
        return data.toByteArray();
    }
    private static void put(ZipOutputStream z,String n,byte[] b)throws IOException{
        z.putNextEntry(new ZipEntry(n));z.write(b);z.closeEntry();
    }
    private static DocxText.Result read(byte[] b)throws IOException{return DocxText.read(new ByteArrayInputStream(b));}
    private static void check(boolean b){if(!b)throw new AssertionError();}
    private static void reject(byte[] b)throws IOException{
        try{read(b);throw new AssertionError("Invalid input accepted");}catch(IOException expected){}
    }
    public static void main(String[] args)throws Exception{
        byte[] normal=zip(doc(p("Precio 47 € &amp; té")+p("Segunda línea")+ "<w:tbl><w:tr><w:tc>"+p("Celda 5")+"</w:tc></w:tr></w:tbl>"),null,null);
        var n=read(normal);
        check(n.text.equals("Precio 47 € & té\nSegunda línea\nCelda 5")&&!n.clipped);
        check(read(zip(doc(p("Visible")+"<w:p><w:del><w:r><w:t>ELIMINADO</w:t></w:r></w:del><w:r><w:instrText>CAMPO</w:instrText><w:t>Texto</w:t><w:tab/><w:t>Dos</w:t><w:br/><w:t>Tres</w:t></w:r></w:p>"),null,null)).text.equals("Visible\nTexto\tDos\nTres"));
        var clipped=read(zip(doc(p("a".repeat(5999)+"🌙final")),null,null));
        check(clipped.clipped&&clipped.text.length()==5999&&!clipped.text.contains("final"));
        reject(Arrays.copyOf(normal,normal.length-22));
        reject(zip("<doc>"+p("stuff")+"</doc>",null,null));
        reject(zip(doc(p("")),null,null));
        reject(zip(doc(p("private")),"word/../evil",new byte[4]));
        reject(zip(doc(p("private")),"WORD/DOCUMENT.XML",new byte[4]));
        reject(zip(doc(p("private")),"word/vbaProject.bin",new byte[4]));
        reject(zip(doc(p("private")),"word/media/huge",new byte[8*1024*1024]));
        reject(zip(doc(p("x".repeat(1024*1024))),null,null));
        reject(zip(doc(p("ok")).replace("?><w:document","?><!DOCTYPE w:document [<!ENTITY x SYSTEM 'file:///nonexistent-luna-private'>]><w:document").replace("ok","&x;"),null,null));
        reject(zip(doc(p("ok")).replace("?><w:document","?><!DOCTYPE w:document [<!ENTITY x 'EXPANDED'>]><w:document").replace("ok","&x;"),null,null));
        reject(new byte[4*1024*1024+1]);
        reject(zip(doc("<w:foo>".repeat(65)+p("deep")+"</w:foo>".repeat(65)),null,null));
        System.out.println("LUNA_DOCX_HOST_15_PASS");
        if(args.length==1){
            try(InputStream in=new FileInputStream(args[0])){
                var real=DocxText.read(in);
                check(real.text.equals("LUNA DOCX QA PRECIO 47 EUR\nLínea de prueba\nCelda 5")&&!real.clipped);
                System.out.println("LUNA_DOCX_REAL_WRITER_FILE_PASS");
            }
        }
    }
}
