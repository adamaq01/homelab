import pytest
import torch

import gemm

DTYPES = [torch.float16, torch.bfloat16]


@pytest.mark.parametrize("dtype", DTYPES)
def test_accepts_a_correct_product(dtype):
    assert gemm.relative_error(dtype, "cpu") < gemm.MAX_RELATIVE_ERROR


@pytest.mark.parametrize("dtype", DTYPES)
def test_rejects_one_corrupted_row(dtype):
    def corrupted(a, b):
        product = a @ b
        product[0] = 100
        return product

    assert gemm.relative_error(dtype, "cpu", corrupted) > gemm.MAX_RELATIVE_ERROR


def test_rejects_nan():
    assert not gemm.is_correct("cpu", lambda a, b: (a @ b) * float("nan"))


def test_fails_without_two_cards(monkeypatch):
    monkeypatch.setattr(torch.cuda, "device_count", lambda: 1)
    assert gemm.main() == 1
