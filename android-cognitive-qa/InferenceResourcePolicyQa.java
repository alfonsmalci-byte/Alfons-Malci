package org.luna.autonoma;
import static org.luna.autonoma.InferenceResourcePolicy.*;
final class InferenceResourcePolicyQa {
    static int checks;
    static void same(Halt want,long elapsed,boolean thermal,boolean low,long free,long threshold,int pct,boolean chg){
        Halt actual=assess(elapsed,thermal,low,free,threshold,pct,chg);
        if(want!=actual)throw new AssertionError(want+" != "+actual);
        checks++;
    }
    public static void main(String[] ignored){
        same(null,0,false,false,1024*MIB,256*MIB,50,false);
        same(null,119999,false,false,384*MIB,256*MIB,50,false);
        same(Halt.TIME,120000,false,false,1024*MIB,256*MIB,50,false);
        same(Halt.THERMAL,2000,true,false,1024*MIB,256*MIB,50,false);
        same(Halt.RAM,3000,false,true,1024*MIB,256*MIB,50,false);
        same(Halt.RAM,3000,false,false,384*MIB-1,128*MIB,50,false);
        same(Halt.RAM,3000,false,false,512*MIB-1,384*MIB,50,false);
        same(null,3000,false,false,512*MIB,384*MIB,50,false);
        same(Halt.BATTERY,3000,false,false,512*MIB,256*MIB,8,false);
        same(null,3000,false,false,512*MIB,256*MIB,8,true);
        same(null,3000,false,false,512*MIB,256*MIB,Integer.MIN_VALUE,false);
        same(Halt.UNKNOWN,1000,false,false,-1,256*MIB,50,false);
        same(Halt.UNKNOWN,1000,false,false,1024*MIB,Long.MAX_VALUE,50,false);
        same(Halt.UNKNOWN,-1,false,false,1024*MIB,256*MIB,50,false);
        // Replay one safe-to-severe then healthy generation; policy has no global latch.
        same(null,1000,false,false,1024*MIB,256*MIB,50,false);
        same(Halt.THERMAL,2000,true,false,1024*MIB,256*MIB,50,false);
        same(null,1000,false,false,1024*MIB,256*MIB,50,false);
        System.out.println("LUNA_ACTIVE_RESOURCE_POLICY_"+checks+"_PASS");
    }
}
