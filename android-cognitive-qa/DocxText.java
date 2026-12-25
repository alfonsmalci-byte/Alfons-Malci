package org.luna.autonoma;

import java.io.*;
import java.util.*;
import java.util.zip.*;
import javax.xml.parsers.SAXParserFactory;
import org.xml.sax.*;
import org.xml.sax.ext.DefaultHandler2;

/** Bounded, read-only Word main-body extraction. Never expands archive files to disk,
 * follows relationships, runs macros, or interprets document instructions. */
final class DocxText {
    private static final int ZIP_LIMIT=4*1024*1024, TOTAL_LIMIT=8*1024*1024;
    private static final int XML_LIMIT=1024*1024, ENTRY_LIMIT=128, TEXT_LIMIT=6000;
    private static final String WORD="http://schemas.openxmlformats.org/wordprocessingml/2006/main";
    private static final String STRICT="http://purl.oclc.org/ooxml/wordprocessingml/main";
    static final class Result {
        final String text;
        final boolean clipped;
        Result(String text,boolean clipped){this.text=text;this.clipped=clipped;}
    }
    private static IOException invalid(){return new IOException("DOCX no compatible, dañado o fuera del límite local.");}
    private DocxText(){}
    static Result read(InputStream input) throws IOException {
        if(input==null)throw invalid();
        byte[] zip=input.readNBytes(ZIP_LIMIT+1);
        byte[] main=null;
        try {
            if(zip.length>ZIP_LIMIT)throw invalid();
            int declared=directoryCount(zip);
            Set<String> names=new HashSet<>();
            int total=0,count=0;
            boolean types=false;
            try(ZipInputStream stream=new ZipInputStream(new ByteArrayInputStream(zip))){
                byte[] buffer=new byte[8192];
                for(ZipEntry entry;(entry=stream.getNextEntry())!=null;){
                    String name=entry.getName();
                    if(++count>ENTRY_LIMIT||name.length()>256||name.startsWith("/")||
                        name.indexOf('\\')>=0||name.indexOf('\0')>=0||
                        Arrays.asList(name.split("/")).contains("..")||
                        !names.add(name.toLowerCase(Locale.ROOT))||
                        name.toLowerCase(Locale.ROOT).endsWith("vbaproject.bin"))throw invalid();
                    boolean document="word/document.xml".equals(name)&&!entry.isDirectory();
                    if("[Content_Types].xml".equals(name)&&!entry.isDirectory())types=true;
                    ByteArrayOutputStream body=document?new ByteArrayOutputStream():null;
                    for(int n;(n=stream.read(buffer))!=-1;){
                        if(n==0||n>TOTAL_LIMIT-total)throw invalid();
                        total+=n;
                        if(document){
                            if(n>XML_LIMIT-body.size())throw invalid();
                            body.write(buffer,0,n);
                        }
                    }
                    stream.closeEntry(); // reads fully and checks CRC before accepting
                    if(document)main=body.toByteArray();
                }
            }
            if(count!=declared||!types||main==null||main.length==0)throw invalid();
            return parse(main);
        }catch(IOException|RuntimeException ex){
            // Do not disclose untrusted filenames, contents or parser diagnostics.
            throw invalid();
        }finally{
            Arrays.fill(zip,(byte)0);
            if(main!=null)Arrays.fill(main,(byte)0);
        }
    }
    // A truncated local-entry stream is not a complete DOCX. Exclude ZIP64 and split archives.
    private static int directoryCount(byte[] b)throws IOException{
        for(int p=b.length-22;p>=Math.max(0,b.length-22-65535);p--){
            if(u32(b,p)!=0x06054b50L||p+22+u16(b,p+20)!=b.length)continue;
            int n=u16(b,p+10);
            long start=u32(b,p+16),size=u32(b,p+12);
            if(u16(b,p+4)!=0||u16(b,p+6)!=0||u16(b,p+8)!=n||n<1||n>ENTRY_LIMIT||
                start+size!=p||start<0||start+4>p||u32(b,(int)start)!=0x02014b50L)throw invalid();
            return n;
        }
        throw invalid();
    }
    private static int u16(byte[] b,int p){return (b[p]&255)|((b[p+1]&255)<<8);}
    private static long u32(byte[] b,int p){return (long)u16(b,p)|((long)u16(b,p+2)<<16);}

