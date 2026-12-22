"""Phép thử lưu hội thoại theo GÓI BẤT BIẾN (hướng C) và kiểm settings.json CHỈ ĐỌC.

Bất biến kiểm ở mọi lượt đóng gói: mọi tệp đã có trên Drive trước lượt vẫn còn, đúng từng byte, sau lượt đó.
Ca `sai_co_y` là kỳ vọng cố tình sai: PHẢI trượt (xfail strict, chỉ nhận AssertionError).
"""
import ast
import hashlib
import importlib.util
import json
import os
import sqlite3
import sys
import tarfile
import threading
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))

import an_toan  # noqa: E402
import cau_hinh_claude  # noqa: E402
import chi_muc  # noqa: E402
import goi  # noqa: E402

sai_co_y = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ca cố ý sai")
T0 = 1_766_000_000 * 10**9  # mtime cũ: tệp đã ngừng ghi


def dat(p, du_lieu, mtime=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(du_lieu)
    if mtime is not None:
        os.utime(p, ns=(mtime, mtime))


def anh(thu_muc):
    """Ảnh chụp Drive giả: {đường dẫn tương đối: byte}."""
    return {str(p.relative_to(thu_muc)): p.read_bytes() for p in Path(thu_muc).rglob("*") if p.is_file()}


def giu_nguyen(truoc, sau):
    """Mọi tệp có trước vẫn còn và đúng từng byte (tệp tạm của mình được phép mất)."""
    return all(sau.get(k) == v for k, v in truoc.items() if not an_toan.TEN_TAM.fullmatch(os.path.basename(k)))


def nk_muc(lv, tam, noi_dung):
    """Thêm vào nhật ký tệp tạm một mục như lúc tạo tệp tạm có nội dung `noi_dung` (chưa «xong»)."""
    an_toan.NhatKyTam(lv).them(str(tam), len(noi_dung), hashlib.sha256(noi_dung).hexdigest())


@pytest.fixture
def k(tmp_path):
    nguon_dir, drive, lv = tmp_path / "nguon", tmp_path / "drive", tmp_path / "lv"
    nguon = [("claude", nguon_dir, (".jsonl",))]

    def chay(**kw):
        truoc = anh(drive) if drive.exists() else {}
        kq = goi.dong_goi(nguon, drive, lv, **kw)
        assert giu_nguyen(truoc, anh(drive)), "một tệp đã có trên Drive bị đổi hoặc mất"
        return kq

    return SimpleNamespace(p=nguon_dir / "a" / "s.jsonl", q=nguon_dir / "a" / "t.jsonl", drive=drive, lv=lv,
                           nguon=nguon, chay=chay, thu_muc_goi=drive / "goi", tmp=tmp_path)


# ---------------------------------------------------------------- phiên Codex không còn trên máy
@pytest.fixture
def cx(tmp_path, monkeypatch, capsys):
    """Ba phiên Codex, một phiên Claude, một phiên Codex lưu trữ (đều giả), chạy qua `dong-bo.py`.
    `chep(giua)` chen việc vào giữa lúc chép và lúc kiểm. Kết quả: (mã, trạng thái, day_du)."""
    m = _dong_bo(tmp_path, monkeypatch)
    goc, lv = tmp_path / ".codex" / "sessions", tmp_path / "lv"
    p, m0 = goc / "a" / "s.jsonl", goc / "a" / "m0.jsonl"
    claude = tmp_path / ".claude" / "projects" / "D--x" / "c.jsonl"
    luu_tru = tmp_path / ".codex" / "archived_sessions" / "l.jsonl"
    for q in (p, m0, goc / "a" / "m1.jsonl", claude, luu_tru):
        dat(q, _tin(), T0)

    def chep(giua=None):
        that = goi.dong_goi

        def gia(*a, **kw):
            kq = that(*a, **kw)
            giua()
            return kq
        with monkeypatch.context() as mp:
            if giua:
                mp.setattr(goi, "dong_goi", gia)
            ma = m.main(["--chep"])
        tt = json.loads((lv / "trang-thai.json").read_bytes())
        return ma, tt["trang_thai"], tt["day_du"]

    def kiem_cli():
        capsys.readouterr()
        ma = m.main(["--kiem"])
        o = json.loads(next(x for x in capsys.readouterr().out.splitlines() if x.startswith("{")))
        return ma, o["trang_thai"], o["day_du"]

    def dc():
        ch = m.CauHinh()
        return goi.kiem(ch.nguon, ch.drive, ch.lam_viec)

    return SimpleNamespace(m=m, p=p, m0=m0, goc=goc, claude=claude, luu_tru=luu_tru, lv=lv, khoa="codex/a/s.jsonl",
                           goi=tmp_path / "drive" / "bo-nho" / "goi", tmp=tmp_path, chep=chep, kiem=kiem_cli, dc=dc,
                           db=lv / goi.TEN_DANH_MUC)


VANG_RIENG = (0, "du_tru_codex_vang", False)
CO_SAI = pytest.mark.parametrize("sai", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])


def _sql(cx, *lenh):
    with sqlite3.connect(cx.db) as db:
        ra = [db.execute(*x).fetchall() for x in lenh]
    db.close()
    return ra


@CO_SAI
def test_codex_vang_trang_thai_rieng(cx, sai):
    assert cx.chep() == cx.kiem() == (0, "du", True)
    cx.p.unlink()
    assert (cx.chep() == cx.kiem() == VANG_RIENG) != sai
    assert cx.chep() == cx.kiem() == VANG_RIENG  # không tự đổi thành đủ ở lượt sau
    dc = cx.dc()
    assert dc["codex_vang"] == [cx.khoa] and not dc["nguon_vang"]
    assert dc["ket_luan"] == ("Đủ, trừ 1 phiên Codex không còn trên máy; bản lưu gần nhất vẫn còn, "
                              "phần ghi sau đó (nếu có) thì không biết")
    assert not _sql(cx, ("SELECT 1 FROM sqlite_master WHERE name='quan_sat'",))[0]
    assert cx.m.main(["--xac-nhan-vang", cx.khoa, "--ly-do", "đã xem"]) == 0
    assert cx.chep() == cx.kiem() == (0, "du", True)


@CO_SAI
@pytest.mark.parametrize("ca", ["claude", "luu_tru", "goi_thieu", "goi_hong", "lech_bam", "mat_goc", "goc_rong",
                                "nen_cut", "duoi"])
def test_vang_van_bao_dong(cx, ca, sai):
    assert cx.chep() == (0, "du", True)
    khoa = {"claude": "claude/D--x/c.jsonl", "luu_tru": "codex-luu-tru/l.jsonl"}.get(ca, cx.khoa)
    {"claude": cx.claude, "luu_tru": cx.luu_tru}.get(ca, cx.p).unlink()
    if ca == "goi_thieu":
        for g in cx.goi.iterdir():
            g.unlink()
    elif ca == "goi_hong":
        dat(next(cx.goi.glob("*.tar.*")), b"x")
    elif ca == "mat_goc":
        cx.goc.rename(cx.tmp / "khac")
    elif ca == "goc_rong":
        for q in cx.goc.rglob("*.jsonl"):
            q.unlink()
    elif ca in ("lech_bam", "nen_cut", "duoi"):
        _sql(cx, ({"lech_bam": "UPDATE thay SET sha256='0' WHERE khoa=?",
                   "nen_cut": "INSERT INTO nen_cut SELECT goc,khoa,n,sha256 FROM thay WHERE khoa=?",
                   "duoi": "UPDATE thay SET size=size+1 WHERE khoa=?"}[ca], (cx.khoa,)))
    assert (cx.chep() == cx.kiem() == (1, "chua_du", False)) != sai
    dc = cx.dc()
    if ca == "duoi":  # bản lưu còn, nhưng biết chắc thiếu đuôi: báo động riêng
        assert dc["mat_duoi_dang_ghi"] == [cx.khoa]
    else:
        assert khoa in dc["nguon_vang"] and khoa not in dc["codex_vang"]


# Các chuỗi từng làm bản thử PR #18 báo «đủ» dù phần mới đã mất. Đòi hỏi: còn phiên codex/ vắng chưa xác nhận
# tay thì không bao giờ day_du=True.
@CO_SAI
@pytest.mark.parametrize("ca", ["goi_vang_tam", "chay_chong", "them_truoc_kiem", "chi_kiem_thay", "so_cu"])
def test_codex_vang_khong_bao_gio_du(cx, ca, sai, monkeypatch):
    assert cx.chep() == cx.chep() == (0, "du", True)
    moi = _tin() * 2
    chup = goi.chup

    def hong(p, *a):
        if str(p).endswith("s.jsonl"):
            raise PermissionError("khóa giả")
        return chup(p, *a)
    if ca == "goi_vang_tam":  # gói tạm vắng, tệp lớn thêm, lượt chụp thứ hai lỗi, tệp mất, gói về lại
        cat = cx.tmp / "cat"
        cx.goi.rename(cat)
        giu = goi._giu_nguon

        def giu_gia(*a):
            if len(a) == 7:  # lượt chụp lại vì gói mất
                dat(cx.p, moi)
                mp.setattr(goi, "chup", hong)
            return giu(*a)
        with monkeypatch.context() as mp:
            mp.setattr(goi, "_giu_nguon", giu_gia)
            assert cx.chep(cx.p.unlink) == (1, "chua_du", False)
        assert not cx.p.exists()
        for g in cat.iterdir():
            g.rename(cx.goi / g.name)
    elif ca == "chay_chong":  # tệp hiện lại với phần mới, lượt đóng gói khác chụp lỗi trong lúc lượt này đang kiểm
        cx.p.unlink()
        doi_chieu, ch, chong = goi.Kho.doi_chieu, cx.m.CauHinh(), []

        def chen(self, *a):
            ra = doi_chieu(self, *a)
            if not chong:
                dat(cx.p, moi)
                chong.append(goi.dong_goi(ch.nguon, ch.drive, ch.lam_viec)["loi"])
            return ra
        with monkeypatch.context() as mp:
            mp.setattr(goi, "chup", hong)
            mp.setattr(goi.Kho, "doi_chieu", chen)
            assert cx.chep() == VANG_RIENG
        assert any("khóa giả" in x for x in chong[0])
        cx.p.unlink()
    elif ca == "them_truoc_kiem":
        assert cx.chep(lambda: dat(cx.p, moi)) == (0, "chua_du", False)  # phiên đang ghi: lượt sau chép nốt
        cx.p.unlink()
    elif ca == "chi_kiem_thay":
        dat(cx.p, moi)
        assert cx.kiem() == (1, "chua_du", False)
        cx.p.unlink()
    else:  # danh mục từng chạy bản thử: bảng quan_sat và xác nhận tu_vang bị bỏ qua, không bị xóa
        cx.p.unlink()
        _sql(cx, ("CREATE TABLE quan_sat(goc TEXT, khoa TEXT, n INTEGER, sha TEXT, luc INTEGER, truoc INTEGER, "
                  "da_nhan INTEGER, PRIMARY KEY(goc,khoa))",),
             ("INSERT INTO quan_sat SELECT goc,khoa,n,sha256,2,1,1 FROM thay",),
             ("INSERT INTO xac_nhan SELECT goc,1,'tu_vang',khoa,sha256,'{}' FROM thay",))
    # Phần ghi thêm mà lượt chép đã thấy thì được nhớ: mất là báo động, không chỉ «vắng».
    assert (cx.chep() == cx.kiem() == ((1, "chua_du", False) if ca == "them_truoc_kiem" else VANG_RIENG)) != sai
    if ca == "so_cu":
        assert _sql(cx, ("SELECT count(*),sum(da_nhan) FROM quan_sat",),
                    ("SELECT count(*) FROM xac_nhan WHERE loai='tu_vang'",)) == [[(5, 5)], [(5,)]]


@CO_SAI
def test_codex_vang_chep_co_loi(cx, sai, monkeypatch):
    """Lỗi chỉ bước chép thấy, lúc kiểm đã hết: lượt chép vẫn mã 1 và «chua_du», không phải trạng thái thứ ba."""
    assert cx.chep() == (0, "du", True)
    cx.p.unlink()
    that = goi.dong_goi

    def gia(*a, **kw):
        kq = that(*a, **kw)
        kq["loi"].append("lỗi giả")
        return kq
    with monkeypatch.context() as mp:
        mp.setattr(goi, "dong_goi", gia)
        assert (cx.chep() == (1, "chua_du", False)) != sai
    assert cx.chep() == VANG_RIENG


@CO_SAI
def test_codex_vang_khoi_phuc_va_dung_lai(cx, sai, capsys):
    assert cx.chep() == (0, "du", True)
    cx.p.unlink()
    assert cx.m.main(["--khoi-phuc", cx.khoa, "--ra", str(cx.tmp / "kp1")]) == 4  # không chắc là bản mới nhất
    assert cx.m.main(["--khoi-phuc", "codex/a/m0.jsonl", "--ra", str(cx.tmp / "kp2")]) == 0
    capsys.readouterr()
    ma = cx.m.main(["--dung-lai-chi-muc", "--ra", str(cx.lv / "d.db")])
    ra = capsys.readouterr().out
    assert (ma == 0 and '"trang_thai": "du_tru_codex_vang"' in ra and '"day_du": false' in ra
            and "trừ 1 phiên Codex" in ra and "Thử lại" not in ra) != sai


def cac_goi(k):
    return sorted(x.name for x in k.thu_muc_goi.glob("*.tar.*"))


def noi_dung_goi(duong):
    """{khóa: byte} của một gói, đọc RIÊNG gói đó (không cần tệp nào khác)."""
    with tarfile.open(duong, "r:*") as t:
        return {m.name: t.extractfile(m).read() for m in t.getmembers() if m.name != goi.TEN_MANIFEST_TRONG}


def danh_muc_tep(k):
    p = k.lv / goi.TEN_DANH_MUC
    if not p.exists():
        return {}
    with sqlite3.connect(p) as c:
        return {r[0]: r[1:] for r in c.execute("SELECT khoa,sha256,goi,dang_ghi FROM tep")}


def kiem(k, **kw):
    return goi.kiem(k.nguon, k.drive, k.lv, **kw)


# ================================================================ lượt đầu, lượt tăng thêm, gói tự đứng được
def test_luot_dau_va_tang_them(k):
    dat(k.p, b"A1\n", T0)
    kq = k.chay()
    assert kq["tep_vao_goi"] == 1 and len(cac_goi(k)) == 1 and not kq["loi"]
    (g1,) = cac_goi(k)
    assert (k.thu_muc_goi / goi.ten_manifest(g1)).exists()
    assert k.chay()["can_xet"] == 0  # danh mục khớp: vẫn băm, không chụp lại
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    dat(k.q, b"B1\n", T0)
    kq = k.chay()
    assert kq["tep_vao_goi"] == 2 and len(cac_goi(k)) == 2
    g2 = next(x for x in cac_goi(k) if x != g1)
    # MỖI gói tự đứng được: bản đầy đủ của từng tệp, không phụ thuộc gói trước
    assert noi_dung_goi(k.thu_muc_goi / g1) == {"claude/a/s.jsonl": b"A1\n"}
    assert noi_dung_goi(k.thu_muc_goi / g2) == {"claude/a/s.jsonl": b"A1\nA2\n", "claude/a/t.jsonl": b"B1\n"}
    m = json.loads((k.thu_muc_goi / goi.ten_manifest(g2)).read_text("utf-8"))
    assert m["sha256"] == hashlib.sha256((k.thu_muc_goi / g2).read_bytes()).hexdigest()
    assert {x["khoa"]: x["sha256"] for x in m["tep"]}["claude/a/s.jsonl"] == hashlib.sha256(b"A1\nA2\n").hexdigest()
    dc = kiem(k)
    assert not any(dc[x] for x in ("goi_thieu", "goi_hong", "manifest_loi", "mat_chua_luu", "chua_luu"))
    assert not list(k.drive.rglob("*.tam"))


