package org.luna.autonoma;
import java.io.IOException;
/** Disposable QA callback only. No weights, model invocation or provider. */
final class ShortEchoQaTrace {
    static String mode="forbidden",first,last,responseFirst,responseSecond;
    static int calls=0;
    static LunaBrain.Answerer answerer(){return input->{
        if(calls++==0)first=input;
        last=input;
        if(mode.equals("fail"))throw new IOException("QA controlled callback stopped before any inference.");
        if(!mode.equals("reply"))throw new AssertionError("unexpected QA model callback "+mode);
        String response=calls==1?responseFirst:calls==2?responseSecond:null;
        if(response==null)throw new AssertionError("unexpected additional QA callback");
        return response;
    };}
}
