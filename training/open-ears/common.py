"""Starts the test copy of the engine (never the installed one) with four lanes. ears=None: deaf, as today. ears=N: a lane hears the far notes of the others once its text is N words long."""
import os, subprocess, sys, time
from pathlib import Path
P = Path("SCRATCH/hear"); R = Path(__file__).resolve().parents[3]
os.environ.update(MUSE_EXE=str(P / "engine/llama-server.exe"), MUSE_HOME=str(P / "home"), MUSE_PORT="8097", MUSE_ADD_ON=str(Path.home() / ".muse-harness/add-on.gguf"), MUSE_LANES="4")
os.environ.setdefault("MUSE_CTX", "65536"); sys.path.insert(0, str(R / "muse-harness")); sys.path.insert(0, str(R / "muse-harness/bench"))
import engine as E, lanes as L


def start(ears, lanes=4):
    b = L.busy(); assert not b, f"something is running: {b}"; assert L.battery() > 45, "battery"
    os.environ.pop("MUSE_HEAR", None)
    if ears is not None: os.environ["MUSE_HEAR"] = f"{ears},{lanes}"
    E.LANES = lanes; e = E.Engine(); s = e.up(); assert E.LANES == lanes, "the guard gave fewer lanes"; print(f"ears {ears}: started in {s:.0f} s, conversation {E.CTX}", flush=True); return e


def forget(lanes=4):
    for i in range(lanes): assert E.Engine(lane=i).slot("erase"), f"lane {i} was not emptied"
