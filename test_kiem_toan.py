"""Các chốt kiểm toán chỉ chạy với cây tạm và dữ liệu tự đặt."""
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

GOC = Path(__file__).parent
sys.path[:0] = [str(GOC), str(GOC / "cong-cu")]

import an_toan
import cai_hook
import chung
import dot_bien
import kiem_rieng_tu
import kiem_tang_them as kt
import tra


@pytest.fixture(params=[False, pytest.param(True, marks=pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="ca cố ý sai"), id="sai-co-y")])
def nguoc(request):
    return request.param


def test_chan_xoa(tmp_path, nguoc):
    p = tmp_path / "giu"
    p.touch()
    with pytest.raises(ValueError):
        an_toan._xoa_tam(p)
    assert p.exists() != nguoc


def test_chan_don(tmp_path, nguoc):
    nk = an_toan.NhatKyTam(tmp_path)
    p = tmp_path / (".bo-nho-tam-" + "a" * 32 + ".tam")
    p.touch()
    nk.them(p, 0, hashlib.sha256().hexdigest())
    nk.xong(p)
    nk.don()
    assert p.exists() != nguoc


def test_doc_lai_dich(tmp_path, monkeypatch, nguoc):
    p = tmp_path / "nguon"
    p.touch()
    monkeypatch.setattr(an_toan, "bam_on_dinh", lambda _: ("lech", 0, None))
    with pytest.raises(an_toan.LoiChep, match="đọc lại"):
        an_toan.tao_moi(p, hashlib.sha256().hexdigest(), 0, tmp_path / "dich")
    assert (tmp_path / "dich").exists() != nguoc


def test_bam_dang_doi(tmp_path, monkeypatch, nguoc):
    p = tmp_path / "tep"
    p.touch()
    with monkeypatch.context() as m:
        lan = iter([0, 1])
        m.setattr(os, "fstat", lambda _: SimpleNamespace(st_size=0, st_mtime_ns=next(lan)))
        with pytest.raises(an_toan.DangDoi):
            an_toan.bam_on_dinh(p)
    assert p.exists() != nguoc


def test_ngay_nguoc(nguoc):
    with pytest.raises(ValueError, match="đứng trước"):
        tra.khoang_ngay("2026-02-02..2026-02-01")
    assert (len(tra.khoang_ngay("2026-02-02")) == 2) != nguoc


def test_dau_to_hop(nguoc):
    assert (chung.bo_dau("Đa\u0301") == "da") != nguoc


@pytest.mark.parametrize("co_so", [True, False])
def test_don_hop_le(tmp_path, monkeypatch, co_so, nguoc):
    ch = SimpleNamespace(drive=tmp_path / "kho", lam_viec=tmp_path)
    ch.drive.mkdir()
    p = ch.drive / (".bo-nho-tam-" + "a" * 32 + ".tam")
    p.touch()
    if co_so:
        an_toan.NhatKyTam(tmp_path).them(p, 0, hashlib.sha256().hexdigest())

    def chep(*args, **kw):
        p.unlink()
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(kt, "CauHinh", lambda: ch)
    monkeypatch.setattr(kt.subprocess, "run", chep)
    monkeypatch.setattr(sys, "argv", ["kiem", "--chay"])
    assert (kt.main() == int(not co_so)) != nguoc


def test_don_hop_le_duong_dai(tmp_path, monkeypatch, nguoc):
    ch = SimpleNamespace(drive=tmp_path / "kho", lam_viec=tmp_path)
    ch.drive.mkdir()
    p = ch.drive / (".bo-nho-tam-" + "b" * 32 + ".tam")
    p.touch()
    an_toan.NhatKyTam(tmp_path).them("\\\\?\\" + str(p.resolve()), 0, hashlib.sha256().hexdigest())

    def chep(*args, **kw):
        p.unlink()
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(kt, "CauHinh", lambda: ch)
    monkeypatch.setattr(kt.subprocess, "run", chep)
    monkeypatch.setattr(sys, "argv", ["kiem", "--chay"])
    assert (kt.main() == 0) != nguoc


def test_lich_su_day(monkeypatch, nguoc):
    def git(lenh, *args):
        if lenh == "cat-file" and args[:1] == ("-t",):
            return b"commit\n"
        if lenh == "rev-list":
            assert args == ("moi", "^cu")
            return b"moi\ntrung"
        if lenh == "ls-tree":
            return b"100644 blob " + args[-1].encode() + b"\tghi.md\0"
        mau = rb"[/\\]".join([b"Q:", b"Users", b"TenGia", rb"\.orca"])
        return b"gh" + b"p_" + b"a" * 25 + b"\n" + mau if args[-1] == "trung" else b""

    monkeypatch.setattr(kiem_rieng_tu, "git", git)
    assert (kiem_rieng_tu.truoc_day(["a moi b cu"], "origin") == ["trung ghi.md:1", "trung ghi.md:2"]) != nguoc


@pytest.mark.parametrize("loai", ["blob", "tree"])
def test_pre_push_chan_blob_tree(monkeypatch, loai, nguoc):
    def git(lenh, *args):
        if lenh == "cat-file" and args[:1] == ("-t",):
            return (loai + "\n").encode()
        raise AssertionError("không được gọi rev-list cho blob/tree")

    monkeypatch.setattr(kiem_rieng_tu, "git", git)
    loi = kiem_rieng_tu.truoc_day(["refs/tags/x aaaa1111 refs/tags/x " + "0" * 40], "origin")
    assert (len(loi) == 1 and loai in loi[0]) != nguoc


def test_pre_push_thieu_lich_su_fetch(monkeypatch, capsys, nguoc):
    def git(lenh, *args):
        if lenh == "cat-file" and args[:1] == ("-t",):
            return b"commit\n"
        if lenh == "rev-list":
            raise subprocess.CalledProcessError(128, ["git", "rev-list"])
        raise AssertionError(lenh)

    monkeypatch.setattr(kiem_rieng_tu, "git", git)
    monkeypatch.setattr(sys, "stdin", io.StringIO("refs/heads/main aaaa1111 refs/heads/main bbbb2222\n"))
    rc = kiem_rieng_tu.main(["--pre-push", "origin"])
    out = capsys.readouterr().out
    assert (rc == 1 and "git fetch origin" in out) != nguoc


def test_main_cau_hinh(tmp_path, monkeypatch, nguoc):
    p = tmp_path / "settings.json"
    p.write_bytes(b'{"x":1}')
    ch = SimpleNamespace(lam_viec=tmp_path / "lv", settings_claude=p)
    monkeypatch.setattr(cai_hook, "CauHinh", lambda: ch)
    monkeypatch.setattr(sys, "argv", ["cai", "--cai"])
    with pytest.raises(SystemExit):
        cai_hook.main()
    assert p.read_bytes() == b'{"x":1}'
    monkeypatch.setattr(sys, "argv", ["cai", "--cai", "--cau-hinh-chung"])
    cai_hook.main()
    bak, = (ch.lam_viec / "sao-luu").glob("*.bak")
    assert (bak.read_bytes() == b'{"x":1}' and b"hooks" in p.read_bytes()) != nguoc


def test_moc_do(monkeypatch, nguoc):
    lan = []

    def chay(*args, **kw):
        lan.append(1)
        return SimpleNamespace(returncode=1, stdout="1 failed", stderr="")

    monkeypatch.setattr(dot_bien.subprocess, "run", chay)
    monkeypatch.setattr(dot_bien, "DOT_BIEN", [("tra.py", "if cuoi < dau:", "if False:", "a")])
    assert (dot_bien.main() == 2 and len(lan) == 1) != nguoc
