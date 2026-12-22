"""Lớp báo động hằng ngày: phiên đang ghi lúc kiểm, kết luận của dong-bo, kiem_hang_ngay và script của lịch.

Mọi đường hỏng không bao giờ được thành «đạt». Dữ liệu là câu tự đặt, chạy trong thư mục tạm.
"""
import errno
import json
import os
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

import an_toan
import chi_muc
import goi
from test_bat_bien import sai  # noqa: F401
from test_ho_so import _goi_nho, chep_nho, nc, nho  # noqa: F401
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

        def dang_doi(p, *moc):
            if str(p).endswith("s.jsonl"):
                raise an_toan.DangDoi("đổi trong lúc đọc")
            return bam(p, *moc)
        giua = lambda: monkeypatch.setattr(goi, "bam_on_dinh", dang_doi)  # noqa: E731
    kq = cx.chep(giua)
    tt = _tt(cx)
    assert (kq == CHO_SAU and tt["bao_dong"] == [] and tt["loi"] == [] and len(tt["cho_luot_sau"]) == 1) != sai
    if ca != "dang_doc":
        dc = cx.dc()  # ngoài lượt chép thì phần chưa lưu vẫn là báo động
        assert len(dc["chua_luu"] + dc["chua_co_ban"]) == 1 and not dc["cho_luot_sau"] and cx.kiem()[0] == 1


@pytest.mark.parametrize("ca", ["cu_xoa", "cu_cat", "moi_xoa", "moi_cat"])
def test_phan_ghi_them_da_thay_ma_mat_thi_bao(hn, monkeypatch, ca, sai):
    """Lượt kiểm thấy phần chưa lưu, trước lượt sau phần đó mất: lượt sau phải hỏng. Không mất thì vẫn đạt."""
    assert hn.luot() == khn.DAT
    p, cu, that = hn.p if ca.startswith("cu") else hn.goc / "a" / "moi.jsonl", hn.p.read_bytes(), goi.dong_goi

    def gia(*a, **kw):
        kq = that(*a, **kw)
        dat(p, cu + _tin("câu ghi thêm"))
        return kq
    with monkeypatch.context() as mp:
        mp.setattr(goi, "dong_goi", gia)
        assert hn.luot() == khn.DAT
    if ca == "cu_xoa":  # đối chứng: không mất gì thì lượt sau chép nốt
        assert hn.luot() == khn.DAT and _tt(hn)["bao_dong"] == []
        cu = p.read_bytes()
        with monkeypatch.context() as mp:
            mp.setattr(goi, "dong_goi", gia)
            assert hn.luot() == khn.DAT
    p.unlink() if ca.endswith("xoa") else dat(p, cu)
    assert (hn.luot() == khn.HONG and _tt(hn)["day_du"] is False) != sai
    assert hn.luot() == khn.HONG  # không tự hết ở lượt sau


def _ghi_giua_luot(hn, monkeypatch, *ds, du):
    """Một lượt đạt mà các phiên `ds` thành `du` giữa lúc chụp và lúc kiểm."""
    that = goi.dong_goi

    def gia(*a, **kw):
        kq = that(*a, **kw)
        for p in ds:
            dat(p, du, T0)
        return kq
    with monkeypatch.context() as mp:
        mp.setattr(goi, "dong_goi", gia)
        assert hn.luot() == khn.DAT


