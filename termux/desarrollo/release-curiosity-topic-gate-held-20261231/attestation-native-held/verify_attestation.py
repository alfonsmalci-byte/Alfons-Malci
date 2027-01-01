"""Held read-only attestation admission. No sign, publish, network or install.

Trust pins must come from an independent approved release authority and an
official signed gh package. A GitHub OIDC attestation is provenance for a
specific workflow/commit, not an Android certificate or independent human
publisher signature. This function does not provision any production trust.
"""
from pathlib import Path
from dataclasses import dataclass
import hashlib,json,os,re,stat,subprocess,sys
class Held(ValueError):pass
def require(ok,detail):
 if not ok:raise Held(detail)
def hexn(s,n):return type(s) is str and re.fullmatch('[a-f0-9]{'+str(n)+'}',s) is not None
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(values):
 d={}
 for k,v in values:
  require(k not in d,'duplicate verification field');d[k]=v
 return d
def stamp(st):return st.st_dev,st.st_ino,st.st_uid,st.st_gid,st.st_mode,st.st_nlink,st.st_size,st.st_mtime_ns,st.st_ctime_ns
def file(path,limit,expected,*,executable=False):
 path=Path(path);require(path.is_absolute() and path.resolve(strict=True)==path and hexn(expected,64),'input scope')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and not st.st_mode&0o022 and st.st_nlink==1 and 0<st.st_size<=limit,'input mode or bound')
  if executable:require(bool(st.st_mode&stat.S_IXUSR),'verifier not executable')
  with os.fdopen(fd,'rb',closefd=False) as f:d=hashlib.file_digest(f,'sha256').hexdigest()
  require(d==expected and stamp(st)==stamp(os.fstat(fd))==stamp(path.lstat()),'input pin changed')
  return stamp(st)
 finally:os.close(fd)
@dataclass(frozen=True)
class Policy:
 repo:str;repo_id:str;owner_id:str;source_digest:str;source_ref:str;signer_digest:str;signer_identity:str
 artifact_name:str;artifact_sha:str;artifact_limit:int;bundle_sha:str;root_sha:str;gh_sha:str
def policy(p):
 require(type(p) is Policy and re.fullmatch('[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',p.repo) and all(re.fullmatch('[1-9][0-9]{0,20}',v) for v in (p.repo_id,p.owner_id)),'repository authority')
 require(hexn(p.source_digest,40) and hexn(p.signer_digest,40) and p.source_ref.startswith(('refs/heads/','refs/tags/')) and re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml@refs/(?:heads|tags)/[A-Za-z0-9_./-]+',p.signer_identity),'workflow authority')
 require(re.fullmatch('[A-Za-z0-9_.-]{1,160}',p.artifact_name) is not None and type(p.artifact_limit) is int and 0<p.artifact_limit<=600*1024*1024 and all(hexn(h,64) for h in (p.artifact_sha,p.bundle_sha,p.root_sha,p.gh_sha)),'artifact authority')
def verify(gh,artifact,bundle,root,scratch,p):
 policy(p);gh,artifact,bundle,root,scratch=map(Path,(gh,artifact,bundle,root,scratch))
 require(artifact.name==p.artifact_name and scratch.is_absolute() and scratch.resolve(strict=True)==scratch,'artifact/scratch scope')
 st=scratch.lstat();require(stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==0o700,'scratch not private')
 inputs=((gh,100*1024*1024,p.gh_sha,True),(artifact,p.artifact_limit,p.artifact_sha,False),(bundle,1024*1024,p.bundle_sha,False),(root,1024*1024,p.root_sha,False))
 before=tuple(file(q,lim,h,executable=x) for q,lim,h,x in inputs)
 env={'HOME':str(scratch),'XDG_CONFIG_HOME':str(scratch),'TMPDIR':str(scratch),'PATH':str(gh.parent)+':/system/bin' if sys.platform=='android' else '/usr/bin:/bin','LANG':'C.UTF-8','GH_PROMPT_DISABLED':'1'}
 cmd=[str(gh),'attestation','verify',str(artifact),'--repo',p.repo,'--bundle',str(bundle),'--custom-trusted-root',str(root),'--cert-identity',p.signer_identity,'--cert-oidc-issuer','https://token.actions.githubusercontent.com','--source-ref',p.source_ref,'--source-digest',p.source_digest,'--signer-digest',p.signer_digest,'--deny-self-hosted-runners','--predicate-type','https://slsa.dev/provenance/v1','--format','json']
 r=subprocess.run(cmd,cwd=scratch,env=env,capture_output=True,timeout=60)
 require(r.returncode==0 and 0<len(r.stdout)<=2*1024*1024,'cryptographic verification rejected')
 results=json.loads(r.stdout,object_pairs_hook=pairs);require(type(results) is list and len(results)==1,'attestation multiplicity')
 v=results[0]['verificationResult'];c=v['signature']['certificate'];s=v['statement']
 expected={'issuer':'https://token.actions.githubusercontent.com','subjectAlternativeName':p.signer_identity,'buildSignerURI':p.signer_identity,'buildSignerDigest':p.signer_digest,'sourceRepositoryURI':'https://github.com/'+p.repo,'sourceRepositoryIdentifier':p.repo_id,'sourceRepositoryOwnerIdentifier':p.owner_id,'sourceRepositoryDigest':p.source_digest,'sourceRepositoryRef':p.source_ref,'sourceRepositoryVisibilityAtSigning':'public','runnerEnvironment':'github-hosted'}
 require(all(c.get(k)==x for k,x in expected.items()),'signed certificate policy differs')
 # The certificate and verified timestamps are trustworthy; do not make a
 # security decision from user-controlled build predicate fields.
 require(isinstance(v['verifiedTimestamps'],list) and len(v['verifiedTimestamps'])>0 and s['predicateType']=='https://slsa.dev/provenance/v1','signed timestamp or predicate type')
 matches=[x for x in s['subject'] if x.get('name')==p.artifact_name]
 require(len(matches)==1 and matches[0].get('digest',{}).get('sha256')==p.artifact_sha,'signed subject differs')
 require(before==tuple(file(q,lim,h,executable=x) for q,lim,h,x in inputs),'input changed after verification')
 return {'status':'VERIFIED_PUBLIC_ATTESTATION','repo_id':p.repo_id,'commit':p.source_digest,'artifact_sha':p.artifact_sha,'timestamps':len(v['verifiedTimestamps'])}
