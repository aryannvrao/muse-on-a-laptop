"""Builds the add-on of the user's app (tools + Concise, rank 32) in the form vLLM reads.
python app_add_on.py PIECES_FOLDER TOOLS_FOLDER OUT_FOLDER [MODEL_FOLDER, needed only if the training goes on from it]       PIECES: c8-00.bin ... = the Concise half as 8-bit numbers, cut out of the installed file by split.py; TOOLS: the public tools add-on (rank 16, alpha 32)"""
import hashlib, io, json, lzma, sys
from pathlib import Path
import numpy as np
SHA, PIECES = "2af21416850f3c7ef470f820087f150af2b56391ea8ab0e04e02fdccceba228a", 10


def join(z, tools):
    """The products add up: rank 32 with scale 1 = tools (scale 2 goes into A) beside Concise."""
    import torch; out = {}
    for k in sorted(k for k in tools if k.endswith(".lora_A.weight")):
        n = k[:-len(".lora_A.weight")]; half = {e: torch.from_numpy(z[f"{n}.lora_{e}.weight|q"].astype(np.float32) * z[f"{n}.lora_{e}.weight|s"]) for e in "AB"}
        out[k] = torch.cat([tools[k].float() * 2, half["A"]]).to(torch.bfloat16).contiguous(); b = f"{n}.lora_B.weight"; out[b] = torch.cat([tools[b].float(), half["B"]], 1).to(torch.bfloat16).contiguous()
    assert len(out) == len(tools) and 2 * len(out) == len(z.files), (len(out), len(tools), len(z.files)); return out


if __name__ == "__main__":
    from safetensors.torch import load_file, save_file
    raw = b"".join((Path(sys.argv[1]) / f"c8-{i:02d}.bin").read_bytes() for i in range(PIECES)); assert hashlib.sha256(raw).hexdigest() == SHA, "a piece is damaged"
    t, o = Path(sys.argv[2]), Path(sys.argv[3]); o.mkdir(exist_ok=True); c = json.loads((t / "adapter_config.json").read_text()); assert (c["r"], c["lora_alpha"], c["use_rslora"]) == (16, 32, False)
    save_file(join(np.load(io.BytesIO(lzma.decompress(raw))), load_file(t / "adapter_model.safetensors")), o / "adapter_model.safetensors", metadata={"format": "pt"}); (o / "adapter_config.json").write_text(json.dumps(c | dict(r=32, lora_alpha=32) | (dict(base_model_name_or_path=sys.argv[4], revision=None) if len(sys.argv) > 4 else {}))); print("add-on of the app joined", flush=True)
