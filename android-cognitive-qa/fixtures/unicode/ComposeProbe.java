package org.luna.qainput;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;

/** Fixed synthetic input only; this APK is never packaged with Luna. */
public final class ComposeProbe extends Instrumentation {
    private static final String APP = "org.luna.autonoma";
    private String value;

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        String fixture = args == null ? "" : args.getString("fixture", "");
        value = switch (fixture) {
            case "precedence" -> "17+35×2";
            case "colloquial_precedence" -> "¿Quando hase: 17+35×2?";
            case "colloquial_division" -> "¿Puedes decirme quanto hase 10×4÷2?";
            case "root" -> "√9";
            case "root_decimal" -> "√999998000001,000062";
            case "luna" -> "¿Cómo te llamas?";
            case "owner" -> "¿Y yo cómo me llamo?";
            case "profile_overview" -> "¿Qué sabes de mí?";
            case "profile_overview_variant" -> "y que más sabes de my?";
            default -> null;
        };
        start();
    }

    private static AccessibilityNodeInfo findCompose(AccessibilityNodeInfo node) {
        if (node == null || !APP.equals(String.valueOf(node.getPackageName()))) return null;
        if (node.isEditable() && "android.widget.EditText".equals(String.valueOf(node.getClassName()))) {
            return node;
        }
        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo found = findCompose(node.getChild(i));
            if (found != null) return found;
        }
        return null;
    }

    @Override public void onStart() {
        Bundle result = new Bundle();
        if (value != null) {
            UiAutomation automation = getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES);
            if (automation != null) {
                for (int attempt = 0; attempt < 20; attempt++) {
                    AccessibilityNodeInfo editor = findCompose(automation.getRootInActiveWindow());
                    if (editor != null) {
                        Bundle input = new Bundle();
                        input.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, value);
                        if (editor.performAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SET_TEXT.getId(), input)) {
                            result.putString("stream", "LUNA_FIXED_UNICODE_INPUT_OK");
                            finish(Activity.RESULT_OK, result);
                            return;
                        }
                    }
                    SystemClock.sleep(200);
                }
            }
        }
        result.putString("stream", "LUNA_FIXED_UNICODE_INPUT_FAILED");
        finish(Activity.RESULT_CANCELED, result);
    }
}
