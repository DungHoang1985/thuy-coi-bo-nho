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
    dat(mo, b"A\n")  # tiền tố của nguồn còn trên máy: thu hồi được
    dat(la, b"y")
    goi.dong_goi(k.nguon, k.tmp / "khac", k.lv)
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
    assert bool(any("nguồn bị cắt" in x for x in q["loi"]) and dc["nguon_lech"] and not dc["day_du"]) != sai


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
    assert bool(not q["loi"] and q["tep_vao_goi"] == 1 and not rac.exists()) != sai


def test_don_rac_khi_drive_vang(k, sai):
    """[VỪA] Drive vắng vẫn dọn rác cục bộ và bản chờ mồ côi của lượt bị ngắt."""
    dat(k.p, b"A\n", T0)
    k.chay()
    rac, mo = _rac_lam(k), k.lv / "lam" / ("cho-" + "d" * 32)
    dat(mo, b"A\nB")  # tiền tố của bản chờ lượt này sẽ chụp
    dat(k.p, b"A\nB\n", T0)
    q = goi.dong_goi(k.nguon, k.tmp / "vang" / "bo-nho", k.lv)
    assert q.get("drive_vang")
    assert bool(not rac.exists() and not mo.exists()) != sai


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
    assert bool(ra.exists() and kq["so_tin_anh"] >= 1) != sai


@pytest.mark.parametrize("cu", [b"[1, 2]", b"\xff{hong"])
def test_trang_thai_khong_phai_doi_tuong(tmp_path, monkeypatch, cu, sai):
    """[NHẸ] trang-thai.json là mảng JSON hay hỏng: --chi-muc không đổ, ghi lại thành đối tượng."""
    m = _dong_bo(tmp_path, monkeypatch)
    assert m.main(["--chep"]) == 0
    tt = tmp_path / "lv/trang-thai.json"
    tt.write_bytes(cu)
    ma = m.main(["--chi-muc"])
    assert bool(ma == 0 and isinstance(json.loads(tt.read_bytes()), dict)) != sai


def test_chua_bam_roi_dai_them_khong_lech(k, sai):
    """Đối chứng của [NẶNG]: chưa băm rồi tệp chỉ dài thêm thì không được báo lệch."""
    dat(k.p, _tin("câu một giả"), T0)
    assert k.chay(du_trong=10**18)["loi"]
    dat(k.p, _tin("câu một giả") + _tin("câu hai giả"), T0 + 10**9)
    q = k.chay()
    dc = kiem(k)
    assert bool(not q["loi"] and not dc["nguon_lech"] and dc["day_du"]) != sai


def test_tep_tam_bi_giu_khong_chan_chup(k, monkeypatch, sai):
    """Phản biện 8d0be80: tệp tạm bị chương trình khác giữ thì chỉ cảnh báo, vẫn chụp nguồn."""
    k.chay()
    rac = _rac_lam(k)
    that = goi._xoa_cuc_bo

    def giu(p, lv):
        if Path(p).name == rac.name:
            raise PermissionError(32, "tệp đang bị giữ (giả)")
        return that(p, lv)

    monkeypatch.setattr(goi, "_xoa_cuc_bo", giu)
    dat(k.p, _tin(), T0)
    q = k.chay()
    assert any("chưa dọn được" in x for x in q["canh_bao"])
    assert bool(q["tep_vao_goi"] == 1) != sai


# ---- Helium (kiểm mù độc lập 0218cab)
def test_het_cho_tep_lon_van_chup_tep_nho(k, monkeypatch, sai):
    """[1] Hết chỗ cho tệp lớn: tệp nhỏ phía sau vẫn được chụp và đưa lên (continue, không break)."""
    # os.walk không bảo đảm thứ tự. Nếu gặp tệp nhỏ trước, break cũng cho cùng kết quả.
    liet_ke = chi_muc.liet_ke
    monkeypatch.setattr(chi_muc, "liet_ke", lambda *a, **kw: sorted(
        liet_ke(*a, **kw), key=lambda x: -x[2].st_size))
    dat(k.p, b"x" * (100 * 1024 - 1) + b"\n", T0)
    dat(k.q, b"y\n", T0)
    k.lv.mkdir(parents=True, exist_ok=True)
    u = goi.shutil.disk_usage(k.lv)
    monkeypatch.setattr(goi.shutil, "disk_usage",
                        lambda p: u._replace(free=10 * 1024) if Path(p) == k.lv / "lam" else u)
    q = k.chay(du_trong=0)
    assert any("không đủ chỗ" in x for x in q["loi"])
    assert bool(q["tep_vao_goi"] == 1) != sai


