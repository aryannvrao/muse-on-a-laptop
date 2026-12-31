import hashlib, os, platform, shutil, subprocess, sys, time, urllib.request
import jax; d = jax.devices()[0]; print("python", platform.python_version(), "| jax", jax.__version__, jax.devices(), d.device_kind, {k: round(v / 2 ** 30, 2) for k, v in (d.memory_stats() or {}).items() if "limit" in k}); print(os.cpu_count(), "processors,", round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30), "GB memory,", shutil.disk_usage("/content").free >> 30, "GB disk free", flush=True)
try: import torch
except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "torch", "--index-url", "https://download.pytorch.org/whl/cpu"], check=True); import torch
print("torch", torch.__version__, flush=True); jax.config.update("jax_compilation_cache_dir", "/content/compiled"); REPO, NAME = "AtomicChat/Muse-Glimmer-1.5-30B-Uncensored-GGUF", "Muse-Glimmer-1.5-30B-Uncensored-IQ4_XS.gguf"; t = time.time()
try: from huggingface_hub import hf_hub_download; MUSE = hf_hub_download(REPO, NAME, local_dir="/content")
except Exception as x: print("hub:", type(x).__name__, str(x)[:200], flush=True); MUSE = "/content/" + NAME; subprocess.run(["curl", "-sL", "--retry", "5", "-C", "-", "-o", MUSE, f"https://huggingface.co/{REPO}/resolve/main/{NAME}"], check=True)
print(f"Muse downloaded in {time.time() - t:.0f} s, {os.path.getsize(MUSE)} bytes", flush=True); assert os.path.getsize(MUSE) == 15218454464
# end