# Phiên Codex dài thêm (hay mới sinh) giữa lượt rồi được chuyển sang thư mục lưu trữ.
@pytest.mark.parametrize("moi", [False, True])
@pytest.mark.parametrize("ca", ["nguyen", "dai_hon", "ngan_hon", "khac_dau", "dai_khac_duoi", "khac_duoi", "khac_ten", "chua_vao_goi"])
def test_chuyen_sang_luu_tru(hn, monkeypatch, ca, moi, sai):
    assert hn.luot() == khn.DAT
    p = hn.goc / "a" / "moi.jsonl" if moi else hn.p
    du = _tin() + _tin("câu ghi thêm")
    _ghi_giua_luot(hn, monkeypatch, p, du=du)
    p.unlink()
    lt = {"dai_hon": du + _tin("nữa"), "ngan_hon": du[:-5], "khac_dau": b"[" + du[1:],
          "dai_khac_duoi": _tin() + _tin("câu GHI thêm") + _tin("nữa"),
          "khac_duoi": _tin() + _tin("câu GHI thêm")}.get(ca, du)
    if ca == "chua_vao_goi":  # tệp lưu trữ đúng nội dung nhưng chỉ xuất hiện sau lúc chụp
        that = goi.dong_goi

        def gia(*a, **kw):
            kq = that(*a, **kw)
            dat(hn.luu_tru.with_name(p.name), du, T0)
            return kq
        with monkeypatch.context() as mp:
            mp.setattr(goi, "dong_goi", gia)
            assert (hn.luot() == khn.HONG and f"codex/a/{p.name}" in str(hn.doc()["hong"])) != sai
        assert hn.luot() == khn.DAT  # lượt sau bản lưu trữ đã vào gói
        return
    dat(hn.luu_tru.with_name("ten-khac.jsonl" if ca == "khac_ten" else p.name), lt, T0)
    dung = ca in ("nguyen", "dai_hon")
    assert ((hn.luot() == khn.DAT and _tt(hn)["day_du"]) == dung) != sai
    khoa = f"codex/a/{p.name}"
    assert (khoa in str(hn.doc()["hong"])) == (not dung)
    assert (hn.luot() == khn.DAT) == dung


def _xac_nhan(hn, khoa, *them):
    return hn.m.main(["--xac-nhan-mat", khoa, "--nguoi", "người thử", "--ly-do", "đã xóa có chủ ý", *them])


def _so_mat(hn):
    with sqlite3.connect(hn.db) as db:
        ra = db.execute("SELECT khoa,luc_ns,ly_do FROM xac_nhan WHERE loai='mat'").fetchall()
    db.close()
    return ra


@pytest.mark.parametrize("moi", [False, True])
def test_xac_nhan_mat_dung_mot_khoa(hn, monkeypatch, moi, sai):
    """Hai phiên cùng mất: xác nhận nhầm khóa thì không ghi gì, xác nhận khóa nào chỉ gỡ khóa đó."""
    a, b = [hn.goc / "a" / (f"moi{i}.jsonl" if moi else f"cu{i}.jsonl") for i in range(2)]
    if not moi:
        dat(a, _tin(), T0)
        dat(b, _tin(), T0)
    assert hn.luot() == khn.DAT
    du = _tin() + _tin("câu ghi thêm")
    _ghi_giua_luot(hn, monkeypatch, a, b, du=du)
    a.unlink()
    b.unlink()
    k1, k2 = (f"codex/a/{p.name}" for p in (a, b))
    assert hn.luot() == khn.HONG and k1 in str(hn.doc()["hong"]) and k2 in str(hn.doc()["hong"])
    dat(hn.m0, _tin() + _tin("phiên khác đang ghi"))  # không được cản việc xác nhận
    (hn.goc / "a" / "m1.jsonl").unlink()  # vắng nhưng đã lưu đủ: không phải mất, không được xác nhận kiểu này
    for nham in ("codex/a/m0.jsonl", "codex/a/m1.jsonl", "codex/a/*", "codex/a/", "codex/a/khong-co.jsonl", k1.upper(), f"{k1},{k2}", ""):
        assert _xac_nhan(hn, nham) == 1
    assert _so_mat(hn) == []
    _xac_nhan(hn, k1)
    (khoa, luc, ly_do), = _so_mat(hn)
    assert khoa == k1 and luc > 0 and json.loads(ly_do) == {"nguoi": "người thử", "ly_do": "đã xóa có chủ ý"}
    hn.luot()
    assert (k1 not in str(hn.doc()["hong"]) and k2 in str(hn.doc()["hong"])) != sai
    _xac_nhan(hn, k2)
    assert hn.luot() == khn.DAT
    for lai in (du, _tin() + _tin("câu GHI thêm")):  # hiện lại giữa lượt, y hệt hay cùng cỡ khác chữ, rồi mất nữa
        _ghi_giua_luot(hn, monkeypatch, a, du=lai)
        a.unlink()
        assert hn.luot() == khn.HONG and k1 in str(hn.doc()["hong"])
        _xac_nhan(hn, k1)