def _goi_la(k, chu):
    """Gói thật của một kho khác, đặt vào kho này dưới tên mang tiền tố băm sai."""
    khac = k.tmp / "khac"
    dat(khac / "a" / "s.jsonl", _tin(chu).replace(b'"u1"', b'"u9"'), T0)  # khác uuid: không gộp với tin thật
    q = goi.dong_goi([("claude", khac, (".jsonl",))], k.tmp / "drive-khac", k.tmp / "lv-khac")
    g = k.tmp / "drive-khac" / "goi" / q["goi"]
    ten = q["goi"][:16] + "000000000000" + goi.DUOI_GOI
    dat(k.thu_muc_goi / ten, g.read_bytes())
    return ten


def test_goi_lech_bam_ten_khong_dung(k, sai):
    """[5] Gói có băm lệch tiền tố trong tên: báo hỏng và KHÔNG được dựng lại chỉ mục từ nó."""
    dat(k.p, _tin("câu thật giả"), T0)
    k.chay()
    _goi_la(k, "câu gài vào")
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", k.nguon)
    assert any("băm lệch tên gói" in x for x in kq["goi_loi"])
    assert bool(kq["so_tin_anh"] == 1) != sai


def test_ghi_de_cung_co_khi_doc(k, monkeypatch, sai):
    """[6] Nguồn bị ghi đè cùng cỡ trong lúc đọc: không lưu bản chụp lượt này."""
    dat(k.p, b"OLD1\nOLD2\n", T0)
    fstat, lan = os.fstat, []

    def de(fd):
        st = fstat(fd)
        if st.st_size == 10 and os.path.samestat(st, k.p.stat()):
            lan.append(1)
            if len(lan) == 2:  # lúc đọc xong: bản chụp là OLD, nguồn đã thành NEW
                k.p.write_bytes(b"NEW1\nNEW2\n")
                os.utime(k.p, ns=(T0 + 10**9, T0 + 10**9))
                st = fstat(fd)
        return st

    with monkeypatch.context() as ch:
        ch.setattr(goi.os, "fstat", de)
        q = goi.dong_goi(k.nguon, k.drive, k.lv)
    assert bool(any("ghi đè" in x for x in q["loi"]) and not cac_goi(k)) != sai


def test_chi_doi_mtime_khi_doc_khong_bao_ghi_de(k, monkeypatch, sai):
    """Phản biện 9ed1bc8: NTFS cập nhật mtime lúc bên ghi đóng tệp, nội dung y nguyên: không báo ghi đè."""
    dat(k.p, b"OLD1\nOLD2\n", T0)
    fstat, lan = os.fstat, []

    def dong(fd):
        st = fstat(fd)
        if st.st_size == 10 and os.path.samestat(st, k.p.stat()):
            lan.append(1)
            if len(lan) == 2:
                os.utime(k.p, ns=(T0 + 10**9, T0 + 10**9))
                st = fstat(fd)
        return st

    with monkeypatch.context() as ch:
        ch.setattr(goi.os, "fstat", dong)
        q = goi.dong_goi(k.nguon, k.drive, k.lv)
    assert bool(not q["loi"] and cac_goi(k)) != sai


def test_ban_sao_xung_dot_drive(k, sai):
    """[7] Bản sao xung đột «… (1).tar.zst» trong goi/: báo tep_la, không báo đủ."""
    dat(k.p, _tin(), T0)
    g = k.chay()["goi"]
    dat(k.thu_muc_goi / g.replace(goi.DUOI_GOI, " (1)" + goi.DUOI_GOI), (k.thu_muc_goi / g).read_bytes())
    dat(k.thu_muc_goi / "desktop.ini", b"[x]")
    dc = kiem(k)
    assert len(dc["tep_la"]) == 1
    kq = goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", k.nguon)
    assert kq["can_xu_ly_tay"] and not any("tep_la" in x for x in kq["can_thu_lai"])
    assert bool(not dc["day_du"] and not kq["day_du"]) != sai


