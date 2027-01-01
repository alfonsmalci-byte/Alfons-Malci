"""Actual offline public attestation in signed Android SDK35 lab, no Luna sign."""
from pathlib import Path
from dataclasses import replace
import hashlib,json,os,sys,tempfile,shutil,base64,subprocess
assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.platform=="android" and os.getuid()>=10000
here=Path(__file__).parent.resolve();sys.path.insert(0,str(here))
from verify_attestation import *
lab=here.parent.parent;gh=lab/'runtime/bin/gh-attest-held';artifact=here/'gh_2.94.0_linux_amd64.tar.gz';bundle=here/'bundle.json';root=here/'trusted_root.jsonl'
assert subprocess.check_output(['/system/bin/getprop','ro.kernel.qemu'],text=True).strip()=='1'
assert subprocess.check_output(['/system/bin/getprop','ro.build.version.sdk'],text=True).strip()=='35'
assert Path(sys.executable).resolve().parent==lab/'runtime/bin'
p=Policy('cli/cli','212613049','59704711','cac0ba166220017af1d299001b698e811077d5a6','refs/heads/trunk','cac0ba166220017af1d299001b698e811077d5a6','https://github.com/cli/cli/.github/workflows/deployment.yml@refs/heads/trunk',artifact.name,'a757f1ba6db18f4de8cbadb244843a5f89bc75b5e7c6fc127d2bd77fbd12ed62',20*1024*1024,'d2d8f81af80003d647d8dec5a6e8afd0f35f0be19d7286665837cc0745113818','b751601b8a079b8cbacff365715fa4f4dd769f90aed105cf517debc3903fcd91','1b93406fb9e5645fc08490c1d12779ff2d43f116561ba0e67723e0f819734607')
with tempfile.TemporaryDirectory(prefix='luna-public-attestation-qa.') as t:
 s=Path(t);print('NATIVE_REAL_OFFLINE_VERIFIER_PASS',json.dumps(verify(gh,artifact,bundle,root,s,p),sort_keys=True),flush=True)
 def held(fn,label):
  try:fn()
  except Held as e:print(label,str(e),flush=True)
  else:raise AssertionError(label+' accepted')
 held(lambda:verify(gh,artifact,bundle,root,s,replace(p,source_digest='0'*40)),'NATIVE_REAL_WRONG_SOURCE_COMMIT_HELD')
 held(lambda:verify(gh,artifact,bundle,root,s,replace(p,signer_identity=p.signer_identity.replace('deployment.yml','other.yml'))),'NATIVE_REAL_WRONG_SIGNER_WORKFLOW_HELD')
 held(lambda:verify(gh,artifact,bundle,root,s,replace(p,repo_id='99999999999')),'NATIVE_REAL_WRONG_SIGNED_REPO_ID_HELD')
 held(lambda:verify(gh,artifact,bundle,root,s,replace(p,owner_id='99999999999')),'NATIVE_REAL_WRONG_SIGNED_OWNER_ID_HELD')
 # Re-pin mutated sample deliberately to test actual cryptographic rejection,
 # not merely the independent pre-hash check.
 changed=s/artifact.name;shutil.copyfile(artifact,changed);changed.chmod(0o600)
 with changed.open('ab') as f:f.write(b'X')
 held(lambda:verify(gh,changed,bundle,root,s,replace(p,artifact_sha=hashlib.sha256(changed.read_bytes()).hexdigest())),'NATIVE_REAL_MUTATED_ARTIFACT_CRYPTO_HELD')
 v=json.loads(bundle.read_bytes());sig=v['dsseEnvelope']['signatures'][0];raw=base64.b64decode(sig['sig']);sig['sig']=base64.b64encode(bytes([raw[0]^1])+raw[1:]).decode()
 altered=s/'tampered-bundle.json';altered.write_text(json.dumps(v));altered.chmod(0o600)
 held(lambda:verify(gh,artifact,altered,root,s,replace(p,bundle_sha=hashlib.sha256(altered.read_bytes()).hexdigest())),'NATIVE_REAL_MUTATED_SIGNATURE_CRYPTO_HELD')
 held(lambda:verify(gh,artifact,bundle,root,s,replace(p,root_sha='0'*64)),'NATIVE_REAL_WRONG_TRUST_ROOT_PIN_HELD')
