import time, numpy as np, muse_cpu as M
rng=np.random.default_rng(0)
for N in (512,2048):
    Z=rng.standard_normal((M.D,N),dtype=np.float32); t=time.time(); Y=M.ffn("blk.5.",Z); a=time.time()-t; t=time.time(); q=M.times("blk.5.attn_q.weight",Z); b=time.time()-t; print(N,"ffn",round(a,2),"s",round(3*M.D*M.FF*N/a/1e9),"billion products/s | q",round(b,2),"s",round(M.D*4096*N/b/1e9))
