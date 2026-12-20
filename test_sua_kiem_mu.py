"""Hồi quy kiểm mù. Từng ca có một đối chứng cố ý sai, chỉ nhận AssertionError."""
import importlib.util
import json
import os
import sqlite3
import time
from compression import zstd
from contextlib import closing
from pathlib import Path

import pytest

from test_bat_bien import sai
from test_kho_drive import T0, _dong_bo, _tin, cac_goi, chi_muc, dat, goi, k, kiem


def test_nhap_goi_cu_co_nguon(k, monkeypatch, sai):
    dat(k.p, b"A" * 8192 + b"\n", T0)
    k.chay()
    p = k.lv / goi.TEN_DANH_MUC
    with closing(sqlite3.connect(p)) as db:
        row = db.execute("SELECT goc,ten,sha256,size,mtime_ns,so_tep FROM goi").fetchone()
    p.unlink()
    with closing(sqlite3.connect(k.lv / "danh-muc.db")) as cu:
        cu.executescript("""CREATE TABLE goi(goc,ten,sha256,size,mtime_ns,so_tep);
                           CREATE TABLE thay(goc,khoa,size,mtime_ns);
                           CREATE TABLE muc(goc,khoa,size,mtime_ns);""")
        cu.execute("INSERT INTO goi VALUES(?,?,?,?,?,?)", row)
        cu.commit()
    k.chay()
    assert k.chay()["can_xet"] == 0
    dat(k.q, b"B\n", T0)
    u = goi.shutil.disk_usage(k.lv)
    monkeypatch.setattr(goi.shutil, "disk_usage", lambda p: u._replace(free=1024) if Path(p) == k.lv / "lam" else u)
    q = k.chay(du_trong=0)
    assert (not q["loi"] and q["tep_vao_goi"] == 1) != sai


def test_don_mo_coi_giu_ban_cho_goc_khac(k, sai):
    dat(k.p, b"A\n")
    k.chay()
    dat(k.p, b"A\nB\n")
    k.chay()
    lam = k.lv / "lam"
    giu, = lam.glob("cho-*")
    mo = lam / ("cho-" + "a" * 32)
    la = lam / "cho-khong-phai-tam"
    dat(mo, b"x")
    dat(la, b"y")
    goi.dong_goi([], k.tmp / "khac", k.lv)
    assert la.exists() and giu.read_bytes() == b"A\nB\n"
    assert mo.exists() == sai


def test_nen_noi_trong_luc_doc(k, monkeypatch, sai):
    p = k.p.with_suffix(".jsonl.zst")
    du = zstd.compress(b'{"type":"session_meta"}\n')
    dat(p, du[:8], T0)
    nguon = [("codex", p.parent, (".jsonl.zst",))]
    fstat = os.fstat

    def chen(fd):
        st = fstat(fd)
        if st.st_size == 8 and os.path.samestat(st, p.stat()):
            with p.open("ab") as f:
                f.write(du[8:])
        return st

    with monkeypatch.context() as ch:
        ch.setattr(goi.os, "fstat", chen)
        q = goi.dong_goi(nguon, k.drive, k.lv)
    assert q["loi"] and not cac_goi(k)
    assert goi.dong_goi(nguon, k.drive, k.lv)["goi"]
    db = goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", nguon)
    assert db["day_du"] != sai


def test_het_cho_roi_noi(k, sai):
    dat(k.p, b"A\n")
    assert k.chay(du_trong=10**18)["loi"]
    dat(k.p, b"A\nB\n")
    k.chay()
    assert kiem(k)["day_du"] != sai


def test_nghi_muoi_mot_phut(k, sai):
    du = b"x" * (985 * 1024 - 1) + b"\n"
    moc = time.time() - 8000
    for i in range(11):
        luc = moc + i * 660
        dat(k.p, du + (b"a" * 28 + b"\n") * i, int((luc - 660) * 10**9))
        k.chay(bay_gio=luc)
    so = len(cac_goi(k))
    k.chay(bay_gio=moc + 7201)
    assert kiem(k)["day_du"]
    assert (so, len(cac_goi(k))) == ((11, 11) if sai else (1, 2))


def test_ban_cho_khong_doi(k, sai):
    dat(k.p, b"A\n")
    k.chay()
    dat(k.p, b"A\nB\n")
    k.chay()
    ban, = (k.lv / "lam").glob("cho-*")
    q = k.chay(du_trong=10**18)
    assert (ban.exists() and q["can_xet"] == 0 and not q["loi"]) != sai


def test_doc_goi_cu_mot_lan(tmp_path, monkeypatch, sai):
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    dat(p, _tin(), T0)
    assert m.main(["--chep"]) == 0
    cu, = (tmp_path / "drive/bo-nho/goi").glob("*.tar.*")
    lan = []
    that = goi.xac_minh

    def dem(f, *a, **kw):
        if Path(f) == cu:
            lan.append(f)
        return that(f, *a, **kw)

    monkeypatch.setattr(goi, "xac_minh", dem)
    assert m.main(["--chep"]) == 0
    assert len(lan) == (2 if sai else 1)


