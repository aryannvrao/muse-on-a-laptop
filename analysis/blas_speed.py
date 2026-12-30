import os
os.environ["OPENBLAS_NUM_THREADS"]="2"; os.environ["NUMBA_NUM_THREADS"]="2"
import numpy as np, time, ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)  # below normal
rng=np.random.default_rng(0); W=rng.standard_normal((2048,6656),dtype=np.float32)
for T in (64,256,1024):
    X=rng.standard_normal((6656,T),dtype=np.float32); t=time.perf_counter(); n=0
    while time.perf_counter()-t<2: W@X; n+=1
    d=(time.perf_counter()-t)/n; print(T, f"{2*2048*6656*T/d/1e9:.0f} GFLOP/s")