@pytest.mark.parametrize("ca", ["thieu_goi", "loi_duyet", "ban_cho", "thieu_nguoi", "thieu_ly_do"])
def test_xac_nhan_mat_bi_tu_choi(hn, monkeypatch, ca, sai):
    assert hn.luot() == khn.DAT
    _ghi_giua_luot(hn, monkeypatch, hn.p, du=_tin() + _tin("câu ghi thêm"))
    hn.p.unlink()
    lenh = ["--xac-nhan-mat", hn.khoa, "--nguoi", "người thử", "--ly-do", "x"]
    if ca == "thieu_goi":
        for g in hn.goi.glob("*.tar.*"):
            g.unlink()
    elif ca == "loi_duyet":
        that = chi_muc.liet_ke

        def loi(nguon, loi=None, **k):
            loi.append("codex: không duyệt được")
            return that(nguon, loi=loi, **k)
        monkeypatch.setattr(chi_muc, "liet_ke", loi)
    elif ca == "ban_cho":
        with sqlite3.connect(hn.db) as db:
            db.execute("INSERT INTO cho SELECT goc,khoa,9,'x','cho-x',9,0,0,0 FROM thay WHERE khoa=?", (hn.khoa,))
        db.close()
    elif ca == "thieu_nguoi":
        del lenh[2:4]
    elif ca == "thieu_ly_do":
        del lenh[4:]
    try:
        ma = hn.m.main(lenh)
    except SystemExit as e:
        ma = e.code
    assert (ma == (2 if ca.startswith("thieu_n") or ca == "thieu_ly_do" else 1) and _so_mat(hn) == []) != sai


def test_phien_ghi_deu_ba_luot_van_dat(hn, monkeypatch, sai):
    """Phiên ghi thêm trong mọi lượt không phải «đứng yên»; dấu nhịp ghi số phiên Codex vắng."""
    assert hn.luot() == khn.DAT
    hn.m0.unlink()
    du = _tin()
    for i in range(4):
        du += _tin(f"câu {i}")
        _ghi_giua_luot(hn, monkeypatch, hn.p, du=du)
    assert (hn.doc()["cho"][hn.khoa][1] == 1 and hn.doc()["codex_vang"] == 1) != sai


@pytest.mark.parametrize("ca", ["memory_mat", "MEMORY_rong"])
def test_chep_nho_thieu_phan_chinh(nho, ca, sai):
    bot, drive, lv = nho
    if ca == "memory_mat":
        (bot / "memory" / "ho-so" / "a--b.md").unlink()
    else:
        (bot / "MEMORY.md").write_bytes(b"")
    kq = [chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, i))["ma"] for i in range(2)]
    assert (kq == [1, 1] and len(_goi_nho(drive)) == 1) != sai


def test_tran_thoi_gian_duoi_han_cua_lich(sai):
    """Trần trong lượt < trần cho_may trong dòng precheck, và cả phần chờ RAM vẫn dưới 600 giây của lịch."""
    t = DONG[0].split()
    cho, chay = (60 * int(t[t.index(x) + 1]) for x in ("--cho-phut", "--toi-da-phut"))
    assert (khn.TONG_GIAY < chay and cho + chay < 600) != sai