@sai_co_y
def test_sai_goi_sau_chi_co_phan_noi(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    k.chay()
    moi = max((k.thu_muc_goi / x for x in cac_goi(k)), key=lambda p: json.loads(
        (k.thu_muc_goi / goi.ten_manifest(p.name)).read_text("utf-8"))["luc_ns"])
    assert noi_dung_goi(moi)["claude/a/s.jsonl"] == b"A2\n"  # mong (sai): gói sau chỉ có phần nối


# ================================================================ tệp đang ghi dở
def test_dang_ghi_cat_dong_cuoi(k):
    dat(k.p, b'{"a":1}\n{"a":2}\n{"a":')  # vừa ghi, dòng cuối chưa xong
    kq = k.chay()
    assert kq["tep_vao_goi"] == kq["tep_dang_ghi"] == 1
    (g,) = cac_goi(k)
    assert noi_dung_goi(k.thu_muc_goi / g) == {"claude/a/s.jsonl": b'{"a":1}\n{"a":2}\n'}
    m = json.loads((k.thu_muc_goi / goi.ten_manifest(g)).read_text("utf-8"))
    assert m["tep"][0]["dang_ghi"] is True and danh_muc_tep(k)["claude/a/s.jsonl"][2] == 1
    kq = k.chay()  # không đổi gì: xét lại (lần trước chụp khi đang ghi) nhưng không đóng gói lại
    assert kq["can_xet"] == 1 and kq["tep_vao_goi"] == 0 and len(cac_goi(k)) == 1
    dat(k.p, b'{"a":1}\n{"a":2}\n{"a":3}\n', T0)  # ghi xong, đã yên
    kq = k.chay()
    assert kq["tep_vao_goi"] == 1 and kq["tep_dang_ghi"] == 0 and danh_muc_tep(k)["claude/a/s.jsonl"][2] == 0
    assert k.chay()["can_xet"] == 0


@sai_co_y
def test_sai_dang_ghi_lay_ca_dong_do(k):
    dat(k.p, b'{"a":1}\n{"a":')
    k.chay()
    (g,) = cac_goi(k)
    assert noi_dung_goi(k.thu_muc_goi / g)["claude/a/s.jsonl"].endswith(b'{"a":')  # mong (sai)


def test_dang_ghi_chua_co_dong_nao(k):
    dat(k.p, b'{"a":')
    kq = k.chay()
    assert kq["tep_vao_goi"] == 0 and not kq["loi"] and cac_goi(k) == []


def test_tep_rong_da_yen_van_luu(k):
    dat(k.p, b"", T0)
    kq = k.chay()
    assert kq["tep_vao_goi"] == 1 and kiem(k)["chua_luu"] == [] and k.chay()["can_xet"] == 0


@sai_co_y
def test_sai_tep_rong_bi_bo_qua(k):
    dat(k.p, b"", T0)
    k.chay()
    assert kiem(k)["chua_luu"] == ["claude/a/s.jsonl"]  # mong (sai): tệp rỗng không bao giờ được lưu


def test_tep_yen_lay_ca_dong_cuoi(k):
    dat(k.p, b'{"a":1}\n{"a":', T0)  # phiên đã tắt từ lâu, dòng cuối dở: vẫn lưu đủ byte
    k.chay()
    (g,) = cac_goi(k)
    assert noi_dung_goi(k.thu_muc_goi / g)["claude/a/s.jsonl"] == b'{"a":1}\n{"a":'


# ================================================================ gói hỏng, sha lệch, thiếu gói
def _hong(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    p = k.thu_muc_goi / g
    b = bytearray(p.read_bytes())
    b[-5] ^= 0xFF  # Drive làm hỏng gói, cùng cỡ
    st = p.stat()
    p.write_bytes(bytes(b))
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))  # giữ cả mtime: chỉ đọc sha mới thấy
    return g


def test_goi_hong_sha_lech(k):
    g = _hong(k)
    dc = kiem(k)
    assert [x.split(":")[0] for x in dc["goi_hong"]] == [g]
    ma, _ = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra.jsonl"))
    assert ma == 1  # không khôi phục từ gói sai sha256
    assert goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)["goi_loi"]


@sai_co_y
def test_sai_goi_hong_khong_bao(k):
    _hong(k)
    assert kiem(k)["goi_hong"] == []  # mong (sai)


def test_goi_bi_doi_thi_dong_goi_lai(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    p = k.thu_muc_goi / g
    dat(p, b"rac" + p.read_bytes()[3:])  # Drive thay nội dung, mtime đổi
    kq = k.chay()
    assert kq["goi_mat"] == [g] and kq["tep_vao_goi"] == 1 and p.read_bytes()[:3] == b"rac"  # không đè gói cũ
    assert len(cac_goi(k)) == 2


def _thieu(k):
    dat(k.p, b"A1\n", T0)
    dat(k.q, b"B1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    (k.thu_muc_goi / g).unlink()  # gói mất (ngoài công cụ)
    k.q.unlink()  # và máy đã xóa t.jsonl: chỉ còn trong gói đã mất
    return g


def test_thieu_goi(k):
    g = _thieu(k)
    dc = kiem(k)
    assert dc["goi_thieu"] == [g] and dc["mat_chua_luu"] == ["claude/a/t.jsonl"]
    assert dc["chua_co_ban"] == ["claude/a/s.jsonl"]  # bản duy nhất ở gói đã mất
    kq = k.chay()  # đóng gói lại tệp còn trên máy
    assert kq["goi_mat"] == [g] and kq["tep_vao_goi"] == 1
    dc = kiem(k)
    assert dc["chua_luu"] == [] and dc["mat_chua_luu"] == ["claude/a/t.jsonl"]  # vẫn báo động phần đã mất


@sai_co_y
def test_sai_thieu_goi_khong_bao(k):
    _thieu(k)
    assert kiem(k)["goi_thieu"] == []  # mong (sai)


def _manifest_sai_sha(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    pm = k.thu_muc_goi / goi.ten_manifest(g)
    pm.write_text(json.dumps(dict(json.loads(pm.read_text("utf-8")), sha256="0" * 64)), "utf-8")


def test_manifest_ngoai_lech_van_khoi_phuc_theo_ban_trong(k):
    _manifest_sai_sha(k)
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))[0] == 4 and (k.tmp / "ra").read_bytes() == b"A1\n"
    assert kiem(k)["manifest_loi"]


@sai_co_y
def test_sai_manifest_ngoai_sai_chan_khoi_phuc(k):
    _manifest_sai_sha(k)
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))[0] == 1  # mong (sai): bản phụ chặn bản chuẩn