def test_chi_muc_ban_cut_ra_ma_1(tmp_path, monkeypatch, sai):
    """[8] --chi-muc gặp bản lưu cũ vắng, hỏng hay cụt: mã khác 0."""
    m = _dong_bo(tmp_path, monkeypatch)
    dat(tmp_path / ".claude/projects/p/x.jsonl", _tin())
    assert m.main(["--chi-muc"]) == 0
    that = m.chi_muc.cap_nhat

    def cut(*a, **kw):
        r = that(*a, **kw)
        r["ban_cut"] = ["claude/p/x.jsonl.v-1: cụt (giả)"]
        return r

    monkeypatch.setattr(m.chi_muc, "cap_nhat", cut)
    assert bool(m.main(["--chi-muc"]) == 1) != sai


@pytest.mark.parametrize("truong", ["size", "size_nguon", "mtime_ns", "luc_ns"])
def test_manifest_bool_khong_la_so(k, truong, sai):
    """[10] bool không được nhận là số nguyên trong manifest trong."""
    dat(k.p, _tin(), T0)
    m = goi.manifest_trong(k.thu_muc_goi / k.chay()["goi"])
    (m if truong == "luc_ns" else m["tep"][0])[truong] = True
    try:
        goi._hop_le(m)
        nhan = True
    except ValueError:
        nhan = False
    assert bool(not nhan) != sai


def test_hai_manifest_trong(k, tmp_path, sai):
    """[12] Gói có hai MANIFEST.json: báo lỗi gói, không lấy bản sau."""
    import io
    import tarfile
    dat(k.p, _tin(), T0)
    g = k.thu_muc_goi / k.chay()["goi"]
    m = goi.manifest_trong(g)
    with tarfile.open(g, "r:*") as t:
        muc = [(x, t.extractfile(x).read()) for x in t.getmembers() if x.name != goi.TEN_MANIFEST_TRONG]
    p = tmp_path / "hai.tar"
    with tarfile.open(p, "w") as t:
        for luc in (1, 999):
            du = json.dumps(dict(m, luc_ns=luc)).encode()
            ti = tarfile.TarInfo(goi.TEN_MANIFEST_TRONG)
            ti.size = len(du)
            t.addfile(ti, io.BytesIO(du))
        for x, du in muc:
            t.addfile(x, io.BytesIO(du))
    assert bool(goi.doc_goi(p).loi is not None) != sai


def test_lich_orca_loi_co_canh_bao(tmp_path, monkeypatch, sai):
    """[16] Lịch Orca có prompt không phải chuỗi hay lệnh orca lỗi: vẫn giữ prompt tốt, có cảnh báo."""
    from types import SimpleNamespace
    m = _dong_bo(tmp_path, monkeypatch)
    monkeypatch.setattr(m.shutil, "which", lambda _: "orca")
    ra = json.dumps({"result": [{"prompt": "lịch tốt"}, {"prompt": 5}, "rác"]})
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0, stdout=ra))
    db = sqlite3.connect(":memory:")
    canh = []
    assert m.lich_orca(db, canh) == ["lịch tốt"]
    assert bool(len(canh) == 1) != sai


# ---- Duet kiểm mù PR #1 (e1b9c4e)
def test_mo_coi_khi_chua_co_goi_khong_xoa(k, sai):
    """[1] Lượt đầu đưa lên lỗi, mất danh mục, nguồn bị dọn: bản chờ duy nhất phải còn và bị báo."""
    dat(k.p, _tin("câu chỉ còn ở bản chờ"), T0)
    assert k.chay(du_trong_drive=10**18)["loi"] and not cac_goi(k)
    (k.lv / goi.TEN_DANH_MUC).unlink()
    k.p.unlink()
    dat(k.q, _tin("phiên mới"), T0)  # gói mới lên Drive: danh mục lại «có gói», vẫn không chứng minh gì cho bản chờ
    for _ in range(3):
        k.chay()
    assert cac_goi(k)
    ban = list((k.lv / "lam").glob("cho-*"))
    dc = kiem(k)
    assert bool(ban and dc["cho_mo_coi"] and not dc["day_du"]) != sai


