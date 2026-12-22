"""Hồi quy PR #14, chỉ dùng thư mục tạm và dữ liệu tự đặt."""
import os

import pytest

from test_bat_bien import sai
from test_goi_nho import A, B, ban, g
from test_kho_drive import T0, chi_muc, dat, k
from test_rieng_tu import kiem_rieng_tu as rt


@pytest.mark.parametrize("kieu", ["khop", "doi", "tro", "chen"])
def test_bo_do_sau_tao(ban, monkeypatch, capsys, kieu, sai):
    if kieu == "tro":
        ban.p.write_bytes(ban.p.read_bytes() + b"\n- [A](memory/mua.md)\n")
    assert ban.tach() == 0
    tao = g._tao_moi

    def ngat(nguon, dich, du):
        if dich == ban.bot / B:
            raise OSError("ngắt sau A")
        tao(nguon, dich, du)

    monkeypatch.setattr(g, "_tao_moi", ngat)
    assert ban.chay("lap", "--mo-phong") == 1
    monkeypatch.setattr(g, "_tao_moi", tao)
    p = ban.bot / A
    if kieu == "doi":
        p.write_bytes(b"ghi chen")
    cu = p.read_bytes()
    if kieu == "chen":
        doi = g.an_toan._doi_ten_khong_de
        cu = b"ghi chen khi doi ten"

        def chen(nguon, dich):
            if nguon == p:
                p.write_bytes(cu)
            doi(nguon, dich)

        monkeypatch.setattr(g.an_toan, "_doi_ten_khong_de", chen)
    capsys.readouterr()
    cho = g._luot(ban.lv, ban.bot).with_suffix(".cho")
    moc = cho.read_bytes()
    rc = ban.chay("bo-do")
    bao = capsys.readouterr().out
    if kieu == "khop":
        da_bo = not cho.exists()
        moi = ban.lv / "nhap-moi"
        luu = any(q.read_bytes() == cu for q in (ban.lv / "sao-luu").rglob("*.md"))
        assert ban.chay("tach", "--nhap", moi) == 0
        lap = ban.chay("lap", "--nhap", moi, "--mo-phong")
        assert (rc == 0 and da_bo and luu and not p.exists() and lap == 0 and ban.chay("kiem") == 0) != sai
    else:
        assert (rc == 1 and cho.exists() and cho.read_bytes() == moc and p.exists()
                and p.read_bytes() == cu and A in bao and "đối chiếu" in bao) != sai


def test_dong_goi_ten_loi(k, monkeypatch, sai):
    dat(k.p, b"{}\n", T0)
    if os.name == "nt":
        liet_ke = chi_muc.liet_ke

        def ten_loi(*args, **kw):
            return [("claude/a/loi-\udcff.jsonl", str(k.p), k.p.stat())] + liet_ke(*args, **kw)

        monkeypatch.setattr(chi_muc, "liet_ke", ten_loi)
    else:
        dat(k.p.with_name("loi-\udcff.jsonl"), b"{}\n", T0)
    kq = k.chay(du_trong=0, du_trong_drive=0)
    assert (kq["tep_vao_goi"] == 1 and len(kq["loi"]) == 1
            and b"UTF-8" in kq["loi"][0].encode()) != sai


@pytest.fixture
def kho(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    git = rt.git
    git("init", "-q")
    git("config", "user.name", "Mau")
    git("config", "user.email", "mau@" "gmail.com")
    git("config", "commit.gpgsign", "false")
    return git


def day(git, ref="HEAD", remote="chua-theo-doi"):
    ma = git("rev-parse", ref).decode().strip()
    return rt.truoc_day([f"a {ma} b " + "0" * 40], remote)


@pytest.mark.parametrize("moi", [False, True])
def test_lich_su_cong_khai(kho, tmp_path, moi, sai):
    p = tmp_path / "ghi.md"
    for i in range(4):
        p.write_text(f"mau{i}@" "gmail.com" if i == 0 or (i == 2 and moi) else str(i), encoding="utf8")
        kho("add", "ghi.md")
        kho("commit", "-qm", str(i))
        if i == 1:
            kho("update-ref", "refs/remotes/origin/main", "HEAD")
    ma = kho("rev-parse", "HEAD~1").decode()[:10]
    mong = [f"{ma} ghi.md:1"] if moi else []
    assert (day(kho) == mong and day(kho, remote="https://example.invalid/kho") == mong) != sai


@pytest.mark.parametrize("loai", ["commit", "tag"])
def test_loi_nhan(kho, loai, sai):
    cam = "mau@" "gmail.com"
    kho("commit", "--allow-empty", "-qm", "mẫu", "-m", cam if loai == "commit" else "ổn")
    if loai == "tag":
        kho("update-ref", "refs/remotes/origin/main", "HEAD")
    kho("tag", "-a", "mot", "-m", cam if loai == "tag" else "ổn")
    kho("tag", "-a", "hai", "-m", "ổn", "mot")
    loi = day(kho, "hai")
    assert (len(loi) == 1 and loai in loi[0] and cam not in loi[0]) != sai
