"""Is my processor version the same Muse? Compare with word-by-word values of the real engine (heal-0.jsonl) and with a recorded yes/no reading (bugs.jsonl)."""
import json, sys, numpy as np, muse_cpu as M
N="./research_notes/Night research for smarter Muse/"
src={x["id"]:x for x in json.load(open(N+"analysis/bugs-yes.json",encoding="utf-8"))["score"]}
heal=json.load(open(N+"analysis/heal.json",encoding="utf-8"))["score"][0]; rec=[json.loads(l) for l in open(N+"heal-0.jsonl",encoding="utf-8")][0]
print(heal["id"],rec["id"],repr(heal["before"][-60:]),rec["tokens"])
a=M.encode(heal["before"]); b=M.encode(heal["text"]); print(len(a),len(b),[M.word(i) for i in b[:12]],[x[0] for x in rec["low"][:12]])
same=sum(M.word(i)==x[0] for i,x in zip(b,rec["low"])); print("same cutting:",same,"of",len(rec["low"]))
k="library|fractions.py:_hash_algorithm|off by one|planted|Yes"; c=M.encode(src[k]["before"]); print(len(c))
bos=[M.ID["<|begin_of_text|>"]] if "<|begin_of_text|>" in M.ID else []; print("bos",bos, M.TOKS[200000], M.TOKS[200008])
n=60; seqs={"text":(0,[200000]+a+b[:n]),"bug":(1,[200000]+c)}
if a and a[0]==200000: seqs={"text":(0,a+b[:n]),"bug":(1,c)}
tr=M.Tree(seqs); print(len(tr.tok),"words")
o=M.run("check",tr)
if o is None: sys.exit(3)
X,r=o; p=tr.path["text"]; at=len(p)-n; q=p[at-1:-1]; want=[[t] for t in tr.tok[p[at:]]]; ti,tv,w=M.head(np.concatenate([X[:,q],X[:,tr.path["bug"][-1:]]],1),want+[[M.ID["Yes"],M.ID["No"]]])
mine=np.array([x[0] for x in w[:-1]]); real=np.array([x[1] for x in rec["low"][:n]])
for i in range(0,n,4): print(f"{M.word(tr.tok[p[at+i]])!r:14} mine {mine[i]:7.3f} engine {real[i]:7.3f}")
print("mean",mine.mean(),real.mean(),"mean difference",np.abs(mine-real).mean()); print("Yes/No",np.exp(w[-1]), "engine:", [json.loads(l)["low"][0][2] for l in open(N+"bugs.jsonl",encoding="utf-8") if json.loads(l)["id"]==k])