@pytest.mark.parametrize("du", [b"A\n"])
def test_mo_coi_da_luu_tren_drive_thi_thu_hoi(k, du, sai):
    """Bản chờ mồ côi có nội dung cả tệp đã nằm trong gói tốt: thu hồi, không báo."""
    dat(k.p, b"A\n", T0)
    k.chay()
    k.p.unlink()
    mo = k.lv / "lam" / ("cho-" + "e" * 32)
    dat(mo, du)
    k.chay()
    assert bool(not mo.exists() and not kiem(k)["cho_mo_coi"]) != sai


def test_zst_cut_dung_yen_van_luu(tmp_path, sai):
    """[2] .jsonl.zst cụt đã đứng yên: vẫn lưu byte (nguồn bị dọn không mất), giữ báo động nen_cut."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    p = tmp_path / "n" / "r.jsonl.zst"
    dat(p, zstd.compress(b'{"type":"session_meta"}\n' * 50)[:8], T0)
    luot = goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    assert any("cụt" in x for x in luot["loi"])
    dc = goi.kiem(nguon, tmp_path / "drive", tmp_path / "lv")
    assert dc["nen_cut"] and not dc["day_du"]
    assert bool(luot["goi"]) != sai


def test_zst_cut_dang_ghi_cho(tmp_path, sai):
    """[2] .jsonl.zst cụt mà vừa đổi (đang ghi): chờ bản trọn, không lưu."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    dat(tmp_path / "n" / "r.jsonl.zst", zstd.compress(b'{"type":"session_meta"}\n' * 50)[:8])
    luot = goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    assert bool(luot["loi"] and luot["goi"] is None and not list((tmp_path / "lv/lam").glob("cho-*"))) != sai


def test_zst_them_khung_khi_doc(k, monkeypatch, sai):
    """[3] zst đủ khung nhưng có khung mới nối vào trong lúc đọc: không lưu bản lượt này."""
    p = k.p.with_suffix(".jsonl.zst")
    k1, k2 = zstd.compress(b'{"a":1}\n'), zstd.compress(b'{"a":2}\n')
    dat(p, k1, T0)
    nguon = [("codex", p.parent, (".jsonl.zst",))]
    fstat = os.fstat

    def noi(fd):
        st = fstat(fd)
        if st.st_size == len(k1) and os.path.samestat(st, p.stat()):
            with p.open("ab") as f:
                f.write(k2)
        return st

    with monkeypatch.context() as ch:
        ch.setattr(goi.os, "fstat", noi)
        q = goi.dong_goi(nguon, k.drive, k.lv)
    assert bool(any("đang đổi" in x for x in q["loi"]) and not q["goi"]) != sai


def test_ban_cho_hong_thi_chup_lai(k, sai):
    """[3] Bản chờ trên ổ bị đổi nội dung (cùng cỡ): lượt sau chụp lại, không kẹt «sai băm»."""
    dat(k.p, b"A\n")
    k.chay()
    dat(k.p, b"A\nB\n")
    k.chay()
    ban, = (k.lv / "lam").glob("cho-*")
    ban.write_bytes(b"A\nX\n")
    q = k.chay()
    assert bool(not any("sai băm" in x for x in q["loi"])) != sai


