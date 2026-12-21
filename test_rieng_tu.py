"""Phép kiểm repo công khai không chứa dữ liệu riêng; ca cố ý sai phải trượt."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import kiem_rieng_tu  # noqa: E402

sai_co_y = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ca cố ý sai")


def test_repo_sach():
    assert kiem_rieng_tu.quet(Path(__file__).parent) == []


def _repo(tmp_path, ten, noi_dung):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ten).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / ten).write_text(noi_dung, encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    return kiem_rieng_tu.quet(tmp_path)


@pytest.mark.parametrize("ten,noi_dung", [
    ("a.py", "x = 'aido@" "gmail.com'\n"),
    ("a.md", "C:/Users/" "Ten/AppData/Local/x\n"),
    ("a.md", "https://claude" ".ai/code/session_01abc\n"),
    ("a.txt", "gh" "p_" + "A" * 30 + "\n"),
    ("du-lieu/x.jsonl", "{}\n"),
    ("lam/cho-1", "x\n"),
    ("mẫu/khao-sat/a.txt", "x\n"),
    ("mẫu/memory/mưa.md", "x\n"),
    # việc 2–5: tệp nhớ thật và dữ liệu làm việc
    ("ho-so/du-an--viec.md", "x\n"),
    ("memory/ho-so/luu-tru/a--b.md", "x\n"),
    ("memory/bai-hoc/loi.md", "x\n"),
    ("so-dong/a.json", "{}\n"),
    ("khoa/a.khoa", "\n"),
    ("MEMORY.md", "x\n"),
    ("bot/MEMORY-cu.md", "x\n"),
    ("phan-xa.json", "{}\n"),
    ("nguon-da-xac-minh.json", "{}\n"),
    ("anh-xa-kho.json", "{}\n"),
    ("anh-xa.json", "{}\n"),
    ("nhap/ke-hoach.json", "{}\n"),
    ("chep-nho.json", "{}\n"),
    ("a.md", "phiên 1b2c3d4e" "-5f60-4a7b-8c9d-0e1f2a3b4c5d\n"),  # UUID dạng mã phiên thật
    ("a.md", "codex/rollout-2026-06-14T01-02-03-1b2c3d4e" "-5f60-4a7b-8c9d-0e1f2a3b4c5d.jsonl\n"),  # mã Codex
    ("docs/mau-ho-so.md", "liên hệ aido@" "gmail.com\n"),  # mẫu tự đặt vẫn bị quét nội dung
])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_bat_duoc(tmp_path, ten, noi_dung, sai):
    loi = _repo(tmp_path, ten, noi_dung)
    assert (loi == []) if sai else loi


def test_mau_gia_khong_bao(tmp_path):
    assert _repo(tmp_path, "a.py", "p = 'C:/Users/u/AppData/x'\n") == []


@pytest.mark.parametrize("ten,noi_dung", [
    ("a.py", "U = '" + "0" * 8 + "-0000-4000-8000-000000000001'\n"),  # UUID giả của phép thử: tiền tố cố định
    ("docs/mau-ho-so.md", "# Hồ sơ mẫu tự đặt\n"),
    ("docs/mau-bai-hoc.json", "{}\n"),
])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_mau_tu_dat_khong_bao(tmp_path, ten, noi_dung, sai):
    assert (_repo(tmp_path, ten, noi_dung) == []) != sai
