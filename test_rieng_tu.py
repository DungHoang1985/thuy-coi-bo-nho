"""Phép kiểm repo công khai không chứa dữ liệu riêng; ca cố ý sai phải trượt."""
import codecs
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import kiem_rieng_tu  # noqa: E402

sai_co_y = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ca cố ý sai")


def test_repo_sach():
    assert kiem_rieng_tu.quet(Path(__file__).parent) == []


@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_truoc_day_chan_ham_la(sai):
    from test_kho_drive import CHO_PHEP, tim_thao_tac_pha

    ten = "cong-cu/kiem_rieng_tu.py"
    mau = "def truoc_day(blob):\n    ham_chua_xet(blob)\n"
    loi = tim_thao_tac_pha(ten, mau, CHO_PHEP[ten])
    assert loi == ([] if sai else [(2, "truoc_day", "ham_chua_xet")])


@pytest.mark.parametrize("ma,dau_bom", [
    ("utf-16-le", codecs.BOM_UTF16_LE), ("utf-16-be", codecs.BOM_UTF16_BE),
    ("utf-32-le", codecs.BOM_UTF32_LE), ("utf-32-be", codecs.BOM_UTF32_BE),
])
@pytest.mark.parametrize("bom", [False, True])
@pytest.mark.parametrize("rieng", [False, True])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_truoc_day_utf(tmp_path, monkeypatch, ma, dau_bom, bom, rieng, sai):
    monkeypatch.chdir(tmp_path)
    git = kiem_rieng_tu.git
    git("init", "-q")
    chu = "Ghi chú\n" + ("gh" + "p_" + "A" * 30 if rieng else "Bản công khai")
    Path("mau.txt").write_bytes((dau_bom if bom else b"") + chu.encode(ma))
    git("add", "mau.txt")
    git("-c", "user.name=Mau", "-c", "user.email=mau", "-c", "commit.gpgSign=false",
        "commit", "-qm", "Mau")
    dau = git("rev-parse", "HEAD").decode().strip()
    dong = f"refs/heads/mau {dau} refs/heads/mau {'0' * len(dau)}"
    loi = kiem_rieng_tu.truoc_day([dong], "origin")
    assert (loi == ([f"{dau[:10]} mau.txt:2"] if rieng else [])) != sai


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
    ("Memory/mua.md", "x\n"),
    ("thu/KHAO-SAT/x.txt", "x\n"),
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


@pytest.mark.parametrize("ten", ["ghi chú.md", pytest.param("hai\ndòng.md", marks=pytest.mark.skipif(
    os.name == "nt", reason="Windows không cho đặt tên tệp chứa LF"))])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_ten_git(tmp_path, ten, sai):
    loi = _repo(tmp_path, ten, "dòng đầu\ngh" + "p_" + "B" * 30 + "\n")
    assert (loi == [f"{ten}:2"]) != sai


@pytest.mark.parametrize("mode,ten", [("120000", "mẫu/memory"), ("160000", "khao-sat")])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_lien_ket_git(tmp_path, mode, ten, sai):
    # Tạo mục chỉ trong chỉ mục Git, kể cả khi Windows không cho tạo symlink trên đĩa.
    git = ["git", "-C", str(tmp_path)]
    subprocess.run([*git, "init", "-q"], check=True)
    oid = subprocess.run([*git, "hash-object", "-w", "--stdin"], input=b"ngoai",
                         capture_output=True, check=True).stdout.decode().strip()
    if mode == "160000":
        oid = "1" * len(oid)  # commit của kho con không cần có ở kho cha
    subprocess.run([*git, "update-index", "--add", "--cacheinfo", mode, oid, ten], check=True)
    assert (kiem_rieng_tu.quet(tmp_path) == [f"{ten}: tệp dữ liệu"]) != sai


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


@pytest.mark.parametrize("dau", [r"[/\\]", r"[\\/]"])
@pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_tai_khoan_regex(tmp_path, dau, sai):
    mau = dau.join(["Q:", "Users", "TenGia", r"\.orca"])
    assert (_repo(tmp_path, "mau.py", mau) == ["mau.py:1"]) != sai
