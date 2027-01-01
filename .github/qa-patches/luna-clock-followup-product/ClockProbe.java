package org.luna.autonoma;
import java.time.*;
import java.util.*;
public class ClockProbe {
  static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
  public static void main(String[] args) {
    Clock c=Clock.fixed(Instant.parse("2026-12-31T23:15:00Z"),ZoneId.of("Europe/Rome"));
    boolean candidate=args[0].equals("candidate");
    String date="Hoy es viernes 1 de enero de 2027.";
    String time="Son las 00:15 (hora del móvil).";
    String[] dates={"Sabes que día es hoy?","¿Sabes qué día es hoy?","Y qué día es hoy?","¿Y sabes qué día es hoy?"};
    String[] times={"Y que hora es?","¿Y qué hora es?","Sabes qué hora es?","¿Y sabes qué hora es ahora?"};
    for(String q:dates)check(Objects.equals(LocalTools.route(q,c),candidate?date:null),"date "+q+" => "+LocalTools.route(q,c));
    for(String q:times)check(Objects.equals(LocalTools.route(q,c),candidate?time:null),"time "+q+" => "+LocalTools.route(q,c));
    for(String q:new String[]{"Sabes qué día es hoy en Albania?","Y qué hora es en Tirana?","Traduce: ¿sabes qué día es hoy?","\"Y qué hora es?\"","Y que\nhora es?","Sabes que día es hoy? y dime mi saldo","Y ¿que hora es? y 7+2","Y que hora es???"})
      check(LocalTools.route(q,c)==null,"not direct "+q);
    check(date.equals(LocalTools.route("¿Qué día es hoy?",c)),"existing date");
    check(time.equals(LocalTools.route("¿Qué hora es?",c)),"existing time");
    check(LocalTools.route("Che ore sono?",c).contains("00:15"),"Italian previous");
    check(LocalTools.route("Sa është ora?",c).contains("00:15"),"Albanian previous");
    check("= 87".equals(LocalTools.route("17+35×2",c)),"arithmetic previous");
    System.out.println(candidate?"P2_EXACT_NEW_CLOCK_PHRASES_AND_SCOPE_PASS":"P2_EXACT_BASELINE_EIGHT_CLOCK_PHRASES_MISS");
  }
}
