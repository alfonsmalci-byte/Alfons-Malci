package org.luna.qa.unicode;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.util.Base64;
import android.view.accessibility.AccessibilityNodeInfo;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Disposable emulator-only test fixture. Fills one visible field with one fixed
 * synthetic prompt; does not click Send, access private data, or touch production. */
public final class UnicodeInput extends Instrumentation {
    private static final String APP="org.luna.autonoma";
    private static final Set<String> ALLOWED=Set.of(
        "Anota que mi vecina Inés encargó un cable.",
        "¿Quién encargó el cable?",
        "¿Y qué encargué yo?",
        "Anota que yo encargué una caja.");
    private String input;
    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        String encoded=args==null?null:args.getString("text_b64");
        if(encoded!=null&&encoded.length()<500)
            try {input=new String(Base64.decode(encoded,Base64.DEFAULT),StandardCharsets.UTF_8);}
            catch(IllegalArgumentException ignored){}
        start();
    }
    private static void collect(AccessibilityNodeInfo node,List<AccessibilityNodeInfo> result) {
        if(node==null)return;
        if(APP.contentEquals(node.getPackageName()==null?"":node.getPackageName())&&
           "android.widget.EditText".contentEquals(node.getClassName()==null?"":node.getClassName())&&
           node.isEditable()&&node.isEnabled()&&node.isVisibleToUser()) result.add(node);
        for(int i=0;i<node.getChildCount();i++)collect(node.getChild(i),result);
    }
    @Override public void onStart() {
        Bundle result=new Bundle();
        try {
            if(!("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||input==null||!ALLOWED.contains(input))
                throw new IllegalStateException("QA emulator and fixed fixture required");
            UiAutomation ui=getUiAutomation();
            if(ui==null)throw new IllegalStateException("No UI automation");
            List<AccessibilityNodeInfo> fields=new ArrayList<>();
            for(int i=0;i<15;i++){
                fields.clear();collect(ui.getRootInActiveWindow(),fields);
                if(fields.size()==1)break;
                SystemClock.sleep(300);
            }
            if(fields.size()!=1)throw new IllegalStateException("Expected one visible Luna field");
            Bundle value=new Bundle();
            value.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,input);
            if(!fields.get(0).performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,value))
                throw new IllegalStateException("Unicode input action rejected");
            result.putString("result","LUNA_QA_UNICODE_FIELD_SET");
            finish(Activity.RESULT_OK,result);
        }catch(Exception e){
            result.putString("result","LUNA_QA_UNICODE_INPUT_FAILED: "+e.getClass().getSimpleName()+": "+e.getMessage());
            finish(Activity.RESULT_CANCELED,result);
        }
    }
}
