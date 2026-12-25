"""Apply private DOCX preview only to the exact previously tested preview source."""
import hashlib, pathlib, shutil

root=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma")
qa=pathlib.Path("android-cognitive-qa")
expected={"MainActivity.java":"8aff2d07c484d58b42baeac82035687d21e8a8b704ddcba921f6b8be25f83d46",
          "LocalMedia.java":"d3eedfaad06ce37f3b341c4a59bba9a246f4131b25f3ddb9a7f14c3384573779"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,hashval in expected.items():assert sha(root/name)==hashval,name
assert sha(qa/"DocxText.java")=="56dbb2ee4e885dc9d4a3c6042cd38bc48affa06b390362366bdca35b4e141e6e"
assert not (root/"DocxText.java").exists()
def apply(p,replacements):
    s=p.read_text()
    for before,after in replacements:
        assert s.count(before)==1,(p,before)
        s=s.replace(before,after,1)
    p.write_text(s)
    print(p,sha(p))
apply(root/"MainActivity.java",[
("VIEW_IMAGE=20;","VIEW_IMAGE=20, VIEW_DOCX=21;"),
('new String[]{"Ver TXT local", "Ver PDF con texto local", "Ver texto de imagen local"}','new String[]{"Ver TXT local", "Ver PDF con texto local", "Ver texto de imagen local", "Ver Word DOCX local"}'),
('if(which==2)pick(VIEW_IMAGE,"image/*",false);','''if(which==2)pick(VIEW_IMAGE,"image/*",false);
                if(which==3)pick(VIEW_DOCX,"application/vnd.openxmlformats-officedocument.wordprocessingml.document",false);'''),
('request==VIEW_PDF?LocalMedia.readPdf(getApplicationContext(),uri):\n                        LocalMedia.readImage(getApplicationContext(),uri)','request==VIEW_PDF?LocalMedia.readPdf(getApplicationContext(),uri):\n                    request==VIEW_DOCX?LocalMedia.readDocx(getApplicationContext(),uri):\n                        LocalMedia.readImage(getApplicationContext(),uri)'),
('String kind=request==VIEW_TXT?"TXT local":request==VIEW_PDF?"PDF con texto local":"OCR local de imagen";','String kind=request==VIEW_TXT?"TXT local":request==VIEW_PDF?"PDF con texto local":request==VIEW_DOCX?"Word DOCX local":"OCR local de imagen";'),
('"\\nSin modelo ni cambios en el chat o borrador.\\nEl texto se muestra solo aquí y puede contener errores de extracción.\\n\\n";','"\\nSin modelo ni cambios en el chat o borrador.\\nEl texto se muestra solo aquí y puede contener errores de extracción.\\n"+\n                (request==VIEW_DOCX?"Texto extraído del cuerpo principal. Puede incluir texto oculto por el formato. No es una vista de Word ni reproduce diseño, imágenes, encabezados, pies o todas las revisiones.\\n":"")+"\\n";'),
("if(request==VIEW_TXT||request==VIEW_PDF||request==VIEW_IMAGE){readLocalPreview(request,uri);}","if(request==VIEW_TXT||request==VIEW_PDF||request==VIEW_IMAGE||request==VIEW_DOCX){readLocalPreview(request,uri);}")
])
apply(root/"LocalMedia.java",[
("    private LocalMedia() {}","""    private LocalMedia() {}

    /** DOCX preview only; no file copy, model or persistent state. */
    static ReadResult readDocx(Context context, Uri uri) throws IOException {
        ensureWorker();
        if(uri==null||!ContentResolver.SCHEME_CONTENT.equals(uri.getScheme()))
            throw new IOException("Android no entregó un documento local compatible.");
        try(InputStream in=context.getContentResolver().openInputStream(uri)){
            DocxText.Result result=DocxText.read(in);
            return new ReadResult(result.text,result.clipped);
        }catch(IOException|RuntimeException invalid){
            throw new IOException("DOCX no compatible, dañado o fuera del límite local.");
        }
    }
""")
])
shutil.copyfile(qa/"DocxText.java",root/"DocxText.java")
print("LUNA_DOCX_EXACT_SOURCE_APPLIED")
