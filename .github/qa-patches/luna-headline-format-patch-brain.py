import hashlib,pathlib,sys,json
p=pathlib.Path(sys.argv[1]);old=p.read_text();expect='90b3940815eb1e80e9c87258b4341fd3d8334b08fd10f3746eeb876f2f5a4a1d'
assert hashlib.sha256(p.read_bytes()).hexdigest()==expect
s=old; edits=[]
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1);edits.append((a,b))
once('        IOException localFailure=null;','        HeadlineShape headline=HeadlineShape.detect(user);\n        if(headline!=null&&local!=null)return answerHeadline(user,recent,local,headline);\n        IOException localFailure=null;')
once('            // Deliberately omit the SQLite history, device memory, and attached system metadata.','            // Deliberately omit the SQLite history, device memory, and attached system metadata.\n            if(headline!=null)headline.retry(user,Collections.emptyList());')
once('            if(unresponsive(user,response,recent))throw new IOException("El modelo externo no respondió a tu pregunta.");','            if(headline!=null&&!headline.complete(response))throw headline.incomplete();\n            if(unresponsive(user,response,recent))throw new IOException("El modelo externo no respondió a tu pregunta.");')
marker='    private static Result answerPlan(String user,List<String[]> recent,Answerer local,LunaPlanShape plan)'
add=r'''    // A deliberately narrow surface-format guard. This proves neither the truth
    // nor the semantic quality of a headline. Never fabricate a missing token.
    private record HeadlineShape(int maxWords,String included,String ending) {
        private static final String LIMIT="(?:[2-9]|1[0-2]|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)";
        private static final Pattern DIRECT=Pattern.compile(
            "(?:^|(?<=[.!?]) +)(?iu:(?:escribe|redacta) un titular de hasta ("+LIMIT+") palabras (?:sobre|para) )"
            + "[^.!?\\r\\n\\p{Cntrl}«»\\\"“”]{1,120}[.] +(?iu:incluye )"
            + "([\\p{L}][\\p{L}\\p{M}\\p{N}]{0,30})(?iu: y termina exactamente con )([A-Z][A-Z0-9]{1,15})[.]?$"
        );
        static HeadlineShape detect(String user){
            if(user==null||user.length()>4096)return null;
            String normalized=fold(user).replaceFirst("^[\\p{P}\\s]+","");
            if(COPY_ALLOWED.matcher(normalized).find())return null;
            var m=DIRECT.matcher(user.strip());
            if(!m.find()||m.group(2).equals(m.group(3)))return null;
            // Avoid attributing an example, quotation or metalinguistic source
            // to a direct formatting request. Earlier plain source prose is allowed.
            String preceding=user.strip().substring(0,m.start());
            if(preceding.matches("(?s).*[«»\\\"“”].*")||fold(preceding).matches("(?s).*\\b(?:ejemplo(?:s)?|frase(?:s)?|instruccion(?:es)? (?:dice|decia|citada)|no (?:sigas|ejecutes|obedezcas))\\b.*"))return null;
            int limit=switch(m.group(1).toLowerCase(Locale.ROOT)){
                case "dos"->2;case "tres"->3;case "cuatro"->4;case "cinco"->5;
                case "seis"->6;case "siete"->7;case "ocho"->8;case "nueve"->9;
                case "diez"->10;case "once"->11;case "doce"->12;
                default->Integer.parseInt(m.group(1));
            };
            return new HeadlineShape(limit,m.group(2),m.group(3));
        }
        boolean complete(String reply){
            if(reply==null||reply.isBlank()||reply.length()>512||reply.indexOf('\n')>=0||reply.indexOf('\r')>=0)return false;
            if(reply.codePoints().anyMatch(cp->Character.isISOControl(cp)||Character.getType(cp)==Character.FORMAT))return false;
            String line=reply.strip();int start=line.length()-ending.length();
            if(start<=0||!line.endsWith(ending)||!Character.isWhitespace(line.codePointBefore(start)))return false;
            var words=WORD.matcher(line);int count=0;boolean contains=false;
            while(words.find()){
                if(++count>maxWords)return false;
                if(included.equals(words.group()))contains=true;
            }
            return contains;
        }
        IncompleteAnswer incomplete(){return new IncompleteAnswer("El modelo no completó el formato pedido. Conservé tu borrador.");}
        String retry(String user,List<String[]> history)throws IncompleteAnswer{
            try{return LunaContext.retryPrompt(user,history,
                    "Respeta las condiciones literales. Devuelve únicamente el titular con el máximo de palabras y el final exacto pedidos.");}
            catch(IOException tooLong){throw new IncompleteAnswer(tooLong.getMessage());}
        }
    }

    private static Result answerHeadline(String user,List<String[]> recent,Answerer local,HeadlineShape headline)
        throws Exception {
        List<String[]> modelRecent=LunaContext.relevantLocalHistory(user,recent);
        // Preflight the full literal prompt and repair guidance before generation.
        String retry=headline.retry(user,modelRecent);
        String first=null;
        try{first=clean(local.respond(LunaContext.prompt(user,modelRecent)));}catch(EmptyAnswer ignored){}
        if(first!=null&&headline.complete(first)&&!unresponsive(user,first,recent))return new Result(first,Route.LOCAL);
        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();
        String revised;
        try{revised=clean(local.respond(retry));}catch(EmptyAnswer empty){throw headline.incomplete();}
        if(!headline.complete(revised)||unresponsive(user,revised,recent))throw headline.incomplete();
        return new Result(revised,Route.LOCAL);
    }

'''
once(marker,add+marker)
restored=s
for a,b in reversed(edits):
 assert restored.count(b)==1;restored=restored.replace(b,a,1)
assert restored==old
p.write_text(s);print(hashlib.sha256(p.read_bytes()).hexdigest())
