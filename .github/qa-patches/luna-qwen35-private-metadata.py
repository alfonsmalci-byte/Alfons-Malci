"""Bounded GGUF header audit. No model execution and no read of tensor weights."""
import hashlib,json,pathlib,struct,sys
CAP=128*1024*1024
WIDTH={0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}
FORM={0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}
PICK={"general.architecture","general.file_type","qwen35.block_count","qwen35.embedding_length","qwen35.nextn_predict_layers",
      "tokenizer.ggml.model","tokenizer.ggml.pre","tokenizer.ggml.eos_token_id","tokenizer.ggml.add_bos_token",
      "tokenizer.chat_template"}
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(path,primary,config):
    assert not path.is_symlink() and path.is_file() and path.stat().st_size==563036064
    assert sha(primary)=="273d8e0e683b885071fb17e08d71e5f2a5ddfb5309756181681de4f5a1822d80"
    assert sha(config)=="49e2b6e395f959f077f1e992b338919c0d4a9732fc6e613995e06557f843500c"
    tokens_expected={int(k):v["content"] for k,v in json.loads(config)["added_tokens_decoder"].items()}
    assert len(tokens_expected)==33 and set(tokens_expected)==set(range(248044,248077))
    with path.open("rb") as f:
        def read(n):
            assert 0<=n<=CAP and f.tell()+n<=CAP,("metadata cap",f.tell(),n)
            b=f.read(n);assert len(b)==n;return b
        def skip(n):
            assert 0<=n<=CAP and f.tell()+n<=CAP
            f.seek(n,1)
        def number(kind):return struct.unpack("<"+FORM[kind],read(WIDTH[kind]))[0]
        def strval(keep):
            n=number(10);assert n<=16*1024*1024
            if keep:return read(n).decode("utf-8","strict")
            skip(n);return None
        assert read(4)==b"GGUF"
        version=number(4);assert version==3,version
        tensors=number(10);nkv=number(10);assert 0<tensors<=10000 and 0<nkv<=4096
        keys=set();fields={};found_tokens={}
        for _ in range(nkv):
            key=strval(True);assert key not in keys;keys.add(key);kind=number(4)
            if kind==9:
                elem=number(4);n=number(10);assert n<=1000000 and elem!=9
                if key=="tokenizer.ggml.tokens":
                    assert elem==8 and n>max(tokens_expected),(elem,n)
                    for i in range(n):
                        v=strval(i in tokens_expected)
                        if i in tokens_expected:found_tokens[i]=v
                    fields["vocab_count"]=n
                elif elem==8:
                    for _ in range(n):strval(False)
                else:
                    assert elem in WIDTH;skip(n*WIDTH[elem])
            elif kind==8:
                v=strval(key in PICK)
                if key in PICK:fields[key]=v
            else:
                assert kind in WIDTH
                if key in PICK:fields[key]=number(kind)
                else:skip(WIDTH[kind])
        metadata_end=f.tell()
    assert fields.get("general.architecture")=="qwen35",fields
    assert fields.get("general.file_type")==2,fields.get("general.file_type")
    nextn=fields.get("qwen35.nextn_predict_layers",0)
    assert nextn in (0,1) and fields.get("qwen35.block_count",0)-nextn==24 and fields.get("qwen35.embedding_length")==1024
    assert fields.get("vocab_count")==248320
    assert fields.get("tokenizer.ggml.model")=="gpt2"
    assert fields.get("tokenizer.ggml.pre") in {"qwen35","qwen2"},fields.get("tokenizer.ggml.pre")
    assert fields.get("tokenizer.ggml.eos_token_id")==248046
    assert fields.get("tokenizer.ggml.add_bos_token",False) is False
    assert found_tokens==tokens_expected,("added token mapping mismatch",len(found_tokens))
    template=fields.pop("tokenizer.chat_template")
    # Conversion may remove only the terminal newline. Anything else is held.
    assert template.rstrip("\n")==primary.decode("utf-8").rstrip("\n"),"GGUF template differs from pinned primary"
    print("LUNA_QWEN35_GGUF_METADATA_AUDIT",json.dumps({"version":version,"tensor_count":tensors,
        "kv_count":nkv,"metadata_bytes_read_or_skipped":metadata_end,"fields":fields,
        "template_sha256":sha(template.encode()),"all_33_added_tokens_exact":True},sort_keys=True),flush=True)
if __name__=="__main__":
    audit(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]).read_bytes(),pathlib.Path(sys.argv[3]).read_bytes())
