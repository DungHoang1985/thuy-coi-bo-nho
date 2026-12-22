"""Lớp báo động hằng ngày: phiên đang ghi lúc kiểm, kết luận của dong-bo, kiem_hang_ngay và script của lịch.

Mọi đường hỏng không bao giờ được thành «đạt». Dữ liệu là câu tự đặt, chạy trong thư mục tạm.
"""
import errno
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import an_toan
import goi
from test_bat_bien import sai  # noqa: F401
from test_ho_so import nc
from test_kho_drive import T0, _tin, cx, dat  # noqa: F401

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import kiem_hang_ngay as khn  # noqa: E402

CHO_SAU = (0, "chua_du", False)
MOT_MIB = b'{"a":"' + b"x" * (1 << 20) + b'"}\n'


def _tt(cx):
    return json.loads((cx.lv / "trang-thai.json").read_bytes())


def _them(cx, p=None):
    return lambda: dat(p or cx.p, (p or cx.p).read_bytes() + _tin("câu ghi thêm"))


# ---------------------------------------------------------------- goi.py: phiên đang ghi không phải mất dữ liệu
@pytest.mark.parametrize("ca", ["trong_goi", "hoan", "moi_sinh", "nua_dong", "dang_doc"])
def test_dai_them_luc_kiem_la_dat(cx, monkeypatch, ca, sai):
    if ca == "hoan":  # phiên lớn đã vào gói, thêm một dòng: lượt này hoãn, rồi ghi thêm nữa trước lúc kiểm
        dat(cx.p, MOT_MIB)
    assert cx.chep()[0] == 0
    giua = _them(cx)
    if ca == "hoan":
        _them(cx)()
    elif ca == "moi_sinh":
        giua = lambda: dat(cx.goc / "a" / "moi.jsonl", _tin())  # noqa: E731
    elif ca == "nua_dong":
        giua = lambda: dat(cx.p, _tin() + b'{"type":"us')  # noqa: E731
    elif ca == "dang_doc":
        bam = goi.bam_on_dinh

        def dang_doi(p):
            if str(p).endswith("s.jsonl"):
                raise an_toan.DangDoi("đổi trong lúc đọc")
            return bam(p)
        giua = lambda: monkeypatch.setattr(goi, "bam_on_dinh", dang_doi)  # noqa: E731
    kq = cx.chep(giua)
    tt = _tt(cx)
    assert (kq == CHO_SAU and tt["bao_dong"] == [] and tt["loi"] == [] and tt["cho_luot_sau"] == 1) != sai
    if ca != "dang_doc":
        dc = cx.dc()  # ngoài lượt chép thì phần chưa lưu vẫn là báo động
        assert len(dc["chua_luu"] + dc["chua_co_ban"]) == 1 and not dc["ghi_them_sau_chup"] and cx.kiem()[0] == 1


@pytest.mark.parametrize("ca", ["cat_ngan", "doi_dau", "doi_cung_co", "cat_dang_doc", "ban_cho_hong", "chup_loi"])
def test_mat_du_lieu_van_bao(cx, monkeypatch, ca, sai):
    if ca == "ban_cho_hong":
        dat(cx.p, MOT_MIB)
    assert cx.chep()[0] == 0
    cu = cx.p.read_bytes()
    giua = {"cat_ngan": lambda: dat(cx.p, cu[:-9]), "doi_dau": lambda: dat(cx.p, b"[" + cu[1:] + _tin()),
            "doi_cung_co": lambda: dat(cx.p, b"[" + cu[1:])}.get(ca, _them(cx))
    if ca == "cat_dang_doc":
        def giua():
            dat(cx.p, cu[:-9])
            bam = goi.bam_on_dinh

            def dang_doi(p):
                if str(p).endswith("s.jsonl"):
                    raise an_toan.DangDoi("đổi trong lúc đọc")
                return bam(p)
            monkeypatch.setattr(goi, "bam_on_dinh", dang_doi)
    elif ca == "ban_cho_hong":
        _them(cx)()

        def giua():
            for q in (cx.lv / "lam").glob("cho-*"):
                q.write_bytes(b"hong")
            _them(cx)()
    elif ca == "chup_loi":  # phần mới có trước lượt này mà chụp không được: lỗi chụp vẫn làm lượt hỏng
        _them(cx)()

        def loi(p, *a):
            raise PermissionError("khóa giả")
        monkeypatch.setattr(goi, "chup", loi)
    ma, tthai, _ = cx.chep(giua)
    tt = _tt(cx)
    dau = {"ban_cho_hong": "cho: ", "chup_loi": ""}.get(ca, "nguon_lech: ")
    assert (ma == 1 and tthai == "chua_du" and tt["loi"] != [] and
            (not dau or dau + cx.khoa in tt["bao_dong"])) != sai


