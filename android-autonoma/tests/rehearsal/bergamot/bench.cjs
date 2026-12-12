'use strict';
const fs = require('node:fs'), vm = require('node:vm'), crypto = require('node:crypto');
const lock = JSON.parse(fs.readFileSync('assets-lock.json','utf8'));
const digest = data => crypto.createHash('sha256').update(data).digest('hex');
const wasmBinary = fs.readFileSync('engine.wasm');
if (digest(wasmBinary) !== 'a3a89d9ad0a4ed8f27bf3e403701b23f5709816f6376438503f2fa5b0182c2dc') throw Error('engine SHA mismatch');
let networkAttempts = 0;
const block = () => { networkAttempts++; throw Error('network refused in inference'); };
const sandbox = vm.createContext({ TextDecoder, TextEncoder, URL, Uint8Array, ArrayBuffer, WebAssembly,
  console, performance, setTimeout, clearTimeout, fetch:block, XMLHttpRequest:block, WebSocket:block });
const source=fs.readFileSync('glue3.js','utf8');
if (!source.includes('v0.6.0+1de4a085d')) throw Error('mismatched bindings');
vm.runInContext(source,sandbox,{filename:'mozilla-glue.js'});
(async () => {
  const started=performance.now();
  const b = await new Promise((resolve,reject) => {
    const instance=sandbox.loadBergamot({wasmBinary,INITIAL_MEMORY:41943040,
      print:()=>{}, printErr:s=>console.error(s),
      onAbort:e=>reject(Error(String(e))),
      onRuntimeInitialized:()=>queueMicrotask(()=>resolve(instance))});
  });
  const svc = new b.BlockingService({cacheSize:0});
  const config = ['beam-size: 1','normalize: 1.0','word-penalty: 0','max-length-break: 128',
    'mini-batch-words: 1024','workspace: 128','max-length-factor: 2.0','skip-cost: true',
    'cpu-threads: 0','quiet: true','quiet-translation: true','gemm-precision: int8shiftAlphaAll','alignment: soft'].join('\n')+'\n';
  const keep=[];
  function model(pair) {
    const [src,trg]=pair.split('-');
    function alloc(kind,align) {
      const row = lock.files.find(r=>r[0]===pair&&r[1]===kind);
      const data=fs.readFileSync(pair+'/'+kind);
      if(!row||data.length!==row[3]||digest(data)!==row[4])throw Error('asset mismatch '+pair+' '+kind);
      const m=new b.AlignedMemory(data.length,align);
      m.getByteArrayView().set(data);
      keep.push(m);
      return m;
    }
    const weights=alloc('model',256), shortlist=alloc('lexicalShortlist',64), vocab=alloc('vocab',64);
    const list=new b.AlignedMemoryList();
    list.push_back(vocab);
    keep.push(list);
    const obj = new b.TranslationModel(src,trg,config,weights,shortlist,list,null);
    keep.push(obj);
    return obj;
  }
  function infer(obj, text, via) {
    const v=new b.VectorString(), opts=new b.VectorResponseOptions();
    v.push_back(text);opts.push_back({qualityScores:false,alignment:true,html:false});
    const rows=via ? svc.translateViaPivoting(obj,via,v,opts) : svc.translate(obj,v,opts);
    const response=rows.get(0);
    const output=response.getTranslatedText();
    response.delete();rows.delete();opts.delete();v.delete();
    if(!output.trim())throw Error('empty inference');
    return output;
  }
  const fixtures=[
    ['HELLO','es','Hola'],
    ['DOOR','es','La puerta verde está cerrada.'],
    ['NEGATION','es','No tengo una llave.'],
    ['NUMBER','es','Necesito 3 llaves.'],
    ['REVERSE','sq','Përshëndetje'],
    ['REVERSE_DETAIL','sq','Dera e gjelbër është e mbyllur.'],
    ['HELLO_IN_CONTEXT','es','Hola, ¿cómo estás?'],
    ['REVERSE_UNACCENTED','sq','pershendetje'],
    ['CONTRAST_ES_SQ','es','No envíes 12 euros. Envía 3 euros mañana.'],
    ['CONTRAST_SQ_ES','sq','Mos dërgo 12 euro. Dërgo 3 euro nesër.'],
    ['NAME_TIME_ES_SQ','es','Elira llega el jueves a las 16:30.'],
    ['NAME_TIME_SQ_ES','sq','Elira mbërrin të enjten në orën 16:30.'],
    ['HELD_ES_SQ','es','La farmacia abre a las ocho, pero hoy está cerrada.'],
    ['HELD_SQ_ES','sq','Autobusi i fundit niset në orën 21:15.'],
    ['CURRENCY_EUR_WORD','sq','Bileta kushton 12 euro.'],
    ['CURRENCY_EUR_CODE','sq','Bileta kushton 12 EUR.'],
    ['CURRENCY_EUR_SYMBOL','sq','Bileta kushton 12 €.'],
    ['CURRENCY_USD_CONTROL','sq','Bileta kushton 12 dollarë amerikanë.']
  ];
  for (const [src,trg] of [['es','sq'],['sq','es']]) {
    if (process.argv[2] && process.argv[2]!==src) continue;
    const inModel=model(src+'-en'), outModel=model('en-'+trg);
    for(const [id,language,input] of fixtures.filter(f=>f[1]===src)){
      const t=performance.now(), pivotOutput=infer(inModel,input,outModel), ms=Math.round(performance.now()-t);
      const english=infer(inModel,input), output=infer(outModel,english);
      console.log(JSON.stringify({id,english,output,pivotOutput,ms}));
    }
  }
  console.log(JSON.stringify({runtime:'Firefox Bergamot WASM v0.6.0+1de4a085d',networkAttempts,elapsed_ms:Math.round(performance.now()-started),node_max_rss_kib:process.resourceUsage().maxRSS}));
  if(networkAttempts)throw Error('unexpected network attempt');
})().catch(err=>{console.error(err);process.exitCode=1;});
