"""HELD read-only product import policy over a known updated root plus opaque metadata.
No real service, no gate opening, no authorization to execute unknown entries.
This policy can validate the existing VerifiedFinder, not the production Worker
or maintenance policy (which still bind the exact legacy ManagedPolicy type).
"""
from pathlib import Path
import adaptive_lifecycle_seal_qa as g
import adaptive_managed_maintenance_qa as mp
import owner_opaque_source_transaction_held as src
class Held(ValueError):pass
def require(ok,s):
 if not ok:raise Held(s)
class Policy:
 def __init__(self,layout,gate,fd,token,key,keypin):
  self.root=layout.root;self._args=(layout,gate,fd,token,key,keypin);self._receipt=src.inspect(*self._args)
  r,c,states,oldseals,newseal=self._receipt;require(all(s=='new' for s in states.values()) and all(s in ('vault','absent') for s in oldseals.values()) and newseal=='live','known source phase')
  self.managed=dict(r['new']);self.preserved={n:h for n,h in c['live']['known'].items() if n not in r['old']};self.opaque=tuple(c['live']['opaque']);self.modules={Path(n).stem:n for n in self.managed if n.endswith('.py')};self.extra_modules={Path(n).stem for n in tuple(self.preserved)+self.opaque if n.endswith('.py')};self.modes={n:r['new_seal']['files'][n]['mode'] for n in self.managed}
  require(not set(self.modules)&self.extra_modules,'opaque import collision');mp.verify_roles(self)
 def ready(self):
  q=src.inspect(*self._args);require(q==self._receipt,'opaque known runtime closure');return True
 def read_managed(self,source,n):
  require(Path(source)==self.root and n in self.managed,'not managed; no read')
  with g.directory(source) as fd:raw,mode,_=g.read_at(fd,n,g.MAX_FILE)
  require(g.sha(raw)==self.managed[n] and mode==self.modes[n],'managed bytes changed');return raw,mode
