"""vLLM 0.36 sorts the whole vocabulary for every thought and every step on cards older than compute capability 8 (a T4 has 7.5):
topk_topp_triton._supported_device() says no there, and apply_top_k_top_p_pytorch sorts. We only ever ask for the best 20, so the best 64 are enough.
python quickpick.py SITE_PACKAGES   adds the replacement to the end of vLLM's own file. A row that asks for more than 64 words is cut to 64: only for our small tests."""
import sys
from pathlib import Path
NEW = '''

def apply_top_k_top_p_pytorch(logits, k, p, allow_cpu_sync=False):      # added by quickpick.py: the best 64 instead of a sort of the whole vocabulary
    if k is None and p is None:
        return logits
    best, at = logits.topk(min(64, logits.shape[-1]), dim=-1)      # best first
    if k is not None:
        rank = torch.arange(best.shape[-1], device=best.device)
        best = best.masked_fill(rank >= k.unsqueeze(1), -float("inf"))
    if p is not None:
        share = best.softmax(dim=-1)
        best = best.masked_fill(share.cumsum(dim=-1) - share >= p.unsqueeze(1), -float("inf"))
    return logits.fill_(-float("inf")).scatter_(-1, at, best)
'''


def main(site):
    f = Path(site) / "vllm/v1/sample/ops/topk_topp_sampler.py"; t = f.read_text("utf-8"); assert t.count("def apply_top_k_top_p_pytorch(") == 1 and "return apply_top_k_top_p_pytorch(logits, k, p" in t, "another vLLM than expected"
    f.write_text(t + NEW, "utf-8"); print(">> quick pick is in", flush=True)


if __name__ == "__main__": main(sys.argv[1])
