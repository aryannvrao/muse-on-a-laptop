import sys, os
S="SCRATCH"
sys.path.insert(0,S+"/src/llama.cpp-b13614/gguf-py")
from gguf import GGUFReader
import glob
f=glob.glob(os.path.expanduser("~/.lmstudio/models/AtomicChat/*/Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf"))[0]
r=GGUFReader(f)
for k,v in r.fields.items():
    if k.startswith("tokenizer.") or k.startswith("GGUF"): continue
    try: print(k, v.contents() if len(str(v.contents()))<200 else str(v.contents())[:200])
    except Exception as e: print(k,"?",e)
tot={}
for t in r.tensors:
    n=t.name
    if ".blk" in n or n.startswith("blk."):
        l=int(n.split(".")[1])
        if l not in (0,3): 
            tot[t.tensor_type.name]=tot.get(t.tensor_type.name,0)+t.n_bytes; continue
    tot[t.tensor_type.name]=tot.get(t.tensor_type.name,0)+t.n_bytes
    print(n, t.tensor_type.name, list(t.shape), t.n_bytes, t.data_offset)
print({k:round(v/1e9,3) for k,v in tot.items()})