def test_manifest_lech(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    pm = k.thu_muc_goi / goi.ten_manifest(g)
    m = json.loads(pm.read_text("utf-8"))
    pm.write_text(json.dumps(dict(m, sha256="0" * 64)), "utf-8")
    assert kiem(k)["manifest_loi"]


# ================================================================ tệp bị máy xóa mà chưa lưu: báo động
def test_mat_chua_luu(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    k.chay()
    k.p.unlink()  # đã lưu rồi mới xóa: không báo động
    assert kiem(k)["mat_chua_luu"] == []
    dat(k.q, b"B1\n", T0)
    monkeypatch.setattr(goi, "_dua_len", lambda *a: None)  # lượt này không đưa được gói lên
    k.chay()
    monkeypatch.undo()
    assert danh_muc_tep(k).get("claude/a/t.jsonl") is None  # danh mục chưa ghi vì gói chưa lên Drive
    k.q.unlink()
    assert kiem(k)["mat_chua_luu"] == ["claude/a/t.jsonl"]


@sai_co_y
def test_sai_mat_chua_luu_khong_bao(k, monkeypatch):
    dat(k.q, b"B1\n", T0)
    monkeypatch.setattr(goi, "_dua_len", lambda *a: None)
    k.chay()
    k.q.unlink()
    assert kiem(k)["mat_chua_luu"] == []  # mong (sai)


# ================================================================ chạy song song
def test_hai_luot_song_song_khong_de(tmp_path):
    nguon = [("claude", tmp_path / "nguon", (".jsonl",))]
    dat(tmp_path / "nguon" / "a" / "s.jsonl", b"A1\n", T0)
    rao, kq, loi = threading.Barrier(2), [], []

    def chay(i):
        rao.wait()
        try:
            kq.append(goi.dong_goi(nguon, tmp_path / "drive", tmp_path / f"lv{i}"))
        except Exception as e:  # noqa: BLE001
            loi.append(e)

    ds = [threading.Thread(target=chay, args=(i,)) for i in range(2)]
    for t in ds:
        t.start()
    for t in ds:
        t.join()
    assert not loi and all(not x["loi"] for x in kq)
    for x in kq:  # mỗi lượt đều có một gói đúng sha256 trên Drive (trùng tên thì là cùng nội dung)
        p = tmp_path / "drive" / "goi" / x["goi"]
        m = json.loads((p.parent / goi.ten_manifest(p.name)).read_text("utf-8"))
        assert hashlib.sha256(p.read_bytes()).hexdigest() == m["sha256"]


def _dong_bo(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("dong_bo_kd", THU_MUC / "dong-bo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for bien in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(bien, str(tmp_path))
    monkeypatch.setenv("BO_NHO_DRIVE", str(tmp_path / "drive" / "bo-nho"))
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path / "lv"))
    monkeypatch.setattr(m.shutil, "which", lambda _: None)
    (tmp_path / "drive").mkdir(exist_ok=True)
    return m


def _tin(chu="câu giả"):
    return (json.dumps({"type": "user", "entrypoint": "claude-desktop", "origin": {"kind": "human"},
                        "message": {"content": chu}, "timestamp": "2026-12-18T03:00:00Z", "uuid": "u1"},
                       ensure_ascii=False) + "\n").encode()


def test_dong_bo_khoa_mot_ban(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    dat(tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl", _tin(), T0)
    giu = m.khoa_mot_ban(tmp_path / "lv" / "dong-bo.khoa")
    try:
        assert giu and m.main([]) == 3 and m.main(["--chep"]) == 3
        assert not (tmp_path / "drive" / "bo-nho" / "goi").exists()
    finally:
        giu.close()
    assert m.main([]) == 0 and len(list((tmp_path / "drive" / "bo-nho" / "goi").glob("*.tar.*"))) == 1


@sai_co_y
def test_sai_dong_bo_khong_khoa(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    giu = m.khoa_mot_ban(tmp_path / "lv" / "dong-bo.khoa")
    try:
        assert m.main(["--chep"]) == 0  # mong (sai): lượt thứ hai vẫn chạy
    finally:
        giu.close()


# ================================================================ tắt giữa lúc ghi
def _tat_khi_doi_ten(k, monkeypatch, chi_manifest=False):
    """Máy tắt ngay trước khi đổi tên tệp tạm thành gói (hay thành manifest): không kịp dọn, không kịp «xong»."""
    doi_that, tat = an_toan._doi_ten_khong_de, []

    def ngat(tam, dich):
        ten = os.path.basename(dich)
        if ten.startswith(".bo-nho-tam") or (chi_manifest and not ten.endswith(".manifest.json")):
            return doi_that(tam, dich)
        tat.append(1)  # từ đây tiến trình đã chết: không dọn gì, không ghi gì nữa
        raise KeyboardInterrupt

    xoa_that, xong_that = an_toan._xoa_tam, an_toan.NhatKyTam.xong
    monkeypatch.setattr(an_toan, "_doi_ten_khong_de", ngat)
    monkeypatch.setattr(an_toan, "_xoa_tam", lambda p: None if tat else xoa_that(p))
    monkeypatch.setattr(an_toan.NhatKyTam, "xong", lambda self, t: None if tat else xong_that(self, t))
    with pytest.raises(KeyboardInterrupt):
        goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()


def test_tat_giua_luc_ghi_goi(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    _tat_khi_doi_ten(k, monkeypatch)
    assert cac_goi(k) == [] and len(list(k.thu_muc_goi.glob("*.tam"))) == 1
    assert danh_muc_tep(k) == {}  # danh mục chưa ghi: gói chưa lên Drive
    assert kiem(k)["chua_co_ban"] == ["claude/a/s.jsonl"]
    kq = k.chay()
    assert kq["tam_da_don"] == 1 and kq["tep_vao_goi"] == 1 and not list(k.thu_muc_goi.glob("*.tam"))
    dc = kiem(k)
    assert dc["chua_luu"] == [] and not dc["goi_hong"] and not dc["manifest_loi"]


@sai_co_y
def test_sai_tat_giua_luc_ghi_danh_muc_da_ghi(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    _tat_khi_doi_ten(k, monkeypatch)
    assert "claude/a/s.jsonl" in danh_muc_tep(k)  # mong (sai): danh mục ghi trước khi gói lên Drive


def test_tat_sau_goi_truoc_manifest(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    _tat_khi_doi_ten(k, monkeypatch, chi_manifest=True)
    (g,) = cac_goi(k)  # gói đã lên, manifest chưa: gói vẫn tự đứng được (MANIFEST.json bên trong)
    dc = kiem(k)
    assert danh_muc_tep(k) == {} and dc["goi_chua_nhan"] == [g] and dc["chua_co_ban"] == []  # gói là bằng chứng
    ma, _ = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra.jsonl"))
    assert ma == 4 and (k.tmp / "ra.jsonl").read_bytes() == b"A1\n"
    kq = k.chay()
    assert kq["goi_nhan_lai"] == [g] and kq["tep_vao_goi"] == 0 and not kq["loi"]  # nhận lại, không đóng lại
    assert danh_muc_tep(k)["claude/a/s.jsonl"][1] == g


# ================================================================ ghi chen, tệp tạm bị sửa, hết chỗ
@pytest.mark.parametrize("cung_noi_dung", [True, False])
def test_ten_goi_xuat_hien_xen_vao(k, monkeypatch, cung_noi_dung):
    dat(k.p, b"A1\n", T0)
    that, lan = an_toan._doi_ten_khong_de, []

    def chen(tam, dich):
        if not lan and os.path.basename(dich).endswith(goi.DUOI_GOI):
            lan.append(1)
            dat(Path(dich), Path(tam).read_bytes() if cung_noi_dung else b"cua ben kia")
        return that(tam, dich)

    monkeypatch.setattr(an_toan, "_doi_ten_khong_de", chen)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    (g,) = cac_goi(k)
    if cung_noi_dung:  # lượt trước đã tạo đúng gói này: coi như đã công bố
        assert not kq["loi"] and "claude/a/s.jsonl" in danh_muc_tep(k)
    else:  # không đè tệp của bên kia, không ghi danh mục
        assert kq["loi"] and (k.thu_muc_goi / g).read_bytes() == b"cua ben kia" and danh_muc_tep(k) == {}
    assert not list(k.drive.rglob("*.tam"))


def test_tam_bi_sua_truoc_khi_kiem(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    that = an_toan._bam_tep

    def bam(p):
        if an_toan.TEN_TAM.fullmatch(os.path.basename(str(p))):
            with open(p, "r+b") as f:
                f.write(b"ZZZ")
        return that(p)

    monkeypatch.setattr(an_toan, "_bam_tep", bam)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    assert kq["loi"] and "sai băm" in kq["loi"][0] and cac_goi(k) == [] and danh_muc_tep(k) == {}
    assert not list(k.drive.rglob("*.tam"))


@pytest.mark.parametrize("o", ["lam_viec", "drive"])
def test_het_cho_o(k, monkeypatch, o):
    dat(k.p, b"A1\n", T0)
    that = goi.shutil.disk_usage

    def it(p):
        u = that(p)
        thieu = (o == "drive") == (Path(p) == k.thu_muc_goi)
        return u._replace(free=10) if thieu else u

    monkeypatch.setattr(goi.shutil, "disk_usage", it)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    assert any(x.startswith("dừng:") for x in kq["loi"]) and cac_goi(k) == [] and danh_muc_tep(k) == {}
    assert all(p.name.startswith("cho-") for p in (k.lv / "lam").iterdir())  # chỉ được giữ bản chờ


@sai_co_y
def test_sai_het_cho_van_ghi(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    that = goi.shutil.disk_usage
    monkeypatch.setattr(goi.shutil, "disk_usage",  # chỉ ổ làm việc thiếu chỗ
                        lambda p: that(p)._replace(free=10) if Path(p) == k.lv / "lam" else that(p))
    goi.dong_goi(k.nguon, k.drive, k.lv)
    assert cac_goi(k) != []  # mong (sai)


def test_nguon_bi_cat_khi_dang_doc(k, monkeypatch):
    dat(k.p, b"A1\nA2\n", T0)
    monkeypatch.setattr(goi, "_KHOI", 2)
    goc_open = open

    class Cat:
        def __init__(self, f):
            self.f, self.lan = f, 0

        def read(self, n=-1):
            self.lan += 1
            if self.lan == 2:
                os.truncate(k.p, 2)
            return self.f.read(n)

        def __getattr__(self, a):
            return getattr(self.f, a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    def mo(f, m="r", *a, **kw):
        if os.path.abspath(f) == os.path.abspath(k.p) and m == "rb":
            return Cat(goc_open(f, m, buffering=0))
        return goc_open(f, m, *a, **kw)

    monkeypatch.setattr(goi, "open", mo, raising=False)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    assert kq["loi"] and cac_goi(k) == [] and not list((k.lv / "lam").iterdir())


def test_doi_ten_ghi_de_thi_dung(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    monkeypatch.setattr(an_toan, "_doi_ten_khong_de", os.replace)  # hệ thống tệp ghi đè
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    assert kq["loi"][0].startswith("dừng:") and kq["can_xet"] == 1 and cac_goi(k) == []


@sai_co_y
def test_sai_doi_ten_ghi_de_van_chep(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    monkeypatch.setattr(an_toan, "_doi_ten_khong_de", os.replace)
    assert not goi.dong_goi(k.nguon, k.drive, k.lv)["loi"]


# ================================================================ dọn tệp tạm, nhật ký
def test_don_tam_chi_xoa_tep_minh_tao(k):
    dat(k.p, b"A1\n", T0)
    k.thu_muc_goi.mkdir(parents=True)
    sot = k.thu_muc_goi / f".bo-nho-tam-{'a' * 32}.tam"
    dat(sot, b"sot")
    k.lv.mkdir()
    nk_muc(k.lv, sot, b"sot")
    la = k.thu_muc_goi / f".bo-nho-tam-{'f' * 32}.tam"  # đúng mẫu tên nhưng không có trong nhật ký
    dat(la, b"cua nguoi khac")
    doi = k.thu_muc_goi / f".bo-nho-tam-{'b' * 32}.tam"  # có trong nhật ký nhưng nội dung đã khác
    nk_muc(k.lv, doi, b"AAA")
    dat(doi, b"XYZ")
    kq = k.chay()
    assert kq["tam_da_don"] == 1 and not sot.exists() and la.exists() and doi.read_bytes() == b"XYZ"
    assert set(kiem(k)["tep_tam_tren_drive"]) == {str(la), str(doi)}


@sai_co_y
def test_sai_don_tam_xoa_ca_tep_la(k):
    dat(k.p, b"A1\n", T0)
    la = k.thu_muc_goi / f".bo-nho-tam-{'f' * 32}.tam"
    dat(la, b"x")
    k.chay()
    assert not la.exists()


def test_nhat_ky_cat_giua_ky_tu_khong_dung(k):
    dat(k.p, b"A1\n", T0)
    tam = k.thu_muc_goi / f".bo-nho-tam-{'d' * 32}.tam"
    dat(tam, b"sot")
    k.lv.mkdir(parents=True)
    nk_muc(k.lv, tam, b"sot")
    dong = json.dumps({"tam": str(k.drive / "Dự án Việt" / "x.tam"), "n": 1, "bam": "0" * 64},
                      ensure_ascii=False).encode()
    with open(k.lv / an_toan.TEN_NHAT_KY, "ab") as f:
        f.write(dong[:dong.index("Việt".encode()) + 3])  # «V», «i», rồi 1 trong 3 byte của «ệ»
    kq = k.chay()
    assert not kq["loi"] and kq["tam_da_don"] == 1 and not tam.exists() and cac_goi(k)
    assert any("không kiểm được" in x for x in kq["canh_bao"])
    assert not k.chay()["loi"]


@sai_co_y
def test_sai_nhat_ky_cat_giua_ky_tu_lam_dung(k):
    dat(k.p, b"A1\n", T0)
    k.lv.mkdir(parents=True)
    dong = json.dumps({"tam": "Dự án Việt"}, ensure_ascii=False).encode()
    with open(k.lv / an_toan.TEN_NHAT_KY, "ab") as f:
        f.write(dong[:dong.index("Việt".encode()) + 3])
    try:
        k.chay()
        dung = False
    except UnicodeDecodeError:
        dung = True
    assert dung  # mong (sai)


def test_nhat_ky_lien_ket_cung_bi_tu_choi(k):
    dat(k.p, b"A1\n", T0)
    goc = k.tmp / "settings.json"
    dat(goc, b'{"cleanupPeriodDays": 3650}')
    k.lv.mkdir(parents=True)
    os.link(goc, k.lv / an_toan.TEN_NHAT_KY)
    kq = k.chay()
    assert cac_goi(k) == [] and any("liên kết" in x for x in kq["loi"])
    assert goc.read_bytes() == b'{"cleanupPeriodDays": 3650}'


# ================================================================ khôi phục
def test_khoi_phuc(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    k.chay()
    ra = k.tmp / "ra.jsonl"
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(ra), lam_viec=k.lv)[0] == 0 and ra.read_bytes() == b"A1\nA2\n"  # bản mới nhất
    cu = min(cac_goi(k), key=lambda t: json.loads((k.thu_muc_goi / goi.ten_manifest(t)).read_text("utf-8"))["luc_ns"])
    ra2 = k.tmp / "ra2.jsonl"
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(ra2), cu, lam_viec=k.lv)[0] == 0 and ra2.read_bytes() == b"A1\n"
    with pytest.raises(FileExistsError):  # --ra đã có: từ chối, không đè
        goi.khoi_phuc(k.drive, "s.jsonl", str(ra))
    assert ra.read_bytes() == b"A1\nA2\n"
    dat(k.q, b"B1\n", T0)
    k.chay()
    assert goi.khoi_phuc(k.drive, "claude/a/", str(k.tmp / "ra3"))[0] == 2  # mơ hồ: cần đúng 1


# ================================================================ dựng lại chỉ mục chỉ từ các gói
def _tin_cl(chu, uid, ts="2026-12-18T03:00:00Z"):
    return (json.dumps({"type": "user", "entrypoint": "cli", "uuid": uid, "timestamp": ts,
                        "message": {"role": "user", "content": chu}}, ensure_ascii=False) + "\n").encode()


def test_dung_lai_chi_muc_tu_goi(k):
    dat(k.p, _tin_cl("câu một giả", "u1"), T0)
    k.chay(lich=["prompt lịch giả"])
    dat(k.p, _tin_cl("câu hai giả", "u2"), T0 + 10**9)  # phiên bị viết lại: bản mới không còn câu một
    dat(k.q, _tin_cl("prompt lịch giả", "u3"), T0)
    k.chay(lich=["prompt lịch giả"])
    k.p.unlink()
    k.q.unlink()  # máy mất hết nguồn
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert sorted(u for u, in db.execute("SELECT uuid FROM tin")) == ["u1", "u2"]  # u3 là prompt lịch: lọc
    assert kq["goi"] == 2 and not kq["goi_loi"] and kq["nghi_lot"] == 0
    with pytest.raises(FileExistsError):
        goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert not [x for x in (k.lv / "lam").iterdir()]


@sai_co_y
def test_sai_dung_lai_chi_lay_goi_moi_nhat(k):
    dat(k.p, _tin_cl("câu một giả", "u1"), T0)
    k.chay()
    dat(k.p, _tin_cl("câu hai giả", "u2"), T0 + 10**9)
    k.chay()
    goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert [u for u, in db.execute("SELECT uuid FROM tin")] == ["u2"]  # mong (sai): mất câu ở bản cũ


# ================================================================ bản .n-/.v- cũ trên Drive: không đụng, chỉ liệt kê
def test_ban_cu_khong_dung_chi_liet_ke(k):
    cu = {k.drive / "hoi-thoai" / "claude" / "a" / "s.jsonl": b"A1\n",
          k.drive / "hoi-thoai" / "claude" / "a" / "s.jsonl.v-0123abcd": b"A1\nA2\n",
          k.drive / "hoi-thoai" / "claude" / "a" / "s.jsonl.n-3-89abcdef": b"A2\n"}
    for p, b in cu.items():
        dat(p, b)
    dat(k.p, b"A1\n", T0)
    k.chay()
    assert all(p.read_bytes() == b for p, b in cu.items())
    dc = kiem(k)
    assert (dc["doan_noi_cu"], dc["doan_noi_cu_byte"], dc["ban_v_cu"], dc["ban_v_cu_byte"]) == (1, 3, 1, 6)
    assert dc["thu_muc_ban_cu"] == [str(k.drive / "hoi-thoai" / "claude" / "a")]


# ================================================================ danh mục gắn với gốc Drive
def test_doi_goc_drive_danh_muc_trong(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    b = k.tmp / "drive-b"
    assert goi.kiem(k.nguon, b, k.lv)["chua_co_ban"] == ["claude/a/s.jsonl"]
    kq = goi.dong_goi(k.nguon, b, k.lv)
    assert kq["tep_vao_goi"] == 1 and goi.kiem(k.nguon, b, k.lv)["chua_luu"] == []
    assert k.chay()["can_xet"] == 0  # danh mục của A vẫn dùng được cho A


@sai_co_y
def test_sai_doi_goc_drive_dung_danh_muc_cu(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    assert goi.dong_goi(k.nguon, k.tmp / "drive-b", k.lv)["can_xet"] == 0  # mong (sai)


# ================================================================ dong-bo: các chế độ
def test_dong_bo_dau_cuoi(tmp_path, monkeypatch, capsys):
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl"
    dat(p, _tin(), T0)
    assert m.main(["--kiem"]) == 1  # chưa có bản nào: dữ liệu chưa được bảo vệ
    assert m.main([]) == 0
    capsys.readouterr()
    assert m.main(["--kiem"]) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[0])["chua_luu"] == 0
    assert m.main(["--khoi-phuc", "s.jsonl", "--ra", str(tmp_path / "kp.jsonl")]) == 0
    assert (tmp_path / "kp.jsonl").read_bytes() == _tin()
    assert m.main(["--dung-lai-chi-muc", "--ra", str(tmp_path / "lv" / "dung-lai.db")]) == 0
    p.unlink()
    assert m.main(["--kiem"]) == 1  # nguồn vắng dù có bản đã lưu
    assert not (tmp_path / "drive" / "bo-nho" / "chi-muc").exists()  # không chép chỉ mục lên Drive nữa


def test_dong_bo_kiem_bao_dong_tra_1(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    dat(tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl", _tin(), T0)
    assert m.main([]) == 0
    for g in (tmp_path / "drive" / "bo-nho" / "goi").glob("*.tar.*"):
        g.unlink()
    assert m.main(["--kiem"]) == 1


def test_dong_bo_dung_lai_ngoai_lam_viec_bi_tu_choi(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        m.main(["--dung-lai-chi-muc", "--ra", str(tmp_path / "drive" / "bo-nho" / "x.db")])
    assert not (tmp_path / "drive" / "bo-nho" / "x.db").exists()


# ================================================================ settings.json: CHỈ ĐỌC
@pytest.mark.parametrize("noi_dung,muc,dat_", [
    (None, 3650, False), (b'{"cleanupPeriodDays": 30}', 3650, False), (b'{"cleanupPeriodDays": 3650}', 3650, True),
    (b'{"cleanupPeriodDays": true}', 1, False), (b'{"cleanupPeriodDays": "3650"}', 3650, False),
    (b'{"a": 1,', 3650, False), (b"[1]", 3650, False), (b'\xef\xbb\xbf{"cleanupPeriodDays": 9999}', 3650, True),
])
def test_kiem_giu_phien_chi_doc(tmp_path, noi_dung, muc, dat_):
    s = tmp_path / ".claude" / "settings.json"
    s.parent.mkdir()
    if noi_dung is not None:
        s.write_bytes(noi_dung)
    truoc = anh(tmp_path)
    kq = cau_hinh_claude.kiem_thoi_han(s, muc)
    assert kq["dat"] is dat_ and (kq["canh_bao"] is None) is dat_
    assert anh(tmp_path) == truoc and s.exists() == (noi_dung is not None)


def test_dong_bo_kiem_giu_phien(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    s = tmp_path / ".claude" / "settings.json"
    s.parent.mkdir(parents=True)
    s.write_text('{"env": {"A": "1"}, "cleanupPeriodDays": 30}', "utf-8")
    truoc = anh(tmp_path / ".claude")
    assert m.main(["--kiem-giu-phien"]) == 1
    assert m.main(["--kiem-giu-phien", "20"]) == 0
    with pytest.raises(SystemExit):
        m.main(["--giu-phien", "3650"])  # lệnh ghi đã bỏ
    assert m.main([]) == 0  # lượt đồng bộ thường chỉ cảnh báo
    tt = json.loads((tmp_path / "lv" / "trang-thai.json").read_text("utf-8"))
    assert "nhỏ hơn 3650" in tt["canh_bao_giu_phien"]
    assert anh(tmp_path / ".claude") == truoc


def test_settings_chua_co_khong_bi_tao(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    assert m.main(["--kiem-giu-phien"]) == 1
    assert m.main([]) == 0
    assert not (tmp_path / ".claude" / "settings.json").exists()


@sai_co_y
def test_sai_true_duoc_coi_la_1_ngay(tmp_path):
    s = tmp_path / "settings.json"
    s.write_text('{"cleanupPeriodDays": true}', "utf-8")
    assert cau_hinh_claude.kiem_thoi_han(s, 1)["dat"]


# ================================================================ SỬA THEO PHẢN BIỆN (hướng C)
# ---- [NẶNG] lỗi giữa lúc ghi một mục vào tar: bỏ CẢ gói, danh mục không đổi
def _loi_giua_addfile(k, monkeypatch):
    dat(k.p, b"A1\n" * 100, T0)
    dat(k.q, b"B1\n" * 100, T0)
    that, lan = goi._DocGioiHan.readinto, []

    def doc(self, b):
        lan.append(1)
        if len(lan) == 2:  # mục đầu đã có đầu mục trong tar, đang chép dữ liệu thì ổ D: lỗi
            raise OSError(28, "ổ đầy (giả)")
        return that(self, b)

    monkeypatch.setattr(goi._DocGioiHan, "readinto", doc)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    return kq


def test_loi_giua_addfile_bo_ca_goi(k, monkeypatch):
    kq = _loi_giua_addfile(k, monkeypatch)
    assert any("bỏ cả gói" in x for x in kq["loi"]) and cac_goi(k) == [] and danh_muc_tep(k) == {}
    assert all(p.name.startswith("cho-") for p in (k.lv / "lam").iterdir())  # chỉ được giữ bản chờ
    kq = k.chay()
    assert kq["tep_vao_goi"] == 2 and not kq["loi"]
    for x in ("s.jsonl", "t.jsonl"):
        ra = k.tmp / f"kp-{x}"
        assert goi.khoi_phuc(k.drive, f"claude/a/{x}", str(ra), lam_viec=k.lv)[0] == 0


@sai_co_y
def test_sai_loi_giua_addfile_van_ghi_danh_muc(k, monkeypatch):
    _loi_giua_addfile(k, monkeypatch)
    assert danh_muc_tep(k)  # mong (sai): danh mục ghi các tệp đứng sau mục hỏng


def test_kiem_tar_cuc_bo_truoc_khi_dua_len(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    that = goi.chup

    def chup(*a):
        p, n, sha, st, sau, dg = that(*a)
        return p, n, "0" * 64, st, sau, dg  # manifest ghi sai sha256 của mục

    monkeypatch.setattr(goi, "chup", chup)
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    assert any("không khớp manifest" in x for x in kq["loi"]) and cac_goi(k) == [] and danh_muc_tep(k) == {}


# ---- [VỪA] gói chỉ đổi mtime (nội dung y nguyên): không coi là mất; kiểm tra theo bảng muc
def _chi_doi_mtime(k):
    dat(k.p, b"A1\n", T0)
    dat(k.q, b"B1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    k.q.unlink()
    p = k.thu_muc_goi / g
    os.utime(p, ns=(T0, T0))  # Drive làm tròn/đổi mtime
    return g


def test_goi_chi_doi_mtime_khong_mat(k):
    _chi_doi_mtime(k)
    kq = k.chay()
    assert kq["goi_mat"] == [] and kq["tep_vao_goi"] == 0 and len(cac_goi(k)) == 1
    dc = kiem(k)
    assert dc["mat_chua_luu"] == [] and dc["goi_hong"] == [] and dc["chua_luu"] == []
    assert k.chay()["goi_mat"] == []


@sai_co_y
def test_sai_goi_chi_doi_mtime_bi_coi_la_mat(k):
    _chi_doi_mtime(k)
    assert k.chay()["goi_mat"]  # mong (sai)


def test_chi_cap_nhat_van_tinh_da_luu_qua_muc(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    os.utime(k.p, ns=(T0 + 10**9, T0 + 10**9))  # chỉ chạm mtime: nội dung y nguyên
    kq = k.chay()
    assert kq["chi_cap_nhat"] == 1 and kq["tep_vao_goi"] == 0
    k.p.unlink()
    assert kiem(k)["mat_chua_luu"] == []


def _goi_vang_tam_roi_ve(k):
    """Gói P1 tạm vắng (Drive đồng bộ chậm) -> lượt sau đóng lại vào P2 cùng trạng thái nguồn; P1 về lại; P2 hỏng."""
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g1,) = cac_goi(k)
    p1 = k.thu_muc_goi / g1
    tam = k.tmp / "vang"
    os.rename(p1, tam)  # ngoài công cụ
    k.chay()
    os.rename(tam, p1)
    (g2,) = [x for x in cac_goi(k) if x != g1]
    p2 = k.thu_muc_goi / g2
    b = bytearray(p2.read_bytes())
    b[-5] ^= 0xFF
    st = p2.stat()
    p2.write_bytes(bytes(b))
    os.utime(p2, ns=(st.st_atime_ns, st.st_mtime_ns))


def test_kiem_tra_bang_muc_goi_cu_con_tot(k):
    _goi_vang_tam_roi_ve(k)
    dc = kiem(k)
    assert dc["goi_hong"] and dc["chua_luu"] == []  # P1 còn tốt và chứa đúng trạng thái nguồn này
    k.p.unlink()
    assert kiem(k)["mat_chua_luu"] == []


@sai_co_y
def test_sai_kiem_chi_tin_bang_tep(k):
    _goi_vang_tam_roi_ve(k)
    assert kiem(k)["chua_luu"] == ["claude/a/s.jsonl"]  # mong (sai): bỏ qua gói cũ còn tốt


# ---- [VỪA] gói lạc bị cụt (không manifest ngoài): không làm hỏng dựng lại chỉ mục, khôi phục, kiểm
def _goi_lac_cut(k):
    dat(k.p, _tin_cl("câu một giả", "u1"), T0)
    k.chay()
    (g,) = cac_goi(k)
    goc = k.thu_muc_goi / g
    lac = k.thu_muc_goi / ("20991231-235959-" + "a" * 12 + goi.DUOI_GOI)
    dat(lac, goc.read_bytes()[:len(goc.read_bytes()) // 2])  # gói lạc cụt, không có manifest ngoài
    return lac


def test_goi_lac_cut_khong_chan(k):
    lac = _goi_lac_cut(k)
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["goi"] == 1 and kq["so_tin_anh"] == 1 and any(lac.name in x for x in kq["goi_loi"])
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra.jsonl"))[0] in (0, 4)
    dc = kiem(k)
    assert any(lac.name in x for x in dc["goi_hong"])


@sai_co_y
def test_sai_goi_lac_cut_chan_dung_lai(k):
    _goi_lac_cut(k)
    try:
        goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
        chan = False
    except EOFError:
        chan = True
    assert chan  # mong (sai)


# ---- [NHẸ] bản chụp khi đang ghi rồi máy xóa: báo mất phần đuôi dòng dở
def test_mat_duoi_dang_ghi(k):
    dat(k.p, b'{"a":1}\n{"a":')
    k.chay()
    k.p.unlink()
    dc = kiem(k)
    assert dc["mat_duoi_dang_ghi"] == ["claude/a/s.jsonl"] and dc["mat_chua_luu"] == []


# ---- [NHẸ] danh mục mất mà Drive có gói: báo động
@pytest.mark.parametrize("nguoc", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_nhan_vang(k, nguoc, monkeypatch):
    cli = _dong_bo(k.tmp, monkeypatch)
    k.drive = k.drive / "kho"
    monkeypatch.setattr(cli, "CauHinh", lambda: SimpleNamespace(nguon=k.nguon, drive=k.drive, lam_viec=k.lv))
    dat(k.p, b"A1\n", T0)
    goi.dong_goi(k.nguon, k.drive, k.lv)
    key = "claude/a/s.jsonl"
    with pytest.raises(ValueError):
        goi.xac_nhan(k.nguon, k.drive, k.lv, key, "còn nguồn")
    k.p.unlink()
    assert kiem(k)["nguon_vang"] == [key]
    assert cli.main(["--xac-nhan-vang", key, "--ly-do", "đã lưu"]) == 0
    assert kiem(k)["day_du"]
    dat(k.p, b"A1\nA2\n", T0)
    goi.dong_goi(k.nguon, k.drive, k.lv)
    k.p.unlink()
    assert (kiem(k)["nguon_vang"] == [key]) != nguoc


@pytest.mark.parametrize("nguoc", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_nhan_lich_su_kho(k, nguoc):
    dat(k.p, b"A1\n", T0)
    k.chay()
    with pytest.raises(ValueError):
        goi.xac_nhan(k.nguon, k.drive, k.lv, None, "không có báo động")
    db = k.lv / goi.TEN_DANH_MUC
    db.unlink()
    k.chay()
    assert kiem(k)["danh_muc_trong"]
    goi.xac_nhan(k.nguon, k.drive, k.lv, None, "đã so")
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT ly_do FROM xac_nhan").fetchall() == [("đã so",)]
    assert kiem(k)["day_du"] != nguoc


@pytest.mark.parametrize("nguoc", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_nhan_lich_su_kho_cli(k, nguoc, monkeypatch):
    cli = _dong_bo(k.tmp, monkeypatch)
    k.drive = k.drive / "kho"
    monkeypatch.setattr(cli, "CauHinh", lambda: SimpleNamespace(nguon=k.nguon, drive=k.drive, lam_viec=k.lv))
    dat(k.p, b"A1\n", T0)
    goi.dong_goi(k.nguon, k.drive, k.lv)
    db = k.lv / goi.TEN_DANH_MUC
    db.unlink()
    goi.dong_goi(k.nguon, k.drive, k.lv)
    assert kiem(k)["danh_muc_trong"]
    assert cli.main(["--da-doi-chieu-lich-su", "--ly-do", "đã so qua cli"]) == 0
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT loai, ly_do FROM xac_nhan").fetchall() == [("lich_su", "đã so qua cli")]
    assert kiem(k)["day_du"] != nguoc


@pytest.mark.parametrize("nguoc", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_doi_so_xac_nhan(k, nguoc, monkeypatch):
    cli = _dong_bo(k.tmp, monkeypatch)
    cac_loi = [
        ["--xac-nhan-vang", "claude/a/s.jsonl"],
        ["--da-doi-chieu-lich-su"],
        ["--xac-nhan-vang", "claude/a/s.jsonl", "--ly-do", "x", "--kiem"],
        ["--da-doi-chieu-lich-su", "--ly-do", "x", "--chep"],
        ["--xac-nhan-vang", "claude/a/s.jsonl", "--da-doi-chieu-lich-su", "--ly-do", "x"],
        ["--ly-do", "x"],
    ]
    chan = 0
    for argv in cac_loi:
        try:
            cli.main(argv)
        except SystemExit as e:
            if e.code == 2:
                chan += 1
    assert (chan == len(cac_loi)) != nguoc


@pytest.mark.parametrize("nguoc", [False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def test_kiem_goi_y_xac_nhan(k, nguoc, monkeypatch, capsys):
    cli = _dong_bo(k.tmp, monkeypatch)
    k.drive = k.drive / "kho"
    monkeypatch.setattr(cli, "CauHinh", lambda: SimpleNamespace(nguon=k.nguon, drive=k.drive, lam_viec=k.lv))
    dat(k.p, b"A1\n", T0)
    goi.dong_goi(k.nguon, k.drive, k.lv)
    k.p.unlink()
    assert cli.main(["--kiem"]) == 1
    out1 = capsys.readouterr().out
    dl1 = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "d1.db"), k.nguon)
    (k.lv / goi.TEN_DANH_MUC).unlink()
    goi.dong_goi(k.nguon, k.drive, k.lv)
    assert cli.main(["--kiem"]) == 1
    out2 = capsys.readouterr().out
    dl2 = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "d2.db"), k.nguon)
    ok = (
        "--xac-nhan-vang" in out1
        and "--da-doi-chieu-lich-su" in out2
        and any(x.startswith("nguon_vang:") for x in dl1["can_xu_ly_tay"])
        and not any(x.startswith("nguon_vang:") for x in dl1["can_thu_lai"])
        and any(x.startswith("danh_muc_trong:") for x in dl2["can_xu_ly_tay"])
        and not any(x.startswith("danh_muc_trong:") for x in dl2["can_thu_lai"])
    )
    assert ok != nguoc


def test_danh_muc_mat_bao_dong(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (k.lv / goi.TEN_DANH_MUC).unlink()
    assert kiem(k)["danh_muc_trong"]


@sai_co_y
def test_sai_danh_muc_mat_khong_bao(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (k.lv / goi.TEN_DANH_MUC).unlink()
    assert not kiem(k)["danh_muc_trong"]  # mong (sai)


# ---- [NHẸ] khôi phục: khóa đúng được ưu tiên (.jsonl và .jsonl.zst); gói mới hỏng thì lùi gói cũ; không để
# lại tệp sai
def test_khoi_phuc_khoa_dung_uu_tien(tmp_path):
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    dat(tmp_path / "n" / "r.jsonl", b"J\n", T0)
    from compression import zstd
    dat(tmp_path / "n" / "r.jsonl.zst", zstd.compress(b"Z"), T0)
    goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    ra = tmp_path / "ra"
    assert goi.khoi_phuc(tmp_path / "drive", "codex/r.jsonl", str(ra), lam_viec=tmp_path / "lv")[0] == 0 and ra.read_bytes() == b"J\n"


def test_khoi_phuc_lui_goi_cu_khi_goi_moi_hong(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    k.chay()
    ds = _theo_thu_tu(k)
    moi = Path(ds[-1])
    b = bytearray(moi.read_bytes())
    b[-5] ^= 0xFF
    moi.write_bytes(bytes(b))
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))
    assert ma == 4 and (k.tmp / "ra").read_bytes() == b"A1\n" and "không phải bản mới nhất" in tb
    cu = Path(ds[0])
    b = bytearray(cu.read_bytes())
    b[-5] ^= 0xFF
    cu.write_bytes(bytes(b))
    ma, _ = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra2"))
    assert ma == 1 and not (k.tmp / "ra2").exists() and not list(k.tmp.glob(".bo-nho-tam-*"))


@sai_co_y
def test_sai_khoi_phuc_khong_lui(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    k.chay()
    moi = Path(_theo_thu_tu(k)[-1])
    b = bytearray(moi.read_bytes())
    b[-5] ^= 0xFF
    moi.write_bytes(bytes(b))
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))[0] == 1  # mong (sai)


def _theo_thu_tu(k):
    """Đường các gói từ cũ tới mới (theo luc_ns của manifest trong)."""
    ds = [k.thu_muc_goi / x for x in cac_goi(k)]
    return [str(p) for p in sorted(ds, key=lambda p: goi.manifest_trong(p)["luc_ns"])]


# ---- [NHẸ] dựng lại: gói hỏng ở một chỗ vẫn dùng được các mục đọc trọn và khớp; kết quả ghi rõ chưa đủ
def _goi_cut_giua(k):
    import random
    rd = random.Random(7)
    dat(k.p, _tin_cl("câu một giả", "u1"), T0)  # tạo trước: đứng trước trong tar
    to = _tin_cl("câu hai giả", "u2") + b"".join(
        (json.dumps({"type": "progress", "x": "".join(rd.choice("abcdefghij") for _ in range(200))}) + "\n").encode()
        for _ in range(3000))
    dat(k.q, to, T0)
    k.chay()
    (g,) = cac_goi(k)
    p = k.thu_muc_goi / g
    b = p.read_bytes()
    p.write_bytes(b[:int(len(b) * 0.6)])  # gói cụt giữa tệp thứ hai


def test_dung_lai_dung_muc_tot_cua_goi_hong(k):
    _goi_cut_giua(k)
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert [u for u, in db.execute("SELECT uuid FROM tin")] == ["u1"]
    assert kq["day_du"] is False and kq["can_thu_lai"]


@sai_co_y
def test_sai_dung_lai_bo_ca_goi_hong(k):
    _goi_cut_giua(k)
    goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert [u for u, in db.execute("SELECT uuid FROM tin")] == []  # mong (sai): mất cả mục tốt


# ---- [NHẸ] khóa ngay trong dong_goi: hai lượt cùng thư mục làm việc
def test_dong_goi_tu_khoa(k):
    dat(k.p, b"A1\n", T0)
    k.lv.mkdir(parents=True)
    giu = an_toan.khoa_mot_ban(k.lv / "goi.khoa")
    try:
        kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    finally:
        giu.close()
    assert kq["loi"] and "đang chạy" in kq["loi"][0] and cac_goi(k) == []
    assert k.chay()["tep_vao_goi"] == 1


@sai_co_y
def test_sai_dong_goi_khong_khoa(k):
    dat(k.p, b"A1\n", T0)
    k.lv.mkdir(parents=True)
    giu = an_toan.khoa_mot_ban(k.lv / "goi.khoa")
    try:
        goi.dong_goi(k.nguon, k.drive, k.lv)
    finally:
        giu.close()
    assert cac_goi(k)  # mong (sai): lượt thứ hai vẫn chạy


# ================================================================ KIỂM MÙ CODEX HƯỚNG C (13 điểm)
def _drive_loi(monkeypatch):
    monkeypatch.setattr(goi, "_dua_len", lambda *a: None)  # lượt này không đưa được gói lên Drive


# ---- [1 NẶNG] trạng thái lấy từ chính dữ liệu đã chụp (tin nối giữa lúc liệt kê và lúc mở)
def _noi_giua_liet_ke_va_mo(k, monkeypatch, cong_bo_duoc):
    dat(k.p, _tin_cl("tin một", "u1"))  # đang ghi
    k.chay()
    that = goi.chi_muc.liet_ke

    def liet_ke(*a, **kw):
        ds = that(*a, **kw)
        with open(k.p, "ab") as f:  # phiên nối tin hai hoàn chỉnh sau lúc liệt kê, trước lúc mở
            f.write(_tin_cl("tin hai", "u2", "2026-12-18T03:01:00Z"))
        return ds

    monkeypatch.setattr(goi.chi_muc, "liet_ke", liet_ke)
    monkeypatch.setattr(goi, "CHUP_LAI_BYTE", 0)

    if not cong_bo_duoc:
        _drive_loi(monkeypatch)
    goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    k.p.unlink()  # nguồn bị dọn


def test_noi_giua_liet_ke_va_mo_cong_bo_loi(k, monkeypatch):
    _noi_giua_liet_ke_va_mo(k, monkeypatch, False)
    assert kiem(k)["mat_duoi_dang_ghi"] == ["claude/a/s.jsonl"]  # đã có bản ngắn hơn trong gói, thiếu phần đã thấy


def test_noi_giua_liet_ke_va_mo_cong_bo_duoc(k, monkeypatch):
    _noi_giua_liet_ke_va_mo(k, monkeypatch, True)
    dc = kiem(k)
    assert dc["mat_chua_luu"] == [] and dc["chua_co_ban"] == []
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert not kq["day_du"] and kq["so_tin_anh"] == 2  # nguồn đã dọn, gói vẫn cứu đủ tin


@sai_co_y
def test_sai_noi_giua_liet_ke_va_mo_khong_bao(k, monkeypatch):
    _noi_giua_liet_ke_va_mo(k, monkeypatch, False)
    assert kiem(k)["mat_duoi_dang_ghi"] == []  # mong (sai): tin hai mất mà kiểm báo đủ


def test_thay_ghi_truoc_thao_tac_drive(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    monkeypatch.setattr(goi, "kiem_doi_ten", lambda *a: (_ for _ in ()).throw(OSError("Drive lỗi giả")))
    kq = goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    assert kq["loi"] and cac_goi(k) == []
    k.p.unlink()
    assert kiem(k)["mat_chua_luu"] == ["claude/a/s.jsonl"]  # nguồn mới đã được ghi nhận dù Drive lỗi


# ---- [2 VỪA] đuôi chưa xuống dòng: số byte THỰC CÓ trong gói, không mặc định bằng cỡ nguồn
@pytest.mark.parametrize("duoi", [b'{"a":', b'{"type":"user","uuid":"u9"}'])  # dở; đủ JSON mà thiếu xuống dòng
def test_duoi_chua_xuong_dong_roi_mat_nguon(k, duoi):
    dat(k.p, b'{"a":1}\n')  # đang ghi
    k.chay()
    with open(k.p, "ab") as f:
        f.write(duoi)
    kq = k.chay()
    assert kq["tep_vao_goi"] == 0 and kq["chi_cap_nhat"] == 1  # phần hoàn chỉnh không đổi
    k.p.unlink()
    dc = kiem(k)
    assert dc["mat_duoi_dang_ghi"] == ["claude/a/s.jsonl"] and dc["mat_chua_luu"] == []


def test_chi_doi_mtime_khong_bao_duoi(k):
    dat(k.p, b'{"a":1}\n', T0)
    k.chay()
    os.utime(k.p, ns=(T0 + 10**9, T0 + 10**9))
    assert k.chay()["chi_cap_nhat"] == 1
    k.p.unlink()
    dc = kiem(k)
    assert dc["mat_duoi_dang_ghi"] == [] and dc["mat_chua_luu"] == []


@sai_co_y
def test_sai_duoi_chua_xuong_dong_coi_nhu_du(k):
    dat(k.p, b'{"a":1}\n')
    k.chay()
    with open(k.p, "ab") as f:
        f.write(b'{"a":')
    k.chay()
    k.p.unlink()
    assert kiem(k)["mat_duoi_dang_ghi"] == []  # mong (sai)


# ---- [3 VỪA] manifest ngoài hỏng/sai không làm mất đường tới gói lành; dùng bản trong, vẫn báo
def _hai_goi_manifest_ngoai_hong(k, kieu):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    k.chay()
    dat(k.p, _tin_cl("tin một", "u1") + _tin_cl("tin hai", "u2", "2026-12-18T03:01:00Z"), T0 + 10**9)
    k.chay()
    moi = Path(_theo_thu_tu(k)[-1])
    pm = moi.parent / goi.ten_manifest(moi.name)
    if kieu == "cut":
        pm.write_bytes(pm.read_bytes()[:1])
    elif kieu == "rong":
        pm.write_text(json.dumps(dict(json.loads(pm.read_text("utf-8")), tep=[])), "utf-8")
    else:
        pm.unlink()


@pytest.mark.parametrize("kieu", ["cut", "rong", "thieu"])
def test_manifest_ngoai_hong_dung_ban_trong(k, kieu):
    _hai_goi_manifest_ngoai_hong(k, kieu)
    ra = k.tmp / "ra"
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(ra))
    assert ma == 4 and b"tin hai" in ra.read_bytes() and "CẢNH BÁO" in tb  # bản mới nhất, không lùi
    assert kiem(k)["manifest_loi"]
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["so_tin_anh"] == 2


@sai_co_y
def test_sai_manifest_ngoai_cut_lui_ban_cu(k):
    _hai_goi_manifest_ngoai_hong(k, "cut")
    goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))
    assert b"tin hai" not in (k.tmp / "ra").read_bytes()  # mong (sai)


# ---- [4 VỪA] lỗi ổ đầu ra tách khỏi lỗi gói
def _hai_ban(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    k.chay()


def test_loi_dau_ra_khong_lui_goi(k, monkeypatch):
    _hai_ban(k)
    goc_open = open

    def mo(f, m="r", *a, **kw):
        if m == "xb" and an_toan.TEN_TAM.fullmatch(os.path.basename(str(f))):
            raise OSError(28, "ổ đầy (giả)")
        return goc_open(f, m, *a, **kw)

    monkeypatch.setattr(goi, "open", mo, raising=False)
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))
    monkeypatch.undo()
    assert ma == 1 and "LỖI ĐẦU RA" in tb and not (k.tmp / "ra").exists()
    assert not kiem(k)["goi_hong"]  # gói không hề hỏng


def test_dich_xuat_hien_xen_khi_khoi_phuc(k, monkeypatch):
    _hai_ban(k)
    that = goi._doi_ten_khong_de

    def chen(tam, dich):
        dat(Path(dich), b"cua nguoi khac")
        return that(tam, dich)

    monkeypatch.setattr(goi, "_doi_ten_khong_de", chen)
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))
    monkeypatch.undo()
    assert ma == 1 and (k.tmp / "ra").read_bytes() == b"cua nguoi khac" and not list(k.tmp.glob(".bo-nho-tam-*"))


@sai_co_y
def test_sai_loi_dau_ra_lui_ve_ban_cu(k, monkeypatch):
    _hai_ban(k)
    goc_open, lan = open, []

    def mo(f, m="r", *a, **kw):
        if m == "xb" and an_toan.TEN_TAM.fullmatch(os.path.basename(str(f))) and not lan:
            lan.append(1)
            raise OSError(28, "ổ đầy (giả)")
        return goc_open(f, m, *a, **kw)

    monkeypatch.setattr(goi, "open", mo, raising=False)
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))[0] == 0  # mong (sai): lùi về bản cũ


# ---- [5 VỪA] dựng lại đối chiếu danh mục, gom lỗi đọc: chưa đủ thì nói rõ, mã khác 0
def test_dung_lai_goi_tam_vang(k):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    k.chay()
    (g,) = cac_goi(k)
    os.rename(k.thu_muc_goi / g, k.tmp / "vang")  # đồng bộ chưa về
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["day_du"] is False and kq["goi_thieu"] == [g]


def test_dung_lai_loi_doc_tep_giai_ra(k, monkeypatch):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    k.chay()
    monkeypatch.setattr(chi_muc, "doc_claude", lambda *a: (_ for _ in ()).throw(PermissionError(13, "khóa giả")))
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["day_du"] is False and kq["loi_doc"]


def test_dung_lai_zst_cut(tmp_path, monkeypatch):
    from compression import zstd
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    dat(tmp_path / "n" / "r.jsonl.zst", zstd.compress(b'{"type":"session_meta"}\n' * 50)[:8], T0)
    luot = goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    assert luot["loi"] and luot["goi"]  # cụt đã đứng yên: lưu nguyên byte, vẫn báo lỗi
    kq = goi.dung_lai_chi_muc(tmp_path / "drive", tmp_path / "lv", str(tmp_path / "lv" / "moi.db"), nguon)
    assert not kq["day_du"] and kq["loi_doc"]


@sai_co_y
def test_sai_dung_lai_goi_vang_bao_du(k):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    k.chay()
    (g,) = cac_goi(k)
    os.rename(k.thu_muc_goi / g, k.tmp / "vang")
    assert goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)["day_du"]  # mong (sai)


# ---- [6 VỪA] hai bản khác nội dung cùng khóa, cùng cỡ + mtime: dựng lại đọc cả hai
def _cung_co_khac_noi_dung(k):
    m = time.time_ns()  # trong cửa sổ đang ghi
    dat(k.p, _tin_cl("tin AAAA", "uA"), m)
    k.chay()
    dat(k.p, _tin_cl("tin BBBB", "uB"), m)  # viết lại: cùng cỡ, cùng mtime, khác nội dung
    k.chay()
    dat(k.p, _tin_cl("tin BBBB", "uB"), m)  # bản thứ ba trùng nội dung: không thêm gói
    k.chay()


def test_dung_lai_hai_ban_cung_stat(k):
    _cung_co_khac_noi_dung(k)
    assert len(cac_goi(k)) == 2
    goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert sorted(u for u, in db.execute("SELECT uuid FROM tin")) == ["uA", "uB"]
    assert db.execute("SELECT COUNT(*) FROM tim WHERE tim MATCH 'tin'").fetchone()[0] == 2


@sai_co_y
def test_sai_dung_lai_bo_ban_cung_stat(k):
    _cung_co_khac_noi_dung(k)
    goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    db = chi_muc.mo_db(k.lv / "moi.db")
    assert [u for u, in db.execute("SELECT uuid FROM tin")] == ["uA"]  # mong (sai)


# ---- [7 VỪA] gói đã lên đủ mà ngắt trước khi ghi danh mục: nhận lại; manifest ngoài không có gói: báo
def _ngat_truoc_ghi_danh_muc(k, monkeypatch):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    monkeypatch.setattr(goi.DanhMuc, "ghi_goi", lambda *a, **kw: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        goi.dong_goi(k.nguon, k.drive, k.lv)
    monkeypatch.undo()
    k.p.unlink()


def test_ngat_truoc_ghi_danh_muc_nhan_lai(k, monkeypatch):
    _ngat_truoc_ghi_danh_muc(k, monkeypatch)
    dc = kiem(k)
    assert dc["mat_chua_luu"] == [] and len(dc["goi_chua_nhan"]) == 1
    kq = k.chay()
    assert len(kq["goi_nhan_lai"]) == 1 and not kq["loi"]
    dc = kiem(k)
    assert dc["goi_chua_nhan"] == [] and dc["mat_chua_luu"] == [] and dc["goi_danh_muc"] == 1


def test_manifest_ngoai_khong_co_goi(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    (g,) = cac_goi(k)
    (k.thu_muc_goi / g).unlink()  # gói chưa đồng bộ về, manifest ngoài đã về
    (k.lv / goi.TEN_DANH_MUC).unlink()  # và danh mục cũng mất
    dc = kiem(k)
    assert dc["manifest_le"] and dc["chua_co_ban"] == ["claude/a/s.jsonl"]


@sai_co_y
def test_sai_ngat_truoc_ghi_danh_muc_bao_mat(k, monkeypatch):
    _ngat_truoc_ghi_danh_muc(k, monkeypatch)
    assert kiem(k)["mat_chua_luu"] == ["claude/a/s.jsonl"]  # mong (sai): bỏ qua gói đã lên đủ


# ---- [8 VỪA] mã ra phản ánh mọi trạng thái thiếu
def test_ma_ra_trang_thai_thieu(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    nguon = tmp_path / ".claude" / "projects" / "D--x"
    dat(nguon / "s.jsonl", _tin(), T0)
    dat(nguon / "t.jsonl", _tin("câu t"), T0)
    assert m.main(["--chep"]) == 0
    dat(nguon / "moi.jsonl", _tin("phiên mới"))  # phiên mới đang ghi, lượt đưa gói lỗi
    _drive_loi(monkeypatch)
    assert m.main(["--chep"]) == 1
    monkeypatch.undo()
    m = _dong_bo(tmp_path, monkeypatch)
    assert m.main(["--kiem"]) == 1  # phiên mới chưa có bản nào
    assert m.main(["--chep"]) == 0 and m.main(["--kiem"]) == 0
    for g in (tmp_path / "drive" / "bo-nho" / "goi").glob("*.tar.*"):
        g.unlink()  # mất gói...
    (nguon / "t.jsonl").unlink()  # ... và mất cả nguồn t
    assert m.main(["--chep"]) == 1  # s, moi đóng lại được, t thì không cứu được
    assert m.main(["--kiem"]) == 1


def test_dang_noi_chua_bao_ve_kiem_phai_canh_bao(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl"
    dat(p, _tin())
    assert m.main(["--chep"]) == 0
    with open(p, "ab") as f:
        f.write(_tin("câu hai"))
    assert m.main(["--kiem"]) == 1  # phần mới chưa có trong gói


@sai_co_y
def test_sai_mat_ca_hai_phia_ma_ra_0(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    nguon = tmp_path / ".claude" / "projects" / "D--x"
    dat(nguon / "t.jsonl", _tin("câu t"), T0)
    m.main(["--chep"])
    for g in (tmp_path / "drive" / "bo-nho" / "goi").glob("*.tar.*"):
        g.unlink()
    (nguon / "t.jsonl").unlink()
    assert m.main(["--chep"]) == 0  # mong (sai)


# ---- [9 VỪA] lịch Orca đổi thì lưu vào gói kể cả lượt không có hội thoại mới
def _lich_biet_muon(k):
    dat(k.p, _tin_cl("câu người gõ", "u1") + _tin_cl("prompt lịch giả", "u2", "2026-12-18T03:01:00Z"), T0)
    k.chay()  # chưa biết lịch
    return k.chay(lich=["prompt lịch giả"])  # biết lịch, tệp đứng yên


def test_lich_biet_muon_vao_goi(k):
    kq = _lich_biet_muon(k)
    assert kq["goi"] and kq["tep_vao_goi"] == 0  # gói chỉ có manifest mang lịch
    sau = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    song = chi_muc.mo_db(k.lv / "song.db")
    chi_muc.cap_nhat(song, k.nguon, lich=["prompt lịch giả"])
    assert sau["so_tin_anh"] == chi_muc.thong_ke(song)["so_tin_anh"] == 1
    assert k.chay(lich=["prompt lịch giả"])["goi"] is None  # lịch đã nằm trong gói: không đóng thêm


@sai_co_y
def test_sai_lich_biet_muon_khong_vao_goi(k):
    _lich_biet_muon(k)
    assert goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)["so_tin_anh"] == 2  # mong (sai)


# ---- [11 VỪA] phiên nối liên tục: chụp lại theo ngưỡng (gói vẫn tự đứng), không phình theo bình phương
def _noi_lien_tuc(k, monkeypatch, so_luot, khoi=64 * 1024):
    import random
    rd = random.Random(1)
    monkeypatch.setattr(goi, "CHUP_LAI_BYTE", 4 * khoi)  # nhiều lượt mới qua ngưỡng
    cac = []
    for i in range(so_luot):
        with open(k.p, "ab") as f:
            f.write("".join(json.dumps({"i": i, "x": "".join(rd.choice("abcdefghijklmnop") for _ in range(120))})
                            + "\n" for _ in range(khoi // 135)).encode())
        cac.append(k.p.stat().st_size)
        k.chay()
    return sum((k.thu_muc_goi / g).stat().st_size for g in cac_goi(k)), cac


def test_noi_lien_tuc_theo_nguong(k, monkeypatch):
    k.p.parent.mkdir(parents=True)
    tong, cac = _noi_lien_tuc(k, monkeypatch, 12)
    so_goi = len(cac_goi(k))
    assert so_goi < 12  # không chụp lại mỗi lượt
    os.utime(k.p, ns=(T0, T0))  # phiên tắt: lượt sau chụp đủ
    k.chay()
    ra = k.tmp / "ra"
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(ra), lam_viec=k.lv)[0] == 0 and ra.read_bytes() == k.p.read_bytes()
    assert k.chay()["goi"] is None  # không đổi: không thêm byte


@sai_co_y
def test_sai_noi_lien_tuc_chup_moi_luot(k, monkeypatch):
    k.p.parent.mkdir(parents=True)
    _noi_lien_tuc(k, monkeypatch, 12)
    assert len(cac_goi(k)) == 12  # mong (sai)


# ---- [12 VỪA] đọc gói tuần tự: không tua ngược luồng nén
def test_doc_goi_khong_tua_nguoc(k, monkeypatch):
    for i in range(24):  # tạo theo thứ tự ngược tên
        dat(k.p.parent / f"{99 - i:02d}.jsonl", _tin_cl(f"tin {i}", f"u{i:02d}"), T0)
    k.chay()
    goc_open, tua = open, []

    class Dem:
        def __init__(self, f):
            self.f = f

        def seek(self, *a):
            tua.append(a)
            return self.f.seek(*a)

        def __getattr__(self, a):
            return getattr(self.f, a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    monkeypatch.setattr(goi, "open", lambda f, m="r", *a, **kw: Dem(goc_open(f, m, *a, **kw))
                        if str(f).endswith(goi.DUOI_GOI) else goc_open(f, m, *a, **kw), raising=False)
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["so_tin_anh"] == 24 and kq["day_du"] and tua == []


# ---- [13 NHẸ] thư mục làm tạm: khôi phục không ghi vào đó; lượt sau chỉ dọn tên do công cụ đặt
def test_khoi_phuc_khong_ghi_vao_lam(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    ma, _ = goi.khoi_phuc(k.drive, "s.jsonl", str(k.lv / "lam" / "x.jsonl"), lam_viec=k.lv)
    assert ma == 2 and not (k.lv / "lam" / "x.jsonl").exists()
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "x.jsonl"), lam_viec=k.lv)[0] == 0
    cua_anh = k.lv / "lam" / "ghi-chu-cua-anh.txt"
    dat(cua_anh, b"x")
    k.chay()
    assert cua_anh.exists()


@sai_co_y
def test_sai_khoi_phuc_vao_lam(k):
    dat(k.p, b"A1\n", T0)
    k.chay()
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.lv / "lam" / "x.jsonl"), lam_viec=k.lv)[0] == 0  # mong (sai)


# ================================================================ PHẢN BIỆN SAU KIỂM MÙ (lỗi mới)
# ---- [VỪA N1] manifest ngoài thiếu (ngắt sau khi gói lên) thì lượt sau tạo lại (tạo mới, không đè)
def _goi_thieu_manifest_ngoai(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    _tat_khi_doi_ten(k, monkeypatch, chi_manifest=True)
    (g,) = cac_goi(k)
    return g


def test_manifest_ngoai_tao_lai(k, monkeypatch):
    g = _goi_thieu_manifest_ngoai(k, monkeypatch)
    kq = k.chay()
    assert kq["goi_nhan_lai"] == [g] and kq["manifest_tao_lai"] == [g]
    assert (k.thu_muc_goi / goi.ten_manifest(g)).exists()
    dc = kiem(k)
    assert dc["manifest_loi"] == [] and not any(dc[x] for x in goi.BAO_DONG)
    assert k.chay()["manifest_tao_lai"] == []


@sai_co_y
def test_sai_manifest_ngoai_thieu_mai(k, monkeypatch):
    _goi_thieu_manifest_ngoai(k, monkeypatch)
    k.chay()
    assert kiem(k)["manifest_loi"]  # mong (sai): báo mãi


# ---- [VỪA N2] gói mới hơn trong danh mục đang vắng: khôi phục bản cũ nhưng mã 4, có cảnh báo
def test_khoi_phuc_goi_moi_vang(k):
    _hai_ban(k)
    moi = Path(_theo_thu_tu(k)[-1])
    os.rename(moi, k.tmp / "vang")
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"), lam_viec=k.lv)
    assert ma == 4 and "vắng" in tb and (k.tmp / "ra").read_bytes() == b"A1\n"


@sai_co_y
def test_sai_khoi_phuc_goi_moi_vang_im_lang(k):
    _hai_ban(k)
    os.rename(Path(_theo_thu_tu(k)[-1]), k.tmp / "vang")
    assert goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"), lam_viec=k.lv)[0] == 0  # mong (sai)


# ---- [VỪA N3] dựng lại khi danh mục cũng mất: đối chiếu danh sách gói ghi trong manifest; không gói nào thì chưa đủ
def test_dung_lai_khong_danh_muc_goi_truoc_vang(k):
    _hai_ban(k)
    cu, moi = _theo_thu_tu(k)
    (k.lv / goi.TEN_DANH_MUC).unlink()  # máy mới / ổ D hỏng
    os.rename(cu, k.tmp / "vang")  # Drive mới đồng bộ được gói sau
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["day_du"] is False and kq["goi_thieu"] == [Path(cu).name]
    assert kiem(k)["goi_thieu"] == [Path(cu).name]


def test_dung_lai_drive_rong_khong_du(tmp_path):
    kq = goi.dung_lai_chi_muc(tmp_path / "drive", tmp_path / "lv", str(tmp_path / "lv" / "moi.db"),
                              [("claude", tmp_path / "n", (".jsonl",))])
    assert kq["day_du"] is False and kq["goi"] == 0


@sai_co_y
def test_sai_dung_lai_drive_rong_bao_du(tmp_path):
    kq = goi.dung_lai_chi_muc(tmp_path / "drive", tmp_path / "lv", str(tmp_path / "lv" / "moi.db"),
                              [("claude", tmp_path / "n", (".jsonl",))])
    assert kq["day_du"]  # mong (sai)


# ---- [NHẸ N4] đồng hồ lùi: gói vừa đóng luôn là bản mới nhất; giờ tương lai thì cảnh báo
def _dong_ho_lech(k, monkeypatch):
    dat(k.p, b"A1\n", T0)
    that = time.time_ns
    monkeypatch.setattr(goi.time, "time_ns", lambda: that() + 3600 * 10**9)  # gói đầu: đồng hồ nhanh 1 giờ
    k.chay()
    monkeypatch.undo()
    dat(k.p, b"A1\nA2\n", T0 + 10**9)
    return [k.chay()["tep_vao_goi"] for _ in range(3)]


def test_dong_ho_lui_khong_dong_lai_mai(k, monkeypatch):
    assert _dong_ho_lech(k, monkeypatch) == [1, 0, 0]
    assert kiem(k)["luc_tuong_lai"]
    ma, tb = goi.khoi_phuc(k.drive, "s.jsonl", str(k.tmp / "ra"))
    assert ma != 0 or (k.tmp / "ra").read_bytes() == b"A1\nA2\n"


@sai_co_y
def test_sai_dong_ho_lui_dong_lai_moi_luot(k, monkeypatch):
    assert _dong_ho_lech(k, monkeypatch) == [1, 1, 1]  # mong (sai)


# ---- [NHẸ N5] manifest trong thiếu khóa: ghi lỗi gói, không sập lượt sao lưu, kiểm, dựng lại
def _goi_la_thieu_khoa(k, bo):
    dat(k.q, b"B1\n", T0)
    m = {"phien_ban": 2, "luc_ns": 1, "lich": [], "tep": [{"khoa": "claude/a/x.jsonl", "size": 3,
         "sha256": hashlib.sha256(b"X1\n").hexdigest(), "size_nguon": 3, "mtime_ns": T0, "dang_ghi": False}]}
    del m["tep"][0][bo]
    p = k.thu_muc_goi / ("20200101-000000-" + "b" * 12 + goi.DUOI_GOI)
    p.parent.mkdir(parents=True, exist_ok=True)
    import io as _io
    with tarfile.open(p, "w:zst") as t:
        for ten, du in (("MANIFEST.json", json.dumps(m).encode()), ("claude/a/x.jsonl", b"X1\n")):
            ti = tarfile.TarInfo(ten)
            ti.size = len(du)
            t.addfile(ti, _io.BytesIO(du))
    return p


@pytest.mark.parametrize("bo", ["size_nguon", "sha256"])
def test_manifest_thieu_khoa_khong_sap(k, bo):
    p = _goi_la_thieu_khoa(k, bo)
    kq = k.chay()
    assert any(p.name in x for x in kq["goi_la_hong"]) and kq["tep_vao_goi"] == 1
    assert any(p.name in x for x in kiem(k)["goi_hong"])
    assert goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)["day_du"] is False


@sai_co_y
def test_sai_manifest_thieu_khoa_lam_sap(k):
    _goi_la_thieu_khoa(k, "size_nguon")
    try:
        k.chay()
        sap = False
    except KeyError:
        sap = True
    assert sap  # mong (sai)


# ---- [NHẸ N6] phiên mới chưa từng được lượt nào thấy: chua_co_ban
def test_phien_moi_chua_thay_la_chua_co_ban(k):
    dat(k.q, b"B1\n", T0)
    k.chay()
    dat(k.p, b'{"a":1}\n')  # phiên mới, có dòng hoàn chỉnh, chưa lượt nào thấy
    dc = kiem(k)
    assert dc["chua_co_ban"] == ["claude/a/s.jsonl"]


@sai_co_y
def test_sai_phien_moi_chua_thay_khong_bao(k):
    dat(k.p, b'{"a":1}\n')
    assert kiem(k)["chua_co_ban"] == []  # mong (sai)


# ---- [NHẸ N7] dựng lại: lỗi ở thư mục tạm là lỗi đầu ra, không gán cho gói
def test_dung_lai_loi_thu_muc_tam_la_loi_dau_ra(k, monkeypatch):
    dat(k.p, _tin_cl("tin một", "u1"), T0)
    k.chay()
    goc_open = open
    monkeypatch.setattr(goi, "open", lambda f, m="r", *a, **kw: (_ for _ in ()).throw(OSError(28, "đầy (giả)"))
                        if m == "xb" and "xep-" in str(f) else goc_open(f, m, *a, **kw), raising=False)
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert kq["day_du"] is False and kq["goi_loi"] == [] and any("lỗi ghi thư mục tạm" in x for x in kq["loi_doc"])


# ---- ngoài phạm vi (rẻ): khóa có «\» hay ổ đĩa trong manifest bị từ chối
@pytest.mark.parametrize("khoa", ["a\\..\\..\\x", "C:/x", "../x", "/x", "a//b"])
def test_khoa_khong_an_toan(khoa):
    assert not goi._khoa_an_toan(khoa)


# ---- [NHẸ N10] ca cố ý sai cho điểm 12 (đọc gói tuần tự)
@sai_co_y
def test_sai_doc_goi_co_tua_nguoc(k, monkeypatch):
    for i in range(6):
        dat(k.p.parent / f"{9 - i}.jsonl", _tin_cl(f"tin {i}", f"u{i}"), T0)
    k.chay()
    goc_open, tua = open, []

    class Dem:
        def __init__(self, f):
            self.f = f

        def seek(self, *a):
            tua.append(a)
            return self.f.seek(*a)

        def __getattr__(self, a):
            return getattr(self.f, a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    monkeypatch.setattr(goi, "open", lambda f, m="r", *a, **kw: Dem(goc_open(f, m, *a, **kw))
                        if str(f).endswith(goi.DUOI_GOI) else goc_open(f, m, *a, **kw), raising=False)
    goi.dung_lai_chi_muc(k.drive, k.lv, str(k.lv / "moi.db"), k.nguon)
    assert tua  # mong (sai): có tua ngược


# ================================================================ chặn bằng máy: quét mã tìm thao tác phá
# Mọi lời gọi có thể ghi/cắt/xóa/đổi tên/mở CSDL/chạy lệnh ngoài chỉ được nằm ở hàm đã duyệt, và (nếu có
# «@chuỗi») mã của chính lời gọi phải chứa chuỗi đó. Giới hạn: quét tĩnh không kín hẳn (khớp theo tên biến,
# không bắt importlib/sys.modules/ctypes/ATTACH của SQL). Lớp chặn thứ hai lúc chạy: mọi ghi cục bộ của
# dong-bo.py đi qua an_toan.trong_lam_viec (đường dẫn thật phải nằm dưới lam_viec, không dưới Drive, không
# phải settings.json); trên Drive chỉ tao_moi ('xb' + đổi tên không đè) và _xoa_tam (mẫu tên tạm).
CHO_PHEP = {
    "an_toan.py": {
        "_doi_ten_khong_de": ["os.rename@(tam, dich)", "os.link@(tam, dich)", "os.unlink@(tam)"],
        "_xoa_tam": ["os.remove@(p)"],
        "NhatKyTam._ghi": ["open:a@self.p"], "NhatKyTam.don": ["os.remove@self.p"],
        "bam_on_dinh": ["Path.copy@h.copy()"],  # bản sao trạng thái băm, không phải chép tệp
        "khoa_mot_ban": ["open:a+@duong_dan"]},
    "goi.py": {
        "DanhMuc.__init__": ["sqlite3.connect@mode=ro", "sqlite3.connect@str(duong_dan)"],
        "DanhMuc._nhap_cu": ["sqlite3.connect@mode=ro"],
        "_xoa_cuc_bo": ["shutil.rmtree@(t)", "os.remove@(t)"], "_xoa_tep_chup": ["os.remove@duong_dai(p)"],
        "_dong_tar": ["open:?@fileobj=ra"],
        "_doc_muc": ["gán lại:ghi_muc"],
        "dung_lai_chi_muc": ["os.rename@os.path.join(xep", "os.utime@dich", "gán lại:bao"]},
    "dong-bo.py": {
        "main": ["gán lại:khoa_mot_ban@khoa_mot_ban(ch.lam_viec / ten)"],
        "_ghi_trang_thai": ["os.replace@duong_dai(tam), duong_dai(tt)"],
        "lich_orca": ["subprocess.run@automations"]},
    "chi_muc.py": {"mo_db": ["os.rename@dinh-danh", "os.rename@cat", "sqlite3.connect@duong_dan"],
                   "_nhan_lich_cu": ["sqlite3.connect@mode=ro"],
                   "_mo_dong": ["gán lại:zstd@zstd.open("],
                   "doc_claude": ["gán lại:dinh_danh"], "doc_codex": ["gán lại:dinh_danh"],
                   "cap_nhat": ["gán lại:bao", "gán lại:doc@doc(b[1]"],
                   "thong_ke": ["gán lại:mot"]},
    "tra.py": {"mo_chi_muc": ["sqlite3.connect@mode=ro"]},
    "cong-cu/do_dung_luong.py": {
        "do.dem_chup": ["gán lại:that"],
        **{ham: ["open:ab@tep.open", "os.utime@(tep,"] for ham in ("_do", "do_nghi")}},
    "cong-cu/kiem_hang_ngay.py": {"_chay": ["subprocess.run@(lenh, stdout=f"], "luot.buoc": ["gán lại:chay"]},
    "cong-cu/kiem_tang_them.py": {"main": ["subprocess.run@dong-bo.py"]},
    "cong-cu/kiem_rieng_tu.py": {"quet": ["subprocess.run@ls-files"], "git": ["subprocess.run@['git', *args]"]},  # chỉ đọc danh sách tệp git
    # Chỉ ghi bản sao trong thư mục tạm của chính nó (tam / ...), không đụng tệp của kho.
    "cong-cu/dot_bien.py": {"main": ["shutil.copyfile@tam / p.relative_to(GOC)", "Path.write_text@dich.write_text",
                                     "subprocess.run@test_sua_kiem_mu.py'", "subprocess.run@no:cacheprovider", "shutil.rmtree@shutil.rmtree(tam"]},
    # việc 2: ghi tệp nhớ qua tệp tạm cùng thư mục rồi os.replace (chỉ ổ máy, không Drive); chỉ mục mở chỉ đọc
    "nho_chung.py": {"ghi_an_toan": ["os.replace@duong_dai(tam), duong_dai(dich)", "os.remove@duong_dai(tam)"],
                     "_don_tam_sot": ["os.remove@dich.parent / t"],  # chỉ tệp tạm .<tên đích>.<uuid>.ghi-tam
                     "_mo_chi_muc": ["sqlite3.connect@mode=ro"], "_chay_gh": ["subprocess.run@['gh'"],
                     "_loi_tu_phien": ["gán lại:doc@doc(p,"], "_gh_json": ["gán lại:chay"]},
    "cong-cu/ho_so.py": {"_ban_ke_trong_goi": ["open:r:zst@duong_dai(goi)"]},  # chỉ đọc gói; ghi qua nho_chung
    "cong-cu/bai_hoc.py": {},  # việc 5: mọi ghi đi qua nho_chung.ghi_an_toan
    "cong-cu/hook_dau_phien.py": {},
    "cong-cu/hook_nhac.py": {},
    # Chỉ dọn mốc UUID quá 30 ngày dưới hook-luot, trong khóa ngoài Drive.
    "cong-cu/nhac.py": {"cap_nhat": ["Path.unlink@f.unlink()"]},
    "cong-cu/cai_hook.py": {"lich_su": ["sqlite3.connect@mode=ro"],
                            "do_lanh": ["subprocess.run@BO_NHO_LAM_VIEC=tam"]},
    "cong-cu/goi_nho.py": {
        "_kiem_bot_orca": ["subprocess.run@['orca', 'bot', 'list', '--json']"],
        "_forget": ["subprocess.run@['orca', 'bot', 'memory', 'forget', '--bot', ten_orca, *args]"],
        "bo_do": ["Path.unlink@cho_p.unlink()", "Path.unlink@chu_de.unlink()"],
    },
    # Drive chỉ qua an_toan.tao_moi; tar mới mở 'xb' trên ổ làm việc, xóa bản cục bộ sau khi đưa lên
    "cong-cu/chep_nho.py": {"_gom_cay": ["gán lại:bo"],
                            "_dong_goi": ["open:w:zst@fileobj=ra"], "_kiem_goi": ["open:r:zst@duong_dai(duong_tar)"],
                            "chep": ["os.remove@duong_dai(tar_tam)", "os.remove@duong_dai(t)"]},
    "chung.py": {},
    "loc.py": {},
    "cau_hinh_claude.py": {},  # không có gì: settings.json chỉ được đọc
}
_HAM = set("""
Bai Chung DangDoi DanhMuc FileExistsError HoSo KetQuaGoi Kho LoiChep LoiDauRa LoiDoiSo LoiDoiTen LoiLienKet
LoiNho OSError So SystemExit ThieuZstd ValueError _DinhDanh _DocBam _DocGioiHan _bam_dau _bam_tep _ban_ke_moi
_ban_ke_trong_goi _bo_mo_dau _bo_than_tran _cac_dong _chay _chu _chu_codex _chu_cua _chu_cua_codex _chu_tu_do
_chuyen _co_cum _con_lai _con_nguyen _cong_bo _da_ghi_khop _dang_do _dang_ghi_hop_le _dau_tep _dau_trung _dich_gop_cuoi
_do _doc _doc_anh_xa _doc_kho _doc_luot _doc_muc _doi_ten_khong_de _don_lam _don_tam_sot _dong_goi _dong_orca
_dong_tar _dua_len _dung_kieu _duong_cu _forget _gh_json _ghi _ghi_manifest _ghi_trang_thai _gia _gio_cuoi
_giu_nguon _gom_cay _gom_tep _gon _gop _het_dong_cuoi _het_than _het_thu _hop_le _json _json_bytes
_khoa_an_toan _khoi_bai _kiem_bot_orca _kiem_goi _kiem_tar _kiem_ten_orca _kiem_zst _la_lien_ket _lay
_lech_vong_doi _loi_anh_tren_item _loi_doc_phien _loi_orca _loi_tu_phien _luat_may _luot _luu_bang _ma _ma_ke _mau_lich
_mo_chi_muc _mo_coi_da_co _mo_de_ghi _mo_dong _moc_chua _moi_ban _mong _nam_duoi _ngay_tep _nguon_gap
_nguyen_van _nhan_lich_cu _nhat_ky _noi_dung _noi_dung_kho _noi_dung_tep _phep_thu_chay _ra_khoi_loi _so_tam
_tao_moi _ten_ho_so _ten_hop_le _tep_moi _them_dong _tho _thu_hoi_mo_coi _thu_muc_lam _thuc _tim_hoi
_trich_hoi _trong_ngoai_le _vong_doi _vong_doi_cu _xet_tin _xoa_cuc_bo _xoa_tam _xoa_tep_chup all
an_toan.LoiChep an_toan.NhatKyTam an_toan.TEN_TAM.fullmatch an_toan._bam_tep an_toan._doi_ten_khong_de
an_toan._thuc an_toan._xoa_tam an_toan.bam_on_dinh an_toan.khoa_mot_ban an_toan.kiem_doi_ten
an_toan.kiem_lien_ket an_toan.kiem_tach_roi an_toan.tao_moi an_toan.trong_lam_viec anh any
argparse.ArgumentParser ast.parse ast.walk bam bam_dong bam_noi_dung bam_on_dinh ban_cu_tren_drive bao
base64.b64decode base64.b64encode bo bo_dau bo_qua bo_tin_lich bool cac_goi_tren_drive can cap_nhat
cau_hinh_claude.kiem_thoi_han cau_hinh_claude.xem_thoi_han chay chep chi_muc._mo_dong chi_muc.cap_nhat
chi_muc.liet_ke chi_muc.mo_db chi_muc.thong_ke chr chuan chung.BAN_LUU.search chung.CauHinh
chung.DOAN_NOI_CU.search chung.bo_dau chung.chuan_utc chung.doc_gio chung.duong_dai chung.tach_tu
chung.vi_tri_tu chup co co_trich collections.Counter collections.defaultdict collections.deque
contextlib.ExitStack contextlib.closing datetime.date.fromisoformat datetime.datetime.combine
datetime.datetime.fromisoformat datetime.datetime.fromtimestamp datetime.datetime.now datetime.time
datetime.timedelta datetime.timezone de_xuat_30_ngay dem dem_cum dem_gap dict dinh_danh do do_lanh do_nghi doc
doc_ban_ke doc_gio doc_goi doc_json doc_nguon_xac_minh doc_tep doc_truoc dong du_an_gon du_dai dung dung_mau
duong duong_nguon_xac_minh duong_so enumerate fcntl.flock ghi_an_toan ghi_muc ghi_ngay gio git giu_khoa go_boc
goi.MAU_GOI.fullmatch goi.MAU_MANIFEST.fullmatch goi.dong_goi goi.dung_lai_chi_muc goi.khoi_phuc goi.kiem
goi.xac_nhan gom gon hashlib.sha256 hieu_luc ho_so.Chung ho_so._ban_ke_trong_goi ho_so.kiem_nguon_chot in_mo
in_ngay in_tu int io.BufferedReader io.BytesIO isinstance json.dumps json.loads khoang_ngay kiem kiem_chan
kiem_co kiem_dang kiem_day_du kiem_lien_ket kiem_loi_han_muc kiem_nguon_chot kiem_nguon_khac kiem_ten
la_loi_giao_worker lap lap_bang len lenh lich_orca lich_su liet_ke liet_ke_ho_so list loc.bang_chung_nguoi
loc.chu_tho_claude loc.dau_may loc.go_boc loc.la_loi_giao_worker loc.la_tin_may loc.loc_claude loc.loc_codex
loc.mo_phien_api_cli loc_noi_dung loi_nguoi luu_xac_minh_nhieu ma_dong ma_ngan main map max memoryview min
mo_chi_muc mo_phien_api_cli mot mot_dong msvcrt.locking muc_dung nap neo next ngay_cuoi ngoai_drive
nguon_chuan nhac.do nhac.doc_json nhac.loi_nguoi nhac.nap nhac.xu_ly nho_chung.LoiDoiSo nho_chung.LoiNho
nho_chung._gh_json nho_chung._json_bytes nho_chung.bam nho_chung.bam_dong nho_chung.ban_ke_hieu_luc
nho_chung.cac_dong nho_chung.chuan nho_chung.da_xac_minh nho_chung.doc_ban_ke nho_chung.doc_ngay
nho_chung.doc_so nho_chung.doc_tep nho_chung.du_dai nho_chung.duong_so nho_chung.ghi_an_toan
nho_chung.ghi_co_ban_ke nho_chung.giu_khoa nho_chung.hoan_tat_ghi_do nho_chung.kiem_hoi nho_chung.kiem_mang
nho_chung.kiem_so nho_chung.kiem_ten nho_chung.kiem_trich_phien nho_chung.luu_xac_minh_nhieu
nho_chung.ngoai_drive nho_chung.phan_tich_nguon nho_chung.phien_co_that nho_chung.ton_tai_mang nhom noi_dung
os.environ.get os.fsencode os.fstat os.fsync os.listdir os.lstat os.makedirs os.path.abspath os.path.basename
os.path.dirname os.path.exists os.path.expanduser os.path.getsize os.path.isdir os.path.isfile os.path.islink
os.path.join os.path.lexists os.path.normcase os.path.realpath os.path.relpath os.path.split
os.path.splitdrive os.stat os.walk parser pathlib.Path pathlib.Path.home pathlib.PureWindowsPath phan_muc
phan_tich_chan phan_tich_nguon print quet random.Random range re.compile re.escape re.findall re.finditer
re.fullmatch re.match re.search re.split re.sub repr reversed round sao_luu set shutil.disk_usage shutil.which
sorted stat.S_ISLNK str sua sum super sys.executable.lower sys.exit sys.path.insert sys.stdin.buffer.read
sys.stdout.buffer.flush sys.stdout.buffer.write tac_tu_ky_ten tach tam_duoc_don tao_parser tarfile.TarInfo
tempfile.TemporaryDirectory tempfile.mkdtemp ten_bi_loai ten_la ten_manifest tep_la_tren_drive tep_phien that
theo_ngay thong_tin tieu_de tieu_de_luu tim time.monotonic time.perf_counter time.sleep time.time time.time_ns trich
truoc_day tuple type types.SimpleNamespace unicodedata.category unicodedata.normalize utc uuid.uuid4
van_ban_mang xac_minh zip
_bam_neu_yen goi.xac_nhan_mat chi_muc._ten_loi_utf8 goi.ghi_da_thay _ghi_dau _goi_chua_dau ky_lich _doc_json buoc ghi luot tempfile.TemporaryFile xem_nhip xet_dong_bo _chu_tho _khoi_chu _lay _nhan_luc_xem _tin_tho chi_muc._LA_USER.search chi_muc._cac_dong chi_muc._json nho_chung.gom_canh dat_ket_luan goi.dat_ket_luan _sach_unicode _tiep co_du_lieu_rieng _bo_tien_to _chuan_duong _ten_loi_utf8 bo_do
""".split())
_PHUONG_THUC = set("""
__init__ __new__ _ghi _nhap_cu _q add add_argument add_mutually_exclusive_group add_parser add_subparsers
addfile append as_uri astimezone ban_ghi bao_tat_tay cac_goi casefold cho close co_bang commit count date
db_drive decode doc doi_chieu don dong dong_bam duong elements encode end endswith enter_context error execute
executemany executescript exists expand extend extractfile fetchall fetchone fileno findall finditer flush
fullmatch get getmember ghi_goi glob group groupdict groups hexdigest hieu_luc index insert is_absolute is_dir
is_file is_relative_to isfile isoformat isprintable items iterdir join keys lich ljust lower lstrip match
mkdir parse_args partition phan_tich pop randbytes read read_bytes read_text readinto relative_to
resolve rfind rpartition rsplit rstrip search seek setdefault sort split splitlines start startswith
stat strftime strip sub tep thay them timestamp total_seconds update values weekday with_name with_suffix chua_dau xong
""".split())
_THUOC_TINH = set("""
chi_nguoi_dung filename kiem_mang ma st_birthtime_ns st_file_attributes
""".split())
_MO_DOC = {"r", "rb", "rt", "br", "tr", "xb", "r:*", "r|*"}  # đọc, hoặc tạo mới độc quyền (không đè được tệp có sẵn)


def _ten_bi_gan(nut):
    """Mọi tên bị gán lại trong tầm vực hiện tại (không chui vào def/class/lambda con)."""
    ra = set()
    if isinstance(nut, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        a = nut.args
        for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg):
            if x is not None:
                ra.add(x.arg)

    def di(n):
        for con in ast.iter_child_nodes(n):
            if isinstance(con, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(con, ast.Name) and isinstance(con.ctx, ast.Store):
                ra.add(con.id)
            elif isinstance(con, ast.ExceptHandler) and con.name:
                ra.add(con.name)
            di(con)

    di(nut)
    return ra


def _goc_ten(f):
    while isinstance(f, ast.Attribute):
        f = f.value
    return f.id if isinstance(f, ast.Name) else None


def tim_thao_tac_pha(ten, ma, cho_phep):
    """[(dòng, hàm, thao tác)] của mọi thao tác nguy hiểm nằm ngoài danh sách cho phép."""
    cay = ast.parse(ma)
    bi_danh = {}  # tên trong tệp -> "os" | "shutil" | ... hoặc "os.replace" (from os import replace)
    for n in ast.walk(cay):
        if isinstance(n, ast.Import):
            for x in n.names:
                bi_danh[x.asname or x.name.split(".")[0]] = x.name
        elif isinstance(n, ast.ImportFrom) and n.module:
            for x in n.names:
                bi_danh[x.asname or x.name] = f"{n.module}.{x.name}"
    # Theo cả bí danh gán trực tiếp, kể cả phương thức lấy từ đối tượng.
    for n in ast.walk(cay):
        if isinstance(n, ast.Assign) and isinstance(n.value, (ast.Attribute, ast.Name)) and (
                _ten_day_du(n.value, bi_danh) or getattr(n.value, "attr", "") in {"unlink", "write_text", "write_bytes", "open"}):
            ten_goc = _ten_day_du(n.value, bi_danh)
            for dich in n.targets:
                if isinstance(dich, ast.Name) and (ten_goc or isinstance(n.value, ast.Attribute)):
                    bi_danh[dich.id] = ten_goc or "Path." + n.value.attr
    ra = []

    def duyet(nut, ham, bi_gan, moi_tam_vuc=False):
        gan = bi_gan | _ten_bi_gan(nut) if moi_tam_vuc else bi_gan
        for con in ast.iter_child_nodes(nut):
            if isinstance(con, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                duyet(con, f"{ham}.{con.name}" if ham else con.name, gan, True)
                continue
            if isinstance(con, ast.Lambda):
                duyet(con, ham, gan, True)
                continue
            if isinstance(con, ast.Call):
                tt = _ten_thao_tac(con, bi_danh, gan)
                if tt and not any(_khop_cho_phep(tt, con, x) for x in cho_phep.get(ham, [])):
                    ra.append((con.lineno, ham, tt))
            duyet(con, ham, gan)

    duyet(cay, "", frozenset(), True)
    return ra


def _khop_cho_phep(tt, call, muc):
    op, _, can = muc.partition("@")
    if muc == "Path.unlink@chu_de.unlink()":
        return op == tt and ast.unparse(call) == can
    return op == tt and (not can or can in ast.unparse(call))


def _mode(c, vi_tri):
    if any(isinstance(a, ast.Starred) for a in c.args) or any(k.arg is None for k in c.keywords):
        return "?"
    m = c.args[vi_tri] if len(c.args) > vi_tri else next((k.value for k in c.keywords if k.arg == "mode"), None)
    if m is None:
        return "r"
    return m.value if isinstance(m, ast.Constant) and isinstance(m.value, str) else "?"


def _ten_day_du(f, bi_danh):
    if isinstance(f, ast.Name):
        return bi_danh.get(f.id)
    if isinstance(f, ast.Attribute):
        goc = _ten_day_du(f.value, bi_danh)
        if goc:
            return goc + "." + f.attr


def _ten_thao_tac(c, bi_danh, bi_gan=()):
    f = c.func
    if isinstance(f, ast.Name) and f.id in bi_gan:
        return f"gán lại:{f.id}"
    if isinstance(f, ast.Attribute):
        goc = _goc_ten(f)
        if goc and goc in bi_danh and goc in bi_gan:
            return f"gán lại:{goc}"
    ten = _ten_day_du(f, bi_danh)
    if isinstance(f, ast.Name) and not ten:
        ten = f.id
    if ten in {"open", "io.open", "builtins.open", "codecs.open", "tarfile.open", "compression.zstd.open"}:
        m = _mode(c, 1)
        return None if m in _MO_DOC else f"open:{m}"
    if ten == "getattr":
        if len(c.args) >= 2 and isinstance(c.args[1], ast.Constant) and c.args[1].value in _THUOC_TINH:
            return None
        return ten
    if ten:
        return None if ten in _HAM else ten
    if isinstance(f, ast.Attribute):
        if f.attr == "open":
            m = _mode(c, 0)
            return None if m in _MO_DOC else f"open:{m}"
        if f.attr == "replace":
            return None if len(c.args) >= 2 or any(k.arg == "tzinfo" for k in c.keywords) else "Path.replace"
        if f.attr == "remove":
            return None if ast.unparse(f.value) in {"theo_tep[b.tep]", "ds", "cac_thu_muc"} else "Path.remove"
        if f.attr == "write":
            return None if ast.unparse(f.value) in {"f", "ra"} else "Path.write"
        return None if f.attr in _PHUONG_THUC else "Path." + f.attr
    return None if ast.unparse(f) == "LENH[a.lenh]" else "gọi gián tiếp"


@pytest.mark.parametrize("ten", sorted(CHO_PHEP))
def test_ma_khong_co_thao_tac_pha(ten):
    assert tim_thao_tac_pha(ten, (THU_MUC / ten).read_text("utf-8"), CHO_PHEP[ten]) == []


def test_moi_tep_ma_deu_duoc_quet():
    co = {p.name for p in THU_MUC.glob("*.py") if not p.name.startswith("test_")}
    co.update(p.relative_to(THU_MUC).as_posix() for p in (THU_MUC / "cong-cu").glob("*.py"))
    assert co == set(CHO_PHEP)


@pytest.mark.parametrize("doan", [
    "import os\ndef chep(a, b):\n    os.replace(a, b)\n",
    "def ghi(p):\n    open(p, 'wb').write(b'x')\n",
    "def ghi(p):\n    open(p, mode='r+b')\n",
    "import shutil\ndef chep(a, b):\n    shutil.copyfile(a, b)\n",
    "def dat(s):\n    s.write_text('{}')\n",
    "def doi(p, q):\n    p.replace(q)\n",
    "def ghi(p):\n    p.open('wb')\n",
    "import io\ndef ghi(p):\n    io.open(p, 'wb')\n",
    "import os\ndef ghi(p):\n    os.open(p, os.O_TRUNC)\n",
    "from os import replace\ndef f(a, b):\n    replace(a, b)\n",
    "import os as o\ndef f(a, b):\n    o.replace(a, b)\n",
    "import os\ndef f(a, b):\n    getattr(os, 'replace')(a, b)\n",
    "def f(t):\n    t.truncate()\n",
    "import os\ndef f(n):\n    os.ftruncate(n, 0)\n",
    "import sqlite3\ndef f(p):\n    sqlite3.connect(p)\n",
    "import subprocess\ndef f(p):\n    subprocess.run(['cmd', '/c', 'del', p])\n",
    "import os\ndef f(p):\n    os.utime(p, (0, 0))\n",
    "def f(m, t):\n    getattr(m, t)()\n",
    "import os\nxoa = os.remove\nxoa(p)",
    "from pathlib import Path\nPath.unlink(p)",
    "import shutil\nshutil.chown(p)",
    "import os\nos.write(fd, b'x')",
    "p.lchmod(0)",
    "open(p, **kw)",
    "p.remove()",
    "p.replace(target=t)",
    "p.ghi_moi()",
    "p.write(b'x')",
    "def ghi(p, m):\n    open(p, m)\n",
    "import os\nlen, _ = os.remove, 0\nlen(p)\n",
    "import os\nfor len in [os.remove]:\n    len(p)\n",
    "import os\ndef f(len=os.remove):\n    len(p)\n",
    "with ctx as len:\n    len(p)\n",
    "import os\nlen: object = os.remove\nlen(p)\n",
    "import os\nopen, _ = os.remove, 0\nopen(p)\n",
    "import os\nos, _ = x, 1\nos.path.exists(p)\n",
])
def test_quet_bat_duoc_thao_tac_pha(doan):
    assert tim_thao_tac_pha("x.py", doan, {}) != []


@sai_co_y
def test_sai_quet_bo_sot_gan_lai_ham():
    mau = [
        "import os\nlen, _ = os.remove, 0\nlen(p)\n",
        "import os\nfor len in [os.remove]:\n    len(p)\n",
        "import os\ndef f(len=os.remove):\n    len(p)\n",
        "with ctx as len:\n    len(p)\n",
        "import os\nlen: object = os.remove\nlen(p)\n",
    ]
    assert any(tim_thao_tac_pha("x.py", m, {}) == [] for m in mau)


def test_cho_phep_rang_buoc_theo_tep_dich():
    """_ghi_trang_thai chỉ được ghi trang-thai.json: ghi settings.json trong đó vẫn bị bắt."""
    ma = "def _ghi_trang_thai(ch):\n    ch.settings_claude.write_text('{}')\n"
    assert tim_thao_tac_pha("dong-bo.py", ma, CHO_PHEP["dong-bo.py"]) != []
    ma = "def _ghi_trang_thai(ch):\n    (ch.lam_viec / 'trang-thai.json').write_text('{}')\n"  # qua trong_lam_viec
    assert tim_thao_tac_pha("dong-bo.py", ma, CHO_PHEP["dong-bo.py"]) != []
    ma = "def _xoa_cuc_bo(p, lam_viec):\n    os.remove(p)\n"  # xóa theo tham số khác: không khớp «@(t)»
    assert tim_thao_tac_pha("goi.py", "import os\n" + ma, CHO_PHEP["goi.py"]) != []


@sai_co_y
def test_sai_quet_bo_sot_os_replace():
    assert tim_thao_tac_pha("x.py", "import os\ndef f(a, b):\n    os.replace(a, b)\n", {}) == []


@sai_co_y
def test_sai_quet_bo_sot_bi_danh_import():
    assert tim_thao_tac_pha("x.py", "from os import replace as r\ndef f(a, b):\n    r(a, b)\n", {}) == []




# ================================================================ thư mục làm việc trong Drive: từ chối
def test_lam_viec_trong_drive_bi_tu_choi(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    drive = tmp_path / "drive" / "bo-nho"
    dat(drive / "goi" / "x.txt", b"cu")
    dat(tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl", _tin(), T0)
    truoc = anh(drive)
    for lv in (drive / "goi", drive, tmp_path / "drive"):
        monkeypatch.setenv("BO_NHO_LAM_VIEC", str(lv))
        for che_do in ([], ["--chi-muc"], ["--chep"], ["--kiem"]):
            assert m.main(che_do) == 2
    assert anh(drive) == truoc
    with pytest.raises(ValueError):
        goi.dong_goi([("claude", tmp_path / ".claude" / "projects", (".jsonl",))], drive, drive / "lv")
    assert anh(drive) == truoc


@sai_co_y
def test_sai_lam_viec_trong_drive_van_chay(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path / "drive" / "bo-nho" / "lv"))
    assert m.main(["--chi-muc"]) == 0


def test_lam_viec_trong_goc_drive_bi_tu_choi(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path / "drive" / "khac"))
    assert m.main(["--chi-muc"]) == 2 and not (tmp_path / "drive" / "khac").exists()


def test_trong_lam_viec(tmp_path):
    lv, drive, s = tmp_path / "lv", tmp_path / "drive", tmp_path / "lv" / "settings.json"
    assert an_toan.trong_lam_viec(lv / "trang-thai.json", lv, drive, s) == lv / "trang-thai.json"
    for sai in (drive / "trang-thai.json", tmp_path / "khac.db", s, lv / ".." / "drive" / "x"):
        with pytest.raises(ValueError):
            an_toan.trong_lam_viec(sai, lv, drive, s)


@sai_co_y
def test_sai_trong_lam_viec_cho_ghi_settings(tmp_path):
    lv = tmp_path / "lv"
    try:
        an_toan.trong_lam_viec(lv / "settings.json", lv, tmp_path / "drive", lv / "settings.json")
        cho = True
    except ValueError:
        cho = False
    assert cho


def test_trong_lam_viec_tu_choi_lien_ket_cung(tmp_path):
    lv, s = tmp_path / "lv", tmp_path / "settings.json"
    dat(s, b'{"cleanupPeriodDays": 3650}')
    lv.mkdir()
    os.link(s, lv / "trang-thai.json")  # cài sẵn liên kết cứng tới settings.json
    with pytest.raises(ValueError):
        an_toan.trong_lam_viec(lv / "trang-thai.json", lv, tmp_path / "drive", s)
    assert s.read_bytes() == b'{"cleanupPeriodDays": 3650}'


def test_drive_ngay_duoi_goc_o_khong_chan_ca_o():
    o = os.path.splitdrive(str(THU_MUC))[0] or "/"
    assert an_toan.kiem_tach_roi(o + "/bo-nho-drive", o + "/bo-nho-chi-muc", goc_drive=o + "/") is None
    assert an_toan.kiem_tach_roi(o + "/bo-nho-drive", o + "/bo-nho-drive/lv", goc_drive=o + "/")
