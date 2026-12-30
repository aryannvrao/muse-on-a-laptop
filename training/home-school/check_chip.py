"""Does the graphics chip hand back finished numbers?
On an Intel Arc 140T (PyTorch 2.16.0+xpu, driver 1.18) a small result that is read right behind a gather came back stale: wrong 20 of 20 times. With a wait before reading, or with
UR_L0_SERIALIZE=2 (or ZE_SERIALIZE=2) set before the start, it was right 20 of 20 times and no slower.
python check_chip.py [device]"""
import sys, torch
dev = sys.argv[1] if len(sys.argv) > 1 else "xpu"; wait = torch.xpu.synchronize if dev.startswith("xpu") else lambda: None; g = torch.Generator().manual_seed(1)
host = torch.randn(256, 202048, generator=g); pick = torch.randint(0, 202048, (256, 1), generator=g); there, spot = host.to(dev), pick.to(dev); right = host.gather(1, pick)[:, 0]


def wrong(waits, rounds=20):
    bad = 0
    for k in range(1, rounds + 1):
        wait(); small = (there * k).gather(1, spot)[:, 0]
        if waits: wait()
        bad += not torch.allclose(small.cpu(), right * k, atol=1e-3)
    return bad


print("read at once:   wrong", wrong(False), "of 20"); print("wait, then read: wrong", wrong(True), "of 20")