    private static Result parse(byte[] main)throws IOException{
        try{
            SAXParserFactory factory=SAXParserFactory.newInstance();
            factory.setNamespaceAware(true);
            XMLReader reader=factory.newSAXParser().getXMLReader();
            reader.setFeature("http://xml.org/sax/features/external-general-entities",false);
            reader.setFeature("http://xml.org/sax/features/external-parameter-entities",false);
            Body handler=new Body();
            reader.setProperty("http://xml.org/sax/properties/lexical-handler",handler);
            reader.setContentHandler(handler);reader.setErrorHandler(handler);reader.setEntityResolver(handler);
            reader.parse(new InputSource(new ByteArrayInputStream(main)));
            if(!handler.document||!handler.bodySeen||handler.text.toString().isBlank())throw invalid();
            String text=handler.text.toString();
            if(!text.isEmpty()&&Character.isHighSurrogate(text.charAt(text.length()-1)))
                text=text.substring(0,text.length()-1);
            return new Result(text.strip(),handler.clipped);
        }catch(Exception invalid){throw invalid();}
    }
    private static boolean word(String ns){return WORD.equals(ns)||STRICT.equals(ns);}
    private static final class Body extends DefaultHandler2 {
        int depth,events,body,paragraph,textDepth,skip;
        boolean document,bodySeen,clipped;
        final StringBuilder text=new StringBuilder();
        @Override public void startDTD(String n,String pub,String sys)throws SAXException{throw new SAXException("DTD prohibited");}
        @Override public InputSource resolveEntity(String pub,String sys)throws SAXException{throw new SAXException("External entity prohibited");}
        @Override public InputSource resolveEntity(String n,String pub,String base,String sys)throws SAXException{throw new SAXException("External entity prohibited");}
        @Override public void error(SAXParseException e)throws SAXException{throw e;}
        @Override public void fatalError(SAXParseException e)throws SAXException{throw e;}
        @Override public void startElement(String ns,String local,String q,Attributes a)throws SAXException{
            if(++depth>64||++events>80000||a.getLength()>128)throw new SAXException("XML limit");
            if(depth==1){if(!word(ns)||!"document".equals(local))throw new SAXException("Not a Word document");document=true;}
            if(depth==2&&word(ns)&&"body".equals(local)){
                if(bodySeen)throw new SAXException("Duplicate body");
                body=depth;bodySeen=true;
            }
            if(body==0||!word(ns))return;
            if(skip!=0)return;
            if("del".equals(local)||"moveFrom".equals(local)||"drawing".equals(local)||
               "pict".equals(local)||"object".equals(local)||"altChunk".equals(local)||
               "txbxContent".equals(local)){skip=depth;return;}
            if("p".equals(local)&&paragraph==0)paragraph=depth;
            if(paragraph==0)return;
            if("t".equals(local))textDepth=depth;
            if("tab".equals(local))append("\t");
            if("br".equals(local)||"cr".equals(local))append("\n");
        }
        @Override public void endElement(String ns,String local,String q){
            if(depth==skip)skip=0;
            if(depth==textDepth)textDepth=0;
            if(depth==paragraph){append("\n");paragraph=0;}
            if(depth==body)body=0;
            depth--;
        }
        @Override public void characters(char[] chars,int offset,int len){
            if(skip==0&&textDepth!=0){
                int n=Math.min(len,TEXT_LIMIT-text.length());
                if(n<len)clipped=true;
                if(n>0)text.append(chars,offset,n);
            }
        }
        void append(String s){
            int n=Math.min(s.length(),TEXT_LIMIT-text.length());
            if(n<s.length())clipped=true;
            if(n>0)text.append(s,0,n);
        }
    }
}
