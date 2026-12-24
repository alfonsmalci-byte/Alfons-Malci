"""QA-only retrieval of original, provenance-tagged user evidence.
Never returns an inferred fact, actor, date, permission or generated answer.
The caller must validate provenance on message ingestion, not trust text.
"""
import re,unicodedata
STOP=frozenset("que cual cuales quien quienes cuanto cuantos como donde cuando de del la el los las un una mi mis me tu te yo y a en por para es son al lo nos se ha han he hay puede puedes puedo sobre dije conte escribi sabes recuerdas recuerdo".split())
def terms(s):
    s="".join(c for c in unicodedata.normalize("NFKD",s.casefold()) if not unicodedata.combining(c))
    return {t for t in re.findall(r"\b\w+\b",s) if len(t)>2 and t not in STOP}

def selected(history,query,redact,limit=4):
    if not isinstance(query,str) or not query.strip() or len(query)>240 or type(limit) is not int or not 1<=limit<=4:
        return []
    q=terms(query)
    if not q:return []
    candidates=[]
    for i,row in enumerate(history):
        if not isinstance(row,dict) or row.get("role")!="user" or row.get("origin")!="owner_text":continue
        txt=row.get("content")
        if not isinstance(txt,str) or not txt.strip() or len(txt)>1800:continue
        # The origin tag is from the trusted ingestion channel; mixed
        # pasted material is still not evidence of its quoted claims.
        if ("\n" in txt or "\r" in txt or re.search(r'["“”«»`]|(?:^|\s)(?:bot|asistente|telegram|assistant|usuario)\s*:',txt,re.I)
                or txt.startswith(("[","/")) or redact(txt)!=txt
                or re.search(r"(?i)\b(?:contrase[nñ]a|password|pin|c[oó]digo de recuperaci[oó]n)\b\s*(?:es|:|=)\s*\S+",txt)):continue
        relevance=len(q&terms(txt))
        if relevance:
            candidates.append((relevance,i,txt))
    chosen=sorted(candidates,key=lambda x:(x[0],x[1]),reverse=True)[:limit]
    return [{"index":i,"role":"user","origin":"owner_text","quote":txt} for _,i,txt in sorted(chosen,key=lambda x:x[1])]