def test_doi_luc_bam_thi_van_chup(cx, monkeypatch, sai):
    """Phiên đổi đúng lúc băm nhanh ở bước chụp: đi tiếp sang chup() chứ không bỏ cả lượt."""
    assert cx.chep()[0] == 0
    bam, lan = goi.bam_on_dinh, []

    def dang_doi(p):
        if str(p).endswith("s.jsonl") and not lan:
            lan.append(p)
            raise an_toan.DangDoi("đổi trong lúc đọc")
        return bam(p)
    monkeypatch.setattr(goi, "bam_on_dinh", dang_doi)
    assert (cx.chep() == (0, "du", True) and lan != []) != sai


# ---------------------------------------------------------------- kiem_hang_ngay
@pytest.fixture
def hn(cx, monkeypatch):
    """Một lượt hằng ngày với dong-bo THẬT trên kho giả; các lệnh khác trả mã trong `ma`."""
    ma, goi_ten = {}, []

    def chay(lenh, giay):
        ten = "git" if lenh[0] == "git" else Path(next(x for x in lenh if x.endswith(".py"))).stem
        goi_ten.append(ten)
        if ten == "dong-bo" and ten not in ma:
            return cx.m.main(lenh[lenh.index(next(x for x in lenh if x.endswith(".py"))) + 1:]), ""
        return ma.get(ten, 0), ma.get("git_ra", "## main...origin/main\n") if ten == "git" else ""

    cx.ma, cx.goi_ten, cx.nhip = ma, goi_ten, cx.lv / khn.TEN_NHIP
    cx.luot = lambda: khn.main(["--bot", "bot-thu"], chay=chay)
    cx.doc = lambda: json.loads(cx.nhip.read_bytes())
    return cx


def test_luot_dat(hn, sai):
    assert (hn.luot() == khn.DAT and hn.doc()["ket_qua"] == "dat" and hn.doc()["ma_luot"] == _tt(hn)["ma_luot"]) != sai
    assert hn.goi_ten == ["git", "dong-bo", "chep_nho", "ho_so", "bai_hoc", "goi_nho"]
    assert hn.luot() == khn.DAT


def test_luot_dat_khi_phien_dai_them(hn, monkeypatch, sai):
    that = goi.dong_goi

    def gia(*a, **kw):
        kq = that(*a, **kw)
        _them(hn)()
        return kq
    monkeypatch.setattr(goi, "dong_goi", gia)
    assert (hn.luot() == khn.DAT) != sai


def _day_dia(*a, **kw):
    raise sqlite3.OperationalError("database or disk is full")


@pytest.mark.parametrize("ca", ["dong_bo_sap", "dong_bo_im", "cat_ngan", "nhieu_bao_dong", "nhanh_khac", "kho_ban", "git_loi",
                                "chep_nho", "ho_so", "bai_hoc", "goi_nho", "drive_vang"])
def test_hong_khong_bao_gio_dat(hn, monkeypatch, ca, sai):
    """Lượt trước đủ, trạng thái cũ còn nguyên «đủ»: lượt này hỏng thì phải ra HỎNG."""
    assert hn.luot() == khn.DAT and _tt(hn)["trang_thai"] == "du"
    can = ca
    if ca == "dong_bo_sap":
        monkeypatch.setattr(goi, "dong_goi", _day_dia)
        can = "không để lại kết luận của lượt này"
    elif ca == "dong_bo_im":  # trả mã 0 mà không ghi kết luận
        hn.ma["dong-bo"] = 0
        can = "không để lại kết luận của lượt này"
    elif ca in ("cat_ngan", "nhieu_bao_dong"):
        ds = [hn.p] if ca == "cat_ngan" else [hn.goc / "a" / f"n{i}.jsonl" for i in range(7)]
        for q in ds:
            dat(q, _tin(), T0)
        assert hn.luot() == khn.DAT
        for q in ds:
            dat(q, _tin()[:-9], T0)
        can = f"nguon_lech: codex/a/{ds[-1].name}"
    elif ca in ("nhanh_khac", "kho_ban"):
        hn.ma["git_ra"] = "## thu\n" if ca == "nhanh_khac" else "## main\n M goi.py\n"
        can = "git: "
    elif ca == "git_loi":
        hn.ma["git"], can = 128, "git: "
    elif ca == "drive_vang":
        (hn.tmp / "drive").rename(hn.tmp / "di-mat")
        can = "dong-bo: mã 2"
    else:
        hn.ma[ca], can = 1, f"{ca}: mã 1"
    if ca.startswith("dong_bo"):
        assert _tt(hn)["trang_thai"] == "du"
    ma = hn.luot()
    assert (ma == khn.HONG and hn.doc()["ket_qua"] == "hong" and can in " ".join(map(str, hn.doc()["hong"]))) != sai


