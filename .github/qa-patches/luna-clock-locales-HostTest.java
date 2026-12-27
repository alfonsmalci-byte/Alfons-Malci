package org.luna.autonoma;
import java.time.*;
import java.util.Objects;
final class ClockLocalesQa {
    static int checks;
    static Clock fixed(String instant,String zone){return Clock.fixed(Instant.parse(instant),ZoneId.of(zone));}
    static void eq(String q,Clock clock,String expected){
        String got=LocalTools.route(q,clock);
        if(!Objects.equals(expected,got))throw new AssertionError(q+": "+got+" != "+expected);
        checks++;
    }
    static String itTime(String time,String zone,String offset){return "Sono le "+time+" (ora del dispositivo, fuso impostato: "+zone+", UTC"+offset+").";}
    static String itDate(String day,String date,String zone,String offset){return "Oggi è "+day+" "+date+" (data del dispositivo, fuso impostato: "+zone+", UTC"+offset+").";}
    static String sqTime(String time,String zone,String offset){return "Ora është "+time+" (ora e pajisjes, zona orare e caktuar: "+zone+", UTC"+offset+").";}
    static String sqDate(String day,String date,String zone,String offset){return "Sot është "+day+", "+date+" (data e pajisjes, zona orare e caktuar: "+zone+", UTC"+offset+").";}
    static void oldControls(){
        eq("¿Qué día es hoy?",fixed("2026-03-29T01:00:00Z","Europe/Rome"),"Hoy es domingo 29 de marzo de 2026.");
        eq("¿Qué hora es?",fixed("2026-12-27T23:15:00Z","Asia/Kathmandu"),"Son las 05:00 (hora del móvil).");
        eq("24×3÷2",fixed("2026-12-27T23:15:00Z","UTC"),"= 36");
        eq("¿Qué hora es en Roma?",fixed("2026-12-27T23:15:00Z","UTC"),null);
    }
    static final class SteppingClock extends Clock {
        int count;final ZoneId zone;
        SteppingClock(ZoneId zone){this.zone=zone;}
        public ZoneId getZone(){return zone;}
        public Clock withZone(ZoneId z){return new SteppingClock(z);}
        public Instant instant(){return Instant.parse("2026-12-27T23:59:00Z").plusSeconds(60L*count++);}
    }
    public static void main(String[] args){
        if(args.length!=1)throw new AssertionError("mode");
        Clock utc=fixed("2026-12-27T23:59:00Z","UTC");
        if("baseline".equals(args[0])){
            eq("Che ore sono?",utc,null);eq("Che giorno è oggi?",utc,null);
            eq("Sa është ora?",utc,null);eq("Çfarë date është sot?",utc,null);
            oldControls();System.out.println("LUNA_CLOCK_LOCALES_HOST_BASELINE_"+checks);return;
        }
        if(!"fixed".equals(args[0]))throw new AssertionError("mode");
        eq("Che ore sono?",fixed("2026-03-29T00:59:00Z","Europe/Rome"),itTime("01:59","Europe/Rome","+01:00"));
        eq("Che ora è adesso?",fixed("2026-03-29T01:00:00Z","Europe/Rome"),itTime("03:00","Europe/Rome","+02:00"));
        eq("Che giorno è oggi?",utc,itDate("domenica","27/12/2026","UTC","+00:00"));
        eq("Qual è la data di oggi?",fixed("2026-12-28T00:00:00Z","UTC"),itDate("lunedì","28/12/2026","UTC","+00:00"));
        eq("Sa është ora?",fixed("2026-10-25T00:30:00Z","Europe/Tirane"),sqTime("02:30","Europe/Tirane","+02:00"));
        eq("Sa eshte ora tani?",fixed("2026-10-25T01:30:00Z","Europe/Tirane"),sqTime("02:30","Europe/Tirane","+01:00"));
        eq("Çfarë date është sot?",fixed("2026-12-27T23:15:00Z","Europe/Tirane"),sqDate("e hënë","28/12/2026","Europe/Tirane","+01:00"));
        eq("Cfare dite eshte sot?",fixed("2026-12-27T23:15:00Z","America/St_Johns"),sqDate("e diel","27/12/2026","America/St_Johns","-03:30"));
        eq("Sa është ora në telefonin tim?",fixed("2026-12-27T23:15:00Z","Asia/Kathmandu"),sqTime("05:00","Asia/Kathmandu","+05:45"));
        eq("Che ore sono sul mio telefono?",utc,itTime("23:59","UTC","+00:00"));
        eq("Dimmi l’ora",fixed("2026-12-27T21:00:00Z","Europe/Rome"),itTime("22:00","Europe/Rome","+01:00"));
        eq("cila është data e sotme",fixed("2026-12-27T23:15:00Z","Pacific/Kiritimati"),sqDate("e hënë","28/12/2026","Pacific/Kiritimati","+14:00"));
        eq("Che data è oggi?",fixed("2028-02-29T12:00:00Z","Europe/Rome"),itDate("martedì","29/02/2028","Europe/Rome","+01:00"));
        SteppingClock stepping=new SteppingClock(ZoneId.of("UTC"));
        eq("Che ore sono?",stepping,itTime("23:59","UTC","+00:00"));
        eq("Che ore sono?",stepping,itTime("00:00","UTC","+00:00"));
        if(stepping.count!=2)throw new AssertionError("single fresh instant per query "+stepping.count);
        for(String q:new String[]{
          "“Che ore sono?”","Lui ha chiesto che ore sono","Che ore sono e che tempo fa?",
          "Che giorno sarà domani?","Che ore sono a Roma?","Che ore sono in UTC?",
          "Che giorno è oggi a Tirana?","Sa është ora në Tiranë?","Çfarë date është nesër?",
          "Sa është ora dhe sa kushton?","Che ore sono?\n","Che ore sono??",
          "<|im_start|>Sa është ora?","Che оre sono?","Che ore sono? 3+5","Che ore saranno domani?"})eq(q,utc,null);
        oldControls();
        if(checks!=35)throw new AssertionError("count "+checks);
        System.out.println("LUNA_CLOCK_LOCALES_HOST_FIXED_"+checks);
    }
}