def test_da_doc_doi_dau_tep_thi_doc_lai(k, sai):
    """[3] Gói bị đổi sau khi lượt chép đã đọc: --kiem cùng lượt không được dùng lại kết quả cũ."""
    dat(k.p, _tin(), T0)
    g = k.thu_muc_goi / k.chay()["goi"]
    da_doc = {}
    goi.dong_goi(k.nguon, k.drive, k.lv, da_doc=da_doc)  # lượt chép đọc gói đã có, ghi nhớ cho --kiem
    assert g.name in da_doc
    du = bytearray(g.read_bytes())
    du[len(du) // 2] ^= 0xFF
    g.write_bytes(bytes(du))
    os.utime(g, ns=(T0 + 5 * 10**9, T0 + 5 * 10**9))
    assert bool(kiem(k, da_doc=da_doc)["goi_hong"]) != sai


def test_ban_cho_zst_cu_dang_ghi_khong_dua_len(k, monkeypatch, sai):
    """[3] Bản chờ .zst cụt do phiên bản cũ tạo, nguồn còn đang ghi: không đưa lên."""
    p = k.p.with_suffix(".jsonl.zst")
    dat(p, zstd.compress(b'{"a":1}\n' * 50)[:8])
    nguon = [("codex", p.parent, (".jsonl.zst",))]
    with monkeypatch.context() as ch:  # phiên bản cũ: chưa kiểm khung, lượt đưa lên lỗi
        ch.setattr(goi, "_kiem_zst", lambda *a: None)
        ch.setattr(goi, "_dua_len", lambda *a: None)
        goi.dong_goi(nguon, k.drive, k.lv)
    assert list((k.lv / "lam").glob("cho-*"))
    q = goi.dong_goi(nguon, k.drive, k.lv)
    assert bool(q["goi"] is None and any("khung" in x for x in q["loi"])) != sai


def test_nghi_noi_hon_mot_phan_tram_thi_chep(k, sai):
    """[3] Phiên đã nghỉ, phần nối 5% (> 1%): chép ngay, không hoãn."""
    moc = time.time() - 3000
    du = b"x" * (100 * 1024 - 1) + b"\n"
    dat(k.p, du, int((moc - 1000) * 10**9))
    assert k.chay(bay_gio=moc)["goi"]
    dat(k.p, du + b"y" * (5 * 1024 - 1) + b"\n", int((moc + 100) * 10**9))
    q = k.chay(bay_gio=moc + 100 + goi.DANG_GHI_GIAY + 1)
    assert bool(q["hoan_nguong"] == 0 and q["goi"]) != sai


def test_dung_lai_khac_o_tu_choi_som(k, monkeypatch, sai):
    """[NHẸ] Đích dựng lại ở ổ khác thư mục làm việc: từ chối ngay, rõ lý do."""
    from types import SimpleNamespace
    dat(k.p, _tin(), T0)
    k.chay()
    that = goi.os.stat
    monkeypatch.setattr(goi.os, "stat", lambda p, *a, **kw: SimpleNamespace(st_dev=-1)
                        if str(p).endswith("khac-o") else that(p, *a, **kw))
    try:
        goi.dung_lai_chi_muc(k.drive, k.lv, k.tmp / "khac-o" / "moi.db", k.nguon)
        tu_choi = False
    except ValueError:
        tu_choi = True
    assert tu_choi != sai


def test_dot_bien_bao_khi_song(monkeypatch, sai):
    """Phép thử đột biến phải báo mã 1 khi một đột biến không làm ca nào trượt."""
    spec = importlib.util.spec_from_file_location("dot_bien", Path(__file__).parent / "cong-cu/dot_bien.py")
    dot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dot)
    # Đổi một chú thích: không ca nào trượt, đột biến sống.
    monkeypatch.setattr(dot, "DOT_BIEN", [("goi.py", "# Báo động thử lại không gỡ được: cần người xem rồi xử lý tay.",
                                           "# chu thich doi", "chua_bam_roi_dai_them")])
    assert (dot.main() == 1) != sai


