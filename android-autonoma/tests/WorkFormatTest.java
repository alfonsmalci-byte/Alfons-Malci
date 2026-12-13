package org.luna.autonoma;

import java.io.IOException;
import java.util.List;

public final class WorkFormatTest {
    public static void main(String[] args) throws Exception {
        String job="Prepara una lista de materiales: 4 metros de cuerda y 3 cajas.";
        String hint="tabla con las columnas material, cantidad y unidad";
        if(!WorkFormat.applies(job) || WorkFormat.applies("Resume el pedido.")) throw new AssertionError("scope");
        var result=LunaBrain.answerWithLocalConversation(job,List.of(),input->{
            if(!input.system().contains(hint) || input.userMessage().contains(hint))
                throw new AssertionError("local scope");
            return "QA local";
        },null,null,WorkFormat.TABLE);
        if(result.route!=LunaBrain.Route.LOCAL)throw new AssertionError("local route");
        var remote=LunaBrain.answerWithLocalConversation(job,List.of(),input->{throw new IOException("control");},
            text->{
                if(text.contains(hint)||text.contains("Preferencia local"))throw new AssertionError("external disclosure");
                return "QA remote";
            },null,WorkFormat.TABLE);
        if(remote.route!=LunaBrain.Route.FREE_EXTERNAL)throw new AssertionError("external route");
        if(LunaContext.inferenceInput("Resume el pedido.",List.of(),null,WorkFormat.TABLE).system().contains(hint))
            throw new AssertionError("unrelated task");
        String correction=LunaContext.inferenceInput(job,List.of(),null,WorkFormat.BULLETS).system();
        if(!correction.contains("viñetas")||correction.contains(hint))throw new AssertionError("stale hint");
        System.out.println("Work format routing tests passed (no model or external calls).");
    }
}