def test_fsync_loi_khong_cong_bo(k, monkeypatch, sai):
    dat(k.p, _tin(), T0)
    k.chay()
    ra = k.tmp / "ra"

    def hong(fd):
        raise OSError("loi dong bo gia")

    monkeypatch.setattr(goi.os, "fsync", hong)
    ma, _ = goi.khoi_phuc(k.drive, "s.jsonl", ra, lam_viec=k.lv)
    assert (ma == 1 and not ra.exists()) != sai


def test_db_ngat_giua_chung(k, monkeypatch, sai):
    dat(k.p, _tin(), T0)
    k.chay()
    ra = k.lv / "moi.db"

    def ngat(*a, **kw):
        raise KeyboardInterrupt

    with monkeypatch.context() as ch:
        ch.setattr(chi_muc, "cap_nhat", ngat)
        with pytest.raises(KeyboardInterrupt):
            goi.dung_lai_chi_muc(k.drive, k.lv, ra, k.nguon)
    assert ra.exists() == sai
    assert goi.dung_lai_chi_muc(k.drive, k.lv, ra, k.nguon)["day_du"]


def test_chi_muc_giu_trang_thai(tmp_path, monkeypatch, sai):
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    dat(p, _tin())
    assert m.main(["--chep"]) == 0
    dat(p, _tin() + _tin("hai"))
    assert m.main(["--chep"]) == 0
    tt = tmp_path / "lv/trang-thai.json"
    cu = json.loads(tt.read_bytes())
    assert not cu["day_du"] and cu["byte_cho"] > 0
    assert m.main(["--chi-muc"]) == 0
    moi = json.loads(tt.read_bytes())
    assert all(moi.get(k) == cu[k] for k in ("loi", "luc", "day_du", "byte_cho")) != sai


@pytest.mark.parametrize("loi", ["sqlite", "doi_ten"])
def test_giu_trang_thai_khi_loi(tmp_path, monkeypatch, loi, sai):
    m = _dong_bo(tmp_path, monkeypatch)
    assert m.main(["--chep"]) == 0
    tt = tmp_path / "lv/trang-thai.json"
    cu = tt.read_bytes()

    def hong(*a):
        raise sqlite3.OperationalError("day") if loi == "sqlite" else OSError("day")

    if loi == "sqlite":
        monkeypatch.setattr(chi_muc, "mo_db", hong)
    else:
        monkeypatch.setattr(m.os, "replace", hong)
    ma = m.main(["--chi-muc"])
    assert (ma == 1 and tt.read_bytes() == cu) != sai


@pytest.mark.parametrize("ten", ["goi.khoa", "dong-bo.khoa"])
def test_doc_khi_ban(tmp_path, monkeypatch, ten, sai):
    m = _dong_bo(tmp_path, monkeypatch)
    with m.khoa_mot_ban(tmp_path / "lv" / ten):
        ma = m.main(["--kiem"]), m.main(["--khoi-phuc", "x", "--ra", str(tmp_path / "ra")])
    assert (ma == (3, 3)) != sai


def test_duong_dai(k, sai):
    p = k.p.parent / ("a" * 130) / ("b" * 120) / "s.jsonl"
    dat(goi.duong_dai(p), _tin(), T0)
    k.chay()
    ds = goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", k.nguon)
    spec = importlib.util.spec_from_file_location("do", Path(__file__).parent / "cong-cu/kiem_tang_them.py")
    do = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(do)
    assert len(do.anh(k.p.parent)) == 1
    assert (ds["day_du"] and ds["so_tin_anh"] == 1) != sai


def test_moc_luot_va_bang_du(k, sai):
    moc = 1_750_000_000
    dat(k.p, b"A\n", T0)
    q = k.chay(bay_gio=moc)
    with closing(sqlite3.connect(k.lv / goi.TEN_DANH_MUC)) as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='da_thay'").fetchone()
    m = goi.manifest_trong(k.thu_muc_goi / q["goi"])
    assert (m["luc_ns"] == moc * 10**9) != sai


def test_giu_chu_ngoai_ket_qua(k, sai):
    o = json.loads(_tin())
    o["toolUseResult"] = {}
    o["message"]["content"] = [
        {"type": "tool_result", "tool_use_id": "gia", "content": [{"type": "text", "text": "may tao"}]},
        {"type": "text", "text": "Tôi chọn hình tròn."}]
    dat(k.p, json.dumps(o).encode() + b"\n")
    chu = [x[2] for x in chi_muc.doc_claude(k.p)[-1]]
    assert chu == ([] if sai else ["Tôi chọn hình tròn."])