def test_zst_cut_mat_danh_muc_van_bao(tmp_path, sai):
    """[2] Mất danh mục sau khi đã lưu .zst cụt: lượt sau chụp lại vẫn ghi nhận cụt, --kiem vẫn báo nen_cut."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    dat(tmp_path / "n" / "r.jsonl.zst", zstd.compress(b'{"type":"session_meta"}\n' * 50)[:8], T0)
    assert goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")["goi"]
    (tmp_path / "lv" / goi.TEN_DANH_MUC).unlink()
    goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    assert bool(goi.kiem(nguon, tmp_path / "drive", tmp_path / "lv")["nen_cut"]) != sai


@pytest.mark.parametrize("du", [b"khong xuong dong", zstd.compress(b'{"a":1}')])
def test_mo_coi_khong_dong_khong_khop_tep_rong(k, du, sai):
    """Phản biện 1a3ec36: bản chờ không có «\\n» (zstd) không được coi là «đã lưu» nhờ một tệp rỗng trong gói."""
    dat(k.p, b"", T0)
    dat(k.q, b"x\n", T0)
    k.chay()
    mo = k.lv / "lam" / ("cho-" + "f" * 32)
    assert b"\n" not in du
    dat(mo, du)
    k.chay()
    assert bool(mo.exists() and kiem(k)["cho_mo_coi"]) != sai


def test_mo_coi_tien_to_nguon_chua_chup_duoc(k, monkeypatch, sai):
    """Phản biện 1a3ec36: bản chờ là tiền tố của nguồn sống nhưng lượt này chụp nguồn lỗi: phải giữ."""
    dat(k.p, b"A\nB\n", T0)
    mo = k.lv / "lam" / ("cho-" + "9" * 32)
    dat(mo, b"A\n")
    monkeypatch.setattr(goi, "chup", lambda *a, **kw: (_ for _ in ()).throw(PermissionError(13, "khóa giả")))
    k.chay()
    assert mo.exists() != sai


def test_mo_coi_zstd_khong_cat_theo_dong(k, sai):
    """Phản biện 716cd89: dữ liệu zstd không được so «tới hết dòng cuối» (byte 0x0A trong dữ liệu nén vô nghĩa)."""
    dau = b"\x28\xb5\x2f\xfd" + b"nen gia\n"
    dat(k.p, dau, T0)  # gói tốt có đúng phần «tới dòng cuối» của bản mồ côi
    k.chay()
    k.p.unlink()
    mo = k.lv / "lam" / ("cho-" + "8" * 32)
    dat(mo, dau + b"duoi nen")
    k.chay()
    assert mo.exists() != sai


# ---- Xác nhận hẹp 9cfa319 (Helium 2 VỪA, Neon 2 NHẸ, Helium NHẸ)
def _zst_cut(p, mtime=T0):
    dat(p, zstd.compress(b'{"type":"session_meta"}\n' * 50)[:8], mtime)


def test_zst_cut_nguon_mat_khi_drive_vang(tmp_path, sai):
    """[VỪA 1] .zst cụt đã ghi nhận lúc chụp, nguồn bị dọn khi Drive vắng: lượt Drive về đưa lên, không báo lặp."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    p, drive = tmp_path / "n" / "r.jsonl.zst", tmp_path / "g" / "bo-nho"
    _zst_cut(p)
    assert goi.dong_goi(nguon, drive, tmp_path / "lv").get("drive_vang")
    p.unlink()
    (tmp_path / "g").mkdir()
    q = goi.dong_goi(nguon, drive, tmp_path / "lv")
    assert q["goi"]
    assert bool(not any("khung" in x for x in q["loi"])) != sai


def test_zst_cut_cu_nguon_mat_van_dua_len(tmp_path, monkeypatch, sai):
    """[VỪA 1] Bản chờ .zst cụt do phiên bản cũ tạo (chưa ghi nhận cụt), nguồn đã mất: bản duy nhất, đưa lên."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    p, drive = tmp_path / "n" / "r.jsonl.zst", tmp_path / "g" / "bo-nho"
    _zst_cut(p)
    with monkeypatch.context() as ch:
        ch.setattr(goi, "_kiem_zst", lambda *a: None)
        goi.dong_goi(nguon, drive, tmp_path / "lv")
    p.unlink()
    (tmp_path / "g").mkdir()
    assert bool(goi.dong_goi(nguon, drive, tmp_path / "lv")["goi"]) != sai


@pytest.mark.parametrize("du", [b'{"a":1}\n{"type":"user","text":"dong tron thieu xuong dong"}',
                                b'{"a":1}\n\x50\x2a\x4d\x18\x04\x00\x00\x00\x0aduoi'])
def test_mo_coi_duoi_chua_luu_thi_giu(k, du, sai):
    """[VỪA 2] Phần sau «\\n» cuối của bản mồ côi chưa từng được lưu (dòng JSON trọn thiếu «\\n», khung zstd
    skippable): không được coi là đã lưu nhờ phần đầu trùng một mục trong gói."""
    dat(k.p, b'{"a":1}\n', T0)
    k.chay()
    k.p.unlink()
    mo = k.lv / "lam" / ("cho-" + "7" * 32)
    dat(mo, du)
    k.chay()
    assert bool(mo.exists() and kiem(k)["cho_mo_coi"]) != sai


def test_mo_coi_rong_thu_hoi(k, sai):
    """[Neon NHẸ 1] Bản chờ mồ côi 0 byte (mất điện ngay sau khi tạo): không có gì để mất, thu hồi."""
    dat(k.p, b"A\n", T0)
    k.chay()
    mo = k.lv / "lam" / ("cho-" + "6" * 32)
    dat(mo, b"")
    k.chay()
    assert bool(not mo.exists() and not kiem(k)["cho_mo_coi"]) != sai


def test_mo_coi_thu_hoi_truoc_khi_do_cho(k, monkeypatch, sai):
    """[Neon NHẸ 2] Bản mồ côi là tiền tố của bản chờ đã ghi nhận: thu hồi trước khi đo chỗ để chụp."""
    du = b"x" * (50 * 1024 - 1) + b"\n"
    dat(k.p, du)
    k.chay()
    dat(k.p, du + b"y\n")
    k.chay()
    ban, = (k.lv / "lam").glob("cho-*")
    mo = k.lv / "lam" / ("cho-" + "5" * 32)
    dat(mo, ban.read_bytes())
    dat(k.p, du + b"y\nz\n")
    u = goi.shutil.disk_usage(k.lv)
    monkeypatch.setattr(goi.shutil, "disk_usage", lambda p: u._replace(free=(60 if mo.exists() else 600) * 1024)
                        if Path(p) == k.lv / "lam" else u)
    q = k.chay(du_trong=0)
    assert bool(not mo.exists() and not any("không đủ chỗ" in x for x in q["loi"])) != sai


def test_thieu_zstd_khong_ghi_nhan_cut(tmp_path, monkeypatch, sai):
    """[Helium NHẸ 4] Python thiếu bộ đọc zstd: không đoán là cụt, không lưu, báo rõ."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    dat(tmp_path / "n" / "r.jsonl.zst", zstd.compress(b'{"a":1}\n'), T0)
    monkeypatch.setattr(goi, "_LOI_NEN", ())
    q = goi.dong_goi(nguon, tmp_path / "drive", tmp_path / "lv")
    assert any("thiếu bộ đọc zstd" in x for x in q["loi"])
    assert bool(q["goi"] is None) != sai


