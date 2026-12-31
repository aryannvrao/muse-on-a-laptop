import re, time; LAST = [0.]; NEWS = []
def tell(on, done, words, s):
    if time.time() - LAST[0] > 30: LAST[0] = time.time(); print(f"{on} lanes write, {done} thoughts done, {words} words in {s:.0f} s = {words / s:.0f} a second", net.used(), flush=True)
def judged(r): a = re.sub(r"\D", "", b"".join(K[w] for w in r["says"]).decode("utf-8", "replace").split("}")[0]); return r | dict(said=a, right=a == r["answer"])
def jobs(P, takes, seed=0): return [dict(id=p["id"], take=k, use=p["use"], answer=p["answer"], key=p["key"], start=p["start"], seed=(1000 * int(p["id"].split("/")[1]) + k + seed) % 2 ** 31) for p in P for k in range(takes)]
LANES = 64; old = {r["id"] for r in ROWS}; J = jobs([p for p in PROBLEMS.values() if p["id"] in old], 1, 500)
for r in T.thoughts(net, None, J, SIGNS, lanes=LANES, stop=STOP, say=tell, until=time.time() + 60): NEWS.append(judged(r))
hit = {i: [r["right"] for r in ROWS if r["id"] == i] for i in old}; print(f"{len(NEWS)} thoughts: {sum(r['right'] for r in NEWS)} right, {sum(r['over'] for r in NEWS)} ended by themselves, {sum(len(r['thought']) for r in NEWS) / len(NEWS):.0f} words each; at home the same problems were right in {sum(sum(hit[r['id']]) / len(hit[r['id']]) for r in NEWS):.1f} of {len(NEWS)}", flush=True)
for r in NEWS[:2]:
    c = M.step(net, {}, [dict(ids=r["start"] + r["thought"], probes=[])  | {"from": len(r["start"])}], None)[0][0][0].numpy(); e = np.abs(c - np.array(r["chances"])); print(f"{r['id']}: writer against reader {e.mean():.4f} apart per word on average, at most {e.max():.3f}; says {r['said']}, key {r['answer']}", flush=True)
# end
