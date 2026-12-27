"""Disposable synthetic real-model QA observer only; never alters inference or resource guards."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1]);p=root/'LocalEngine.java';raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='239686a95e91f404882624f5af49a1f48a1e4593f9a48f1f135561aa90441be8'
s=raw.decode();edits=[
('    String generateBundled(String prompt, InferenceResourcePolicy.TurnBudget turn, Consumer<Stage> progress) throws IOException {\n        turn.check();','    String generateBundled(String prompt, InferenceResourcePolicy.TurnBudget turn, Consumer<Stage> progress) throws IOException {\n        HeadlineRealTrace.enter(prompt);\n        turn.check();'),
('                answer = bundled.inferAssetQa(prompt, () -> {','                HeadlineRealTrace.assetDispatch();\n                answer = bundled.inferAssetQa(prompt, () -> {'),
('                answer = BundledGguf.infer(model, prompt, copyThreads, flag);','                HeadlineRealTrace.fileDispatch();\n                answer = BundledGguf.infer(model, prompt, copyThreads, flag);'),
('            resourceGuard.sampleAndStop();\n            checkCancelled();\n            turn.check();','            HeadlineRealTrace.returned();\n            resourceGuard.sampleAndStop();\n            checkCancelled();\n            turn.check();')]
for a,b in edits:
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b,1)
back=s
for a,b in reversed(edits):
 assert back.count(b)==1;back=back.replace(b,a,1)
assert back.encode()==raw
p.write_text(s)
q=root/'HeadlineRealTrace.java';assert not q.exists()
q.write_text('''package org.luna.autonoma;
// Disposable probe: observe true dispatches and returns, without replacing them.
final class HeadlineRealTrace {
    static volatile int entryCount, fileCalls, assetCalls, nativeReturns;
    static volatile String firstPrompt,lastPrompt;
    static synchronized void enter(String p){if(++entryCount==1)firstPrompt=p;lastPrompt=p;}
    static synchronized void fileDispatch(){fileCalls++;}
    static synchronized void assetDispatch(){assetCalls++;}
    static synchronized void returned(){nativeReturns++;}
}
''')
for f in (p,q):print('LUNA_REAL_HEADLINE_OBSERVER_COPY_ONLY',f.name,hashlib.sha256(f.read_bytes()).hexdigest())