def test_lich_orca_ma_loi_co_canh_bao(tmp_path, monkeypatch, sai):
    """[Helium NHẸ 10] orca trả mã khác 0 kèm JSON: cảnh báo, không im lặng."""
    from types import SimpleNamespace
    m = _dong_bo(tmp_path, monkeypatch)
    monkeypatch.setattr(m.shutil, "which", lambda _: "orca")
    monkeypatch.setattr(m.subprocess, "run", lambda *a, **kw: SimpleNamespace(
        returncode=1, stdout=json.dumps({"error": "not running"})))
    canh = []
    m.lich_orca(sqlite3.connect(":memory:"), canh)
    assert bool(canh) != sai


def test_kiem_tang_them_bao_ten_la(sai):
    """[Helium NHẸ 13] Lượt chạy thật để lại tệp mới không phải gói hay manifest (tệp tạm, tên lạ): phải báo."""
    spec = importlib.util.spec_from_file_location("ktt", Path(__file__).parent / "cong-cu/kiem_tang_them.py")
    ktt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ktt)
    g = "20261220-000000-" + "a" * 12
    moi = {Path("goi") / (g + goi.DUOI_GOI), Path("goi") / (g + ".manifest.json"),
           Path("goi") / (g + " (1)" + goi.DUOI_GOI), Path("goi") / ".bo-nho-tam-x.tam"}
    assert (len(ktt.ten_la(moi)) == 2) != sai


def test_zst_cut_da_ghi_nhan_nguon_doi_van_dua_len(tmp_path, sai):
    """[VỪA 1] Bản cụt đã ghi nhận, sau đó nguồn còn nhưng đã đổi (đang ghi tiếp): bản đã ghi nhận vẫn lên Drive."""
    nguon = [("codex", tmp_path / "n", (".jsonl", ".jsonl.zst"))]
    p, drive = tmp_path / "n" / "r.jsonl.zst", tmp_path / "g" / "bo-nho"
    _zst_cut(p)
    assert goi.dong_goi(nguon, drive, tmp_path / "lv").get("drive_vang")
    with p.open("ab") as f:
        f.write(b"\x00" * 4)  # vẫn cụt, vừa đổi: lượt này không chụp được bản mới
    (tmp_path / "g").mkdir()
    assert bool(goi.dong_goi(nguon, drive, tmp_path / "lv")["goi"]) != sai