@pytest.mark.parametrize("ca", ["duoi", "dau"])
def test_phan_da_thay_bi_sua_cung_co(hn, monkeypatch, ca, sai):
    """Lượt kiểm đọc được A+AAA, trước lượt sau thành A+BBB cùng cỡ: AAA chưa từng vào gói nên phải báo."""
    assert hn.luot() == khn.DAT
    du = _tin() + _tin("câu ghi thêm")
    _ghi_giua_luot(hn, monkeypatch, hn.p, du=du)
    dat(hn.p, _tin() + _tin("câu GHI thêm") if ca == "duoi" else b"[" + du[1:], T0)
    assert (hn.luot() == khn.HONG and f"nguon_lech: {hn.khoa}" in _tt(hn)["bao_dong"]) != sai
    _xac_nhan(hn, hn.khoa)  # đã xem và chấp nhận: nội dung hiện tại thành dấu mới
    assert hn.luot() == khn.DAT


@pytest.mark.parametrize("ca", ["nua_dong", "tron_dong", "vang"])
def test_xac_nhan_khong_nuot_noi_dung_dang_co(hn, monkeypatch, ca, sai):
    """Chấp nhận mất AAA khi nguồn đang là A+BBB: BBB thành dấu mới ngay trong lần xác nhận, nên xóa nguồn trước lượt
    chép tiếp là báo. Nguồn vắng thật thì xác nhận xong là hết báo."""
    assert hn.luot() == khn.DAT
    _ghi_giua_luot(hn, monkeypatch, hn.p, du=_tin() + _tin("câu AAA"))
    dat(hn.p, _tin() + b'{"type":"us')  # đang ghi, chưa xong dòng
    if ca == "vang":
        hn.p.unlink()
    assert hn.luot() == khn.HONG
    if ca == "tron_dong":  # xong dòng ngay trước lúc người dùng xác nhận
        dat(hn.p, _tin() + _tin("câu BBB"))
    assert _xac_nhan(hn, hn.khoa) == int(ca != "vang")  # --kiem sau xác nhận còn thấy BBB chưa lưu
    assert [x[0] for x in _so_mat(hn)] == [hn.khoa]
    hn.p.unlink(missing_ok=True)
    ma, tt = hn.luot(), _tt(hn)
    if ca == "vang":
        assert (ma == khn.DAT) != sai
    else:
        assert (ma == khn.HONG and not tt["day_du"] and f"mat_duoi_dang_ghi: {hn.khoa}" in tt["bao_dong"]) != sai
    assert len(_so_mat(hn)) == 1


@pytest.mark.parametrize("ca", ["dang_doi", "hien_lai", "mat_goc"])
def test_xac_nhan_can_bang_chung(hn, monkeypatch, ca, sai):
    """Đọc không ổn định, tệp hiện lại ngay sau khi liệt kê, hay cả thư mục nguồn không thấy: từ chối, dấu còn nguyên."""
    assert hn.luot() == khn.DAT
    p, khoa = (hn.claude, "claude/D--x/c.jsonl") if ca == "mat_goc" else (hn.p, hn.khoa)
    _ghi_giua_luot(hn, monkeypatch, p, du=_tin() + _tin("câu AAA"))
    if ca == "dang_doi":
        dat(p, _tin() + _tin("câu BBB"))
        bam = goi.bam_on_dinh

        def dang_doi(q, *moc):
            if str(q).endswith("s.jsonl"):
                raise an_toan.DangDoi("đổi trong lúc đọc")
            return bam(q, *moc)
        monkeypatch.setattr(goi, "bam_on_dinh", dang_doi)
    elif ca == "mat_goc":
        (hn.tmp / ".claude" / "projects").rename(hn.tmp / "di-mat")
    else:
        p.unlink()
        kho = goi.Kho.doi_chieu

        def hien_lai(*a, **k):
            dc = kho(*a, **k)
            dat(p, _tin() + _tin("câu CCC"))
            return dc
        monkeypatch.setattr(goi.Kho, "doi_chieu", hien_lai)
    assert (_xac_nhan(hn, khoa) == 1 and _so_mat(hn) == []) != sai
    monkeypatch.undo()


