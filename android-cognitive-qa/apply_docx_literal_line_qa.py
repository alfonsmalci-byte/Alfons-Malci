"""Add an ephemeral literal comparison to the exact previously verified DOCX preview."""
import hashlib
import pathlib
import shutil
root=pathlib.Path("android-autonoma/app/src/main/java/org/luna/autonoma")
qa=pathlib.Path("android-cognitive-qa")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(root/"MainActivity.java")=="b658229caa195c87fc929ba1fe2adbde7579d36d7bfae2a2d97160bc892bbbc0"
assert sha(root/"LocalMedia.java")=="231c7e853584c538bb264ad947cf121910d74f12f4c867d4441c344d7d30dd9a"
assert sha(root/"DocxText.java")=="56dbb2ee4e885dc9d4a3c6042cd38bc48affa06b390362366bdca35b4e141e6e"
assert not (root/"PreviewLineCheck.java").exists()
p=root/"MainActivity.java"
s=p.read_text()
def replace(before,after):
    global s
    assert s.count(before)==1,before
    s=s.replace(before,after,1)
replace("    private AlertDialog localReadPreview;","    private AlertDialog localReadPreview;\n    private AlertDialog localLineCheck;")
replace('''            localReadPreview=new AlertDialog.Builder(this).setTitle("Lectura local sin chat")
                .setMessage(summary+read.text).setPositiveButton("Cerrar",null).create();
''','''            AlertDialog.Builder preview=new AlertDialog.Builder(this).setTitle("Lectura local sin chat")
                .setMessage(summary+read.text).setPositiveButton("Cerrar",null);
            if(request==VIEW_DOCX)preview.setNeutralButton("Contrastar línea",null);
            localReadPreview=preview.create();
''')
replace('''            localReadPreview.show();
        });
    }

    private void closeLocalPreview(){
        if(localReadPreview!=null){localReadPreview.dismiss();localReadPreview=null;}
    }
''','''            localReadPreview.show();
            if(request==VIEW_DOCX)localReadPreview.getButton(AlertDialog.BUTTON_NEUTRAL)
                .setOnClickListener(v->openLocalLineCheck(read,generation));
        });
    }

    // Only the owner deliberately opens this tool after reading the extraction.
    // It never invokes a model, mutates chat/draft, or sends document text to the input method.
    private void openLocalLineCheck(LocalMedia.ReadResult read,long generation){
        if(!restoreForeground||generation!=localPreviewGeneration||isFinishing()||isDestroyed()||
            localReadPreview==null||!localReadPreview.isShowing()||localLineCheck!=null)return;
        LinearLayout form=new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        int pad=Math.round(20*getResources().getDisplayMetrics().density);
        form.setPadding(pad,pad/2,pad,pad/2);
        TextView instructions=new TextView(this);
        instructions.setText("Escribe tú una línea que hayas revisado en el extracto. Compara literalmente mayúsculas, tildes y espacios. No es una comprobación de significado o veracidad. El teclado puede procesar lo que escribas.");
        form.addView(instructions);
        EditText query=new EditText(this);
        query.setHint("Línea exacta (máximo 240 caracteres)");
        query.setSingleLine(true);
        query.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        query.setImeOptions(android.view.inputmethod.EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        // Keep two overflow code-units: LengthFilter may drop a high surrogate at its cut.
        query.setFilters(new InputFilter[]{new InputFilter.LengthFilter(PreviewLineCheck.MAX_QUERY+2)});
        query.setSaveEnabled(false);
        query.setFreezesText(false);
        query.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        form.addView(query);
        TextView answer=new TextView(this);
        answer.setSaveEnabled(false);
        form.addView(answer);
        AlertDialog child=new AlertDialog.Builder(this).setTitle("Contraste literal local")
            .setView(form).setNegativeButton("Volver",null).setPositiveButton("Comprobar línea",null).create();
        android.view.Window protectedWindow=child.getWindow();
        if(protectedWindow==null)return;
        protectedWindow.addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        protectedWindow.setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN|
            android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
        localLineCheck=child;
        child.setOnDismissListener(d->{
            query.setText("");
            answer.setText("");
            if(localLineCheck==child)localLineCheck=null;
        });
        child.show();
        child.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            if(!restoreForeground||generation!=localPreviewGeneration||localLineCheck!=child||
                localReadPreview==null||!localReadPreview.isShowing()){
                child.dismiss();return;
            }
            String result=PreviewLineCheck.compare(read.text,read.clipped,query.getText().toString());
            answer.setText(result);
            // Do not keep a typed copy of the query even while showing the result.
            query.setText("");
            android.view.inputmethod.InputMethodManager ime=getSystemService(android.view.inputmethod.InputMethodManager.class);
            if(ime!=null)ime.hideSoftInputFromWindow(query.getWindowToken(),0);
            query.clearFocus();
        });
    }

    private void closeLocalPreview(){
        if(localLineCheck!=null){localLineCheck.dismiss();localLineCheck=null;}
        if(localReadPreview!=null){localReadPreview.dismiss();localReadPreview=null;}
    }
''')
p.write_text(s)
shutil.copyfile(qa/"PreviewLineCheck.java",root/"PreviewLineCheck.java")
print("LUNA_PREVIEW_LINE_EXACT_SOURCE_APPLIED",sha(p))