@pytest.mark.parametrize("lan", [1, 2])
def test_het_o_dia_khi_ghi_dau(hn, monkeypatch, lan, sai):
    """Không ghi được dấu (đầu lượt hay dấu «dat» cuối lượt) thì không có mã đạt; lượt sau nhận ra lượt này đã chết."""
    assert hn.luot() == khn.DAT
    that, dem = nc.ghi_an_toan, []

    def gia(dich, *a):
        if Path(dich).name == khn.TEN_NHIP:
            dem.append(1)
            if len(dem) == lan:
                raise OSError(errno.ENOSPC, "No space left on device")
        return that(dich, *a)
    monkeypatch.setattr(nc, "ghi_an_toan", gia)
    try:
        ma = hn.luot()
    except OSError:
        ma = None
    assert (ma is None) != sai
    if lan == 2:
        assert hn.doc()["ket_qua"] == "dang_chay"
        assert hn.luot() == khn.HONG and "chết giữa chừng" in hn.doc()["hong"][0]
        assert hn.luot() == khn.DAT


@pytest.mark.parametrize("ca,ma", [("dat", 10), ("cu", 11), ("dang_chay", 11), ("hong", 11), ("mat", 11)])
def test_xem_nhip(hn, ca, ma, sai):
    luc = datetime.now(khn.VN) - timedelta(hours=27 if ca == "cu" else 1)
    if ca != "mat":
        dat(hn.nhip, json.dumps({"ket_qua": "dat" if ca == "cu" else ca, "luc": luc.isoformat()}).encode())
    assert (khn.main(["--bot", "b", "--xem-nhip"]) == ma) != sai


def test_het_gio_mot_buoc(sai):
    assert (khn._chay([sys.executable, "-c", "import time; time.sleep(30)"], 1) == (-1, "TimeoutExpired")) != sai


# ---------------------------------------------------------------- script của lịch: 1 = đạt, mọi thứ khác = 0
CHO_MAY = "import subprocess, sys\nsys.exit(subprocess.run(sys.argv[sys.argv.index('--') + 1:]).returncode)\n"


@pytest.mark.parametrize("ca,than,mong", [
    ("dat", "raise SystemExit(10)", 1), ("hong", "raise SystemExit(11)", 0), ("sap", "raise MemoryError", 0),
    ("cu_phap", "def (", 0), ("ma_1", "raise SystemExit(1)", 0), ("ma_0", "", 0), ("thieu_kho", None, 0),
    ("thieu_cho_may", "raise SystemExit(10)", 0), ("khong_ghi_nhat_ky", "raise SystemExit(10)", 0)])
def test_script_cua_lich(tmp_path, ca, than, mong, sai):
    sl = tmp_path / "theo-doi" / "sao_luu_hang_ngay.py"
    sl.parent.mkdir()
    shutil.copyfile(Path(__file__).parent / "cong-cu" / "lich" / "sao_luu_hang_ngay.py", sl)
    if ca != "thieu_cho_may":
        dat(tmp_path / "cho_may.py", CHO_MAY.encode())
    if than is not None:
        dat(tmp_path / "kho" / "cong-cu" / "kiem_hang_ngay.py", than.encode())
    if ca == "khong_ghi_nhat_ky":
        (sl.parent / "sao-luu.log").mkdir()
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(sl)], env=dict(os.environ, BO_NHO_KHO=str(tmp_path / "kho")),
                       capture_output=True, timeout=60)
    assert (r.returncode == mong) != sai
    if ca == "sap":
        assert b"MemoryError" in (sl.parent / "sao-luu.log").read_bytes()