def _chen_sau_khi_bam(hn, monkeypatch, p, them):
    """Ngay sau lần đọc `p` để băm (đọc xong, ổn định), bên khác ghi thêm vào `p`."""
    bam = goi.bam_on_dinh

    def gia(q, *moc):
        ra = bam(q, *moc)
        if Path(str(q).removeprefix("\\\\?\\")) == p and them:
            dat(p, p.read_bytes() + them.pop())
        return ra
    monkeypatch.setattr(goi, "bam_on_dinh", gia)


def test_luu_tru_chi_xet_ban_trong_goi(hn, monkeypatch, sai):
    """Gói của bản lưu trữ chỉ có A; tệp sống được nối AAA ngay sau lần băm lúc kiểm: khóa gốc A+AAA không được miễn."""
    lt = hn.luu_tru.with_name(hn.p.name)
    dat(lt, _tin(), T0)
    assert hn.luot() == khn.DAT
    _ghi_giua_luot(hn, monkeypatch, hn.p, du=_tin() + _tin("câu AAA"))
    hn.p.unlink()
    that = goi.dong_goi

    def gia(*a, **kw):
        kq = that(*a, **kw)
        _chen_sau_khi_bam(hn, monkeypatch, lt, [_tin("câu AAA")])
        return kq
    with monkeypatch.context() as mp:
        mp.setattr(goi, "dong_goi", gia)
        ma = hn.luot()
    assert lt.read_bytes() == _tin() + _tin("câu AAA")
    assert (ma == khn.HONG and f"mat_duoi_dang_ghi: {hn.khoa}" in _tt(hn)["bao_dong"]) != sai


def test_dau_va_ca_tep_tu_mot_lan_doc(hn, monkeypatch, sai):
    """Lần băm chỉ thấy A (thiếu AAA đã thấy), ngay sau đó AAA trở lại: kết luận phải theo đúng lần băm."""
    assert hn.luot() == khn.DAT
    _ghi_giua_luot(hn, monkeypatch, hn.p, du=_tin() + _tin("câu AAA"))
    with sqlite3.connect(hn.db) as db:
        db.execute("UPDATE thay SET size=0 WHERE khoa=?", (hn.khoa,))  # chỉ còn băm đoạn đầu để bắt
    db.close()
    dat(hn.p, _tin(), T0)
    _chen_sau_khi_bam(hn, monkeypatch, hn.p, [_tin("câu AAA")])
    assert (hn.dc()["nguon_lech"] == [hn.khoa]) != sai


def test_noi_tung_byte_ma_moc_khong_tien(hn, sai):
    """Dòng JSON chưa xuống dòng cứ dài thêm mỗi lượt: phần đã giữ chắc không tiến, quá hai lượt thì báo."""
    assert hn.luot() == khn.DAT
    kq = []
    for i in range(3):
        dat(hn.p, _tin() + b'{"type":"us' + b"x" * i)  # mtime mới: đang ghi
        kq.append(hn.luot())
    assert (kq == [khn.DAT, khn.DAT, khn.HONG]) != sai
    dat(hn.p, _tin() + b'{"type":"us' + b"x" * 3 + b'"}\n')
    assert hn.luot() == khn.DAT


def test_phien_moi_chua_xong_dong_dau_van_bao(hn, sai):
    assert hn.luot() == khn.DAT
    dat(hn.goc / "a" / "moi.jsonl", b'{"type":"us')  # chưa có bản nào giữ chắc
    assert (hn.luot() == khn.HONG and "chua_co_ban: codex/a/moi.jsonl" in _tt(hn)["bao_dong"]) != sai