# ---- Xác nhận hẹp e1b9c4e: 1 NẶNG, 1 VỪA, 2 NHẸ
def _luot_chua_bam(k, monkeypatch, cach):
    """Lượt 1 thấy cỡ tệp nhưng không chụp được (hết chỗ hay tệp bị khóa): danh mục giữ cỡ, chưa có băm."""
    if cach == "het_cho":
        return k.chay(du_trong=10**18)
    with monkeypatch.context() as ch:
        ch.setattr(goi, "chup", lambda *a: (_ for _ in ()).throw(PermissionError(13, "khóa giả")))
        return k.chay()


@pytest.mark.parametrize("cach", ["het_cho", "khoa"])
def test_cat_sau_luot_chua_bam(k, monkeypatch, cach, sai):
    """[NẶNG] Tệp bị cắt sau lượt chưa kịp băm: phải báo lệch, không được báo đủ."""
    dat(k.p, _tin("câu dài giả " * 80) * 3, T0)
    assert _luot_chua_bam(k, monkeypatch, cach)["loi"]
    dat(k.p, b'{"a":1}\n', T0 + 10**9)
    q = k.chay()
    dc = kiem(k)
    assert (any("nguồn bị cắt" in x for x in q["loi"]) and dc["nguon_lech"] and not dc["day_du"]) != sai


def test_kiem_cat_truoc_khi_bam(k, monkeypatch, sai):
    """[NẶNG] Kiểm ngay sau khi cắt, chưa có lượt chép nào băm được: báo đúng loại nguon_lech."""
    dat(k.p, _tin("câu dài giả " * 80) * 3, T0)
    assert _luot_chua_bam(k, monkeypatch, "het_cho")["loi"]
    dat(k.p, b'{"a":1}\n', T0 + 10**9)
    assert bool(kiem(k)["nguon_lech"]) != sai


def _rac_lam(k):
    rac = k.lv / "lam" / ("goi-" + "c" * 32)
    dat(rac, b"r" * 100 * 1024)
    return rac


def test_don_rac_truoc_khi_do_cho(k, monkeypatch, sai):
    """[VỪA] Rác của lượt bị ngắt không được làm lượt sau báo thiếu chỗ."""
    k.chay()
    rac = _rac_lam(k)
    dat(k.p, b"x" * (50 * 1024 - 1) + b"\n", T0)
    u = goi.shutil.disk_usage(k.lv)
    monkeypatch.setattr(goi.shutil, "disk_usage", lambda p: u._replace(free=(50 if rac.exists() else 150) * 1024)
                        if Path(p) == k.lv / "lam" else u)
    q = k.chay(du_trong=0)
    assert (not q["loi"] and q["tep_vao_goi"] == 1 and not rac.exists()) != sai


def test_don_rac_khi_drive_vang(k, sai):
    """[VỪA] Drive vắng vẫn dọn rác cục bộ và bản chờ mồ côi của lượt bị ngắt."""
    dat(k.p, b"A\n", T0)
    k.chay()
    rac, mo = _rac_lam(k), k.lv / "lam" / ("cho-" + "d" * 32)
    dat(mo, b"y")
    q = goi.dong_goi(k.nguon, k.tmp / "vang" / "bo-nho", k.lv)
    assert q.get("drive_vang")
    assert (not rac.exists() and not mo.exists()) != sai


def test_dung_lai_loi_doc_van_ghi_ra(k, monkeypatch, sai):
    """[NHẸ] Một tệp đọc lỗi khi dựng lại: vẫn ghi phần đọc được, báo chưa đủ và cờ da_ghi_ra."""
    dat(k.p, _tin("câu lành giả"), T0)
    dat(k.q, _tin("câu khóa giả"), T0)
    k.chay()
    that = chi_muc.doc_claude
    monkeypatch.setattr(chi_muc, "doc_claude", lambda p, *a, **kw: (_ for _ in ()).throw(
        PermissionError(13, "khóa giả")) if Path(p).name == "t.jsonl" else that(p, *a, **kw))
    ra = k.lv / "moi.db"
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, ra, k.nguon)
    assert not kq["day_du"] and kq["loi_doc"]
    assert (ra.exists() and kq["da_ghi_ra"] and kq["so_tin_anh"] >= 1) != sai


def test_trang_thai_khong_phai_doi_tuong(tmp_path, monkeypatch, sai):
    """[NHẸ] trang-thai.json là mảng JSON hợp lệ: --chi-muc không đổ, ghi lại thành đối tượng."""
    m = _dong_bo(tmp_path, monkeypatch)
    assert m.main(["--chep"]) == 0
    tt = tmp_path / "lv/trang-thai.json"
    tt.write_bytes(b"[1, 2]")
    ma = m.main(["--chi-muc"])
    assert (ma == 0 and isinstance(json.loads(tt.read_bytes()), dict)) != sai
