import json
import statistics
import time

import torch

CARDS = 2
MAX_RELATIVE_ERROR = 0.05
WARMUPS = 3
RUNS = 7


def relative_error(dtype, device, matmul=torch.matmul, n=256):
    a = torch.randn(n, n, device=device, dtype=dtype)
    b = torch.randn(n, n, device=device, dtype=dtype)
    expected = a.double() @ b.double()
    return (torch.linalg.norm(matmul(a, b).double() - expected) / torch.linalg.norm(expected)).item()


def is_correct(device, matmul=torch.matmul):
    return all(relative_error(dtype, device, matmul) < MAX_RELATIVE_ERROR for dtype in (torch.float16, torch.bfloat16))


def tflops(dtype, device, n=8192):
    a = torch.randn(n, n, device=device, dtype=dtype)
    b = torch.randn(n, n, device=device, dtype=dtype)
    out = torch.empty_like(a)
    seconds = []
    for _ in range(WARMUPS + RUNS):
        torch.cuda.synchronize(device)
        start = time.perf_counter()
        torch.matmul(a, b, out=out)
        torch.cuda.synchronize(device)
        seconds.append(time.perf_counter() - start)
    return 2 * n**3 / statistics.median(seconds[WARMUPS:]) / 1e12


def main():
    count = torch.cuda.device_count()
    if count != CARDS:
        print(json.dumps({"error": f"expected {CARDS} cards, found {count}"}))
        return 1
    ok = True
    for index in range(count):
        device = f"cuda:{index}"
        correct = is_correct(device)
        ok = ok and correct
        print(json.dumps({
            "gpu": torch.cuda.get_device_name(index),
            "fp16_tflops": round(tflops(torch.float16, device), 1),
            "bf16_tflops": round(tflops(torch.bfloat16, device), 1),
            "correct": correct,
        }), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