def test_ma_luot_trung_trang_thai_cu(hn, monkeypatch, sai):
    assert hn.luot() == khn.DAT
    cu = _tt(hn)["ma_luot"]
    monkeypatch.setattr(khn.uuid, "uuid4", lambda: type("U", (), {"hex": cu}))
    hn.ma["dong-bo"] = 0  # thoát 0 mà không ghi gì
    assert (hn.luot() == khn.HONG) != sai


def test_dung_yen_ma_cho_qua_hai_luot(hn, sai):
    """Nửa dòng cuối, giờ tệp ở tương lai: phiên đứng yên nhưng không bao giờ được chép nốt."""
    assert hn.luot() == khn.DAT
    dat(hn.p, _tin() + b'{"type":"us', 4 * 10**18)
    assert [hn.luot(), hn.luot()] == [khn.DAT] * 2
    assert (hn.luot() == khn.HONG and "không tiến" in hn.doc()["hong"][0]) != sai


def test_ten_khong_utf8_van_co_ket_luan(hn, monkeypatch, sai):
    that = chi_muc.liet_ke
    monkeypatch.setattr(chi_muc, "liet_ke", lambda *a, **k: [("codex/a/la-\udcff.jsonl", str(hn.p), hn.p.stat())] + that(*a, **k))
    try:
        ma = hn.luot()
    except UnicodeEncodeError:
        ma = None
    assert (ma == khn.HONG and "udcff" in str(hn.doc()["hong"])) != sai


@pytest.mark.parametrize("ma,sua,dat_", [(0, {}, True), (1, {}, False), (0, {"cho_luot_sau": {}}, False), (0, {"loi": ["x"]}, False),
                                         (0, {"bao_dong": ["x"]}, False), (0, {"trang_thai": "la"}, False)])
def test_xet_dong_bo_tung_dieu_kien(ma, sua, dat_, sai):
    tt = {"ma_luot": "m", "loi": [], "bao_dong": [], "trang_thai": "chua_du", "cho_luot_sau": {"k": 1}}
    assert ((khn.xet_dong_bo(ma, tt | sua, "m") is None) == dat_) != sai


@pytest.mark.parametrize("ca", ["cat", "sua_byte", "mat"])
def test_goi_nho_hong_thi_bao_va_tao_lai(nho, ca, sai):
    bot, drive, lv = nho
    luc = [datetime(2026, 6, 15, 1, 0, i) for i in range(4)]
    chep = lambda i: chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=luc[i])  # noqa: E731
    chep(0)
    p = _goi_nho(drive)[0]
    du = p.read_bytes()
    p.unlink() if ca == "mat" else p.write_bytes(b"" if ca == "cat" else du[:-1] + bytes([du[-1] ^ 1]))
    kq = chep(1)
    assert (kq["ma"] == 1 and kq["goi"] and "mất hoặc hỏng" in kq["canh_bao"][0]) != sai
    assert chep(2) == {"ma": 0, "goi": None, "bam": kq["bam"], "canh_bao": []}


def test_thu_muc_nho_khong_doc_duoc(nho, monkeypatch, sai):
    bot, drive, lv = nho
    walk = os.walk

    def loi(p, onerror=None, **k):
        if onerror:
            onerror(PermissionError("khóa giả"))
        return walk(p, **k)
    monkeypatch.setattr(chep_nho.os, "walk", loi)
    try:
        kq = chep_nho.chep(bot, drive, lv, du_trong_drive=0)["goi"]
    except PermissionError:
        kq = None
    assert (kq is None and _goi_nho(drive) == []) != sai


