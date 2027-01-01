"""Host contract checks only; no real token, network or Telegram request."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import owner_queue_observe_held as q
def run(seq,guard=lambda:True,bot=71):
 calls=[]
 def transport(m,p):
  calls.append((m,p));assert p==q.ALLOWED[m]
  return seq[len(calls)-1]
 try:proof=q.observe(transport,bot,123,guard)
 except q.Held:return False,calls
 assert proof.bot==bot and proof.cursor==123 and proof.closed and proof.empty
 return True,calls
me={'id':71,'is_bot':True};empty={'url':'','pending_update_count':0}
ok,calls=run([me,empty,[],empty]);assert ok and [m for m,p in calls]==['getMe','getWebhookInfo','getUpdates','getWebhookInfo']
assert calls[2][1]=={'limit':1,'timeout':0} and 'offset' not in calls[2][1] and 'allowed_updates' not in calls[2][1]
for answers,num in [([{'id':72,'is_bot':True}],1),([me,{'url':'https://example.invalid','pending_update_count':0}],2),([me,{'url':'','pending_update_count':1}],2),([me,empty,[{'synthetic':'NOT_READ'}]],3),([me,empty,[],{'url':'','pending_update_count':1}],4),([me,{'url':'','pending_update_count':False}],2)]:
 ok,calls=run(answers);assert not ok and len(calls)==num
hits=[0]
def gate():
 hits[0]+=1;return hits[0]<4
ok,calls=run([me,empty,[],empty],gate);assert not ok and len(calls)==2
for raw in (b'{"ok":true,"ok":true,"result":[]}',b'{"ok":false,"result":[]}',b'{"ok":true,"result":NaN}'):
 try:q.read_reply(raw)
 except q.Held:pass
 else:raise AssertionError('malformed response accepted')
assert q.read_reply(b'{"ok":true,"result":[]}')==[]
print('OWNER_QUEUE_NO_OFFSET_NO_WEBHOOK_CHANGE_7_NEGATIVES_AND_PARSE_PASS')