@pytest.mark.parametrize("ca", ["cat_ngan", "doi_dau", "doi_cung_co", "cat_dang_doc", "dau_dang_doc", "ban_cho_hong", "chup_loi"])
def test_mat_du_lieu_van_bao(cx, monkeypatch, ca, sai):
    if ca == "ban_cho_hong":
        dat(cx.p, MOT_MIB)
    assert cx.chep()[0] == 0
    cu = cx.p.read_bytes()
    giua = {"cat_ngan": lambda: dat(cx.p, cu[:-9]), "doi_dau": lambda: dat(cx.p, b"[" + cu[1:] + _tin()),
            "doi_cung_co": lambda: dat(cx.p, b"[" + cu[1:])}.get(ca, _them(cx))
    if ca in ("cat_dang_doc", "dau_dang_doc"):
        def giua():
            dat(cx.p, cu[:-9] if ca == "cat_dang_doc" else b"[" + cu[1:] + _tin())
            bam = goi.bam_on_dinh

            def dang_doi(p, *moc):
                if str(p).endswith("s.jsonl"):
                    raise an_toan.DangDoi("đổi trong lúc đọc")
                return bam(p, *moc)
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

    def dang_doi(p, *moc):
        if str(p).endswith("s.jsonl") and not lan:
            lan.append(p)
            raise an_toan.DangDoi("đổi trong lúc đọc")
        return bam(p, *moc)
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
    cx.luot = lambda: khn.main(["--bot", "bot-thu", "--gio", "12:15"], chay=chay)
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


@pytest.mark.parametrize("ca", ["dong_bo_sap", "dong_bo_im", "cat_ngan", "nhieu_bao_dong", "nhanh_khac", "nhanh_gan_giong", "kho_ban", "git_loi",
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
        can = f"nguon_lech: codex/a/{ds[0].name}"
    elif ca in ("nhanh_khac", "nhanh_gan_giong", "kho_ban"):
        hn.ma["git_ra"] = {"nhanh_khac": "## thu\n", "nhanh_gan_giong": "## main-thu\n"}.get(ca, "## main\n M goi.py\n")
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
    if ca == "nhieu_bao_dong":
        assert len(_tt(hn)["bao_dong"]) == 7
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


NHIP = {"ma_luot": "a", "bot": "b", "ky": "2026-06-15T12:15:00+07:00", "luc": "2026-06-15T12:17:00+07:00", "ket_qua": "dat"}


@pytest.mark.parametrize("sua,ma", [({}, 10), ({"bot": "khac"}, 11), ({"ket_qua": "dang_chay"}, 11), ({"ket_qua": "hong"}, 11),
                                    *(({k: None}, 11) for k in NHIP), (None, 11),
                                    ({"luc": "2026-06-15T15:14:59+07:00"}, 10), ({"luc": "2026-06-15T08:17:00+00:00"}, 11),
                                    ({"luc": "2026-06-15T18:00:00+07:00"}, 11), ({"luc": "2026-06-15T12:14:59+07:00"}, 11),
                                    ({"luc": "2026-06-15T12:17:00"}, 11), ({"luc": "sai"}, 11), ({"luc": 5}, 11)])
def test_xem_nhip(hn, sua, ma, sai):
    if sua is not None:
        dat(hn.nhip, json.dumps({k: v for k, v in (NHIP | sua).items() if v is not None}).encode())
    luc = datetime(2026, 6, 15, 15, 15, tzinfo=khn.VN)
    assert (khn.xem_nhip("b", "12:15", luc, hn.lv) == ma) != sai


@pytest.mark.parametrize("ngay,gio,ma", [(15, 14, 10), (15, 23, 10), (16, 11, 10), (16, 13, 11), (14, 13, 11)])
def test_xem_nhip_theo_ky_chu_khong_theo_tuoi(hn, ngay, gio, ma, sai):
    """Lượt ngày 15 chạy muộn 2 giờ. Ngày 16 mất lượt thì hỏi sau giờ là báo ngay, dù dấu cũ chưa tới 24 giờ."""
    xong = datetime(2026, 6, 15, 14, 15, tzinfo=khn.VN)
    dat(hn.nhip, json.dumps(NHIP | {"ky": khn.ky_lich("12:15", xong), "luc": xong.isoformat()}).encode())
    luc = datetime(2026, 6, ngay, gio, 30, tzinfo=khn.VN)
    assert (khn.xem_nhip("b", "12:15", luc, hn.lv) == ma) != sai


def test_luot_roi_xem_nhip(hn, sai):
    hn.luot()
    assert (khn.main(["--bot", "bot-thu", "--gio", "12:15", "--xem-nhip"]) == khn.DAT) != sai


def test_het_gio_mot_buoc(sai):
    assert (khn._chay([sys.executable, "-c", "import time; time.sleep(30)"], 1) == (-1, "TimeoutExpired")) != sai


# ---------------------------------------------------------------- dòng lệnh precheck trong README (Windows)
CHO_MAY = "import subprocess, sys\nsys.exit(subprocess.run(sys.argv[sys.argv.index('--') + 1:]).returncode)\n"
DONG = [x.strip() for x in (Path(__file__).parent / "README.md").read_text("utf-8").splitlines()
        if x.startswith('    "<python>"') and "errorlevel" in x]


@pytest.mark.skipif(os.name != "nt", reason="dòng lệnh của cmd.exe")
@pytest.mark.parametrize("ca,than,mong", [
    ("dat", "raise SystemExit(10)", 1), ("hong", "raise SystemExit(11)", 0), ("sap", "raise MemoryError", 0),
    ("cu_phap", "def (", 0), ("ma_1", "raise SystemExit(1)", 0), ("ma_0", "", 0), ("ma_am", "import os; os._exit(-1)", 0),
    ("thieu_tep", None, 0), ("chep_do", "def main():\n    raise SystemExit(10)\nif __name__", 0),
    ("thieu_python", "raise SystemExit(10)", 0), ("thieu_cho_may", "raise SystemExit(10)", 0),
    ("nhat_ky_hong", "raise SystemExit(10)", 0)])
def test_dong_lenh_precheck(tmp_path, ca, than, mong, sai):
    """Mọi đường dẫn nằm dưới thư mục có dấu và dấu cách; script giả ghi lại đối số để biết nó thật sự được gọi."""
    chep, nhip = DONG
    tmp_path = tmp_path / "Bộ nhớ thử"
    tmp_path.mkdir()
    bot, vet = str(tmp_path / "bot thử"), tmp_path / "vet.txt"
    if ca != "thieu_cho_may":
        dat(tmp_path / "cho_may.py", CHO_MAY.encode())
    if than is not None:
        dat(tmp_path / "kho" / "cong-cu" / "kiem_hang_ngay.py", (
            f"import sys\nopen({str(vet)!r}, 'a', encoding='utf-8').write(repr(sys.argv[1:]) + '\\n')\n" + than).encode())
    if ca == "nhat_ky_hong":
        (tmp_path / "sl.log").mkdir()
    ra = []
    for lenh in (chep, nhip):
        for ten, that in (("python", str(tmp_path / "khong.exe") if ca == "thieu_python" else sys.executable), ("bot", bot), ("giờ", "12:15"),
                          ("cho_may.py", str(tmp_path / "cho_may.py")), ("kho", str(tmp_path / "kho")),
                          ("sao-luu.log", str(tmp_path / "sl.log"))):
            lenh = lenh.replace(f"<{ten}>", that)
        ra.append(subprocess.run(f'cmd.exe /d /s /c "{lenh}"', capture_output=True, timeout=60).returncode)
    assert (ra == [mong, 1 if ca in ("thieu_cho_may", "nhat_ky_hong") else mong]) != sai
    if ca in ("dat", "hong", "sap", "ma_1"):
        goi_ = ["--bot", bot, "--gio", "12:15"]
        assert vet.read_text("utf-8").splitlines() == [repr(goi_), repr(goi_ + ["--xem-nhip"])]
