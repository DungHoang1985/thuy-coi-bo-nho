"""13 phát hiện tại 42f7b23. Đảo từng kết luận, chỉ AssertionError mới tính là trượt đúng."""
import json
import sqlite3
import time
from pathlib import Path

import pytest

from test_kho_drive import (_dong_bo, _hai_ban, _lich_biet_muon, _theo_thu_tu, _tin, cac_goi, dat, goi,
                            k, kiem, sai_co_y, T0)


@pytest.fixture(params=[False, pytest.param(True, marks=sai_co_y, id="sai-co-y")])
def sai(request):
    return request.param


@pytest.mark.parametrize("dich", ["nguon", "goi"])
@pytest.mark.parametrize("loi", ["vang", "cat", "doi"])
def test_bien_dong(tmp_path, monkeypatch, dich, loi, sai):
    """7, 8. Giữ nguyên mtime và (khi đổi) cỡ để bắt đường tắt theo stat."""
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    dat(p, _tin() + _tin("hai"), T0)
    assert m.main(["--chep"]) == 0
    if dich == "goi":
        p, = (tmp_path / "drive/bo-nho/goi").glob("*.tar.*")
    du = p.read_bytes()
    if loi == "vang":
        p.unlink()
    else:
        dat(p, du[:len(du) // 2] if loi == "cat" else bytes([du[0] ^ 1]) + du[1:], p.stat().st_mtime_ns)
    ma = [m.main([lenh]) for lenh in ("--kiem", "--chep", "--kiem")]
    assert ma == ([0, 0, 0] if sai else [1, 1, 1])


def test_hoan_roi_cat_ve_ban_cu(tmp_path, monkeypatch, sai):
    """1, 11. Bản chờ giữ được cả khi không còn dòng thứ hai trên máy."""
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    mot, hai = _tin(), _tin("hai")
    dat(p, mot)
    assert m.main(["--chep"]) == 0
    dat(p, mot + hai)
    assert m.main(["--chep"]) == 0
    lv = tmp_path / "lv"
    trang = json.loads((lv / "trang-thai.json").read_bytes())
    assert not trang["day_du"] and trang["byte_cho"] == len(hai)
    assert m.main(["--kiem"]) == 1
    assert m.main(["--dung-lai-chi-muc", "--ra", str(lv / "moi.db")]) == 1
    assert m.main(["--khoi-phuc", "x.jsonl", "--ra", str(tmp_path / "cu")]) == 4
    dat(p, mot)
    assert m.main(["--chep"]) == 1
    p.unlink()
    assert m.main(["--chep"]) == 1
    ra = tmp_path / "cuu"
    assert m.main(["--khoi-phuc", "x.jsonl", "--ra", str(ra)]) == 4
    assert ra.read_bytes() == (mot if sai else mot + hai)


def test_dong_dau_tien(k, sai):
    """2. Dòng đầu sau bản rỗng không được hoãn."""
    dat(k.p, b"", T0)
    k.chay()
    dat(k.p, b"1\n")
    assert not kiem(k)["day_du"]
    assert k.chay()["tep_vao_goi"] == (0 if sai else 1)


@pytest.mark.parametrize("tang,tuoi,luu", [(2**20 - 1, 0, 0), (2**20, 0, 1), (1, 7201, 1)])
def test_nguong_co_dinh(k, tang, tuoi, luu, sai):
    """3, 4. Thử cả biên byte và tuổi trên bản đủ lớn để bắt luật 50% cũ."""
    dau = b"x" * (3 << 20) + b"\n"
    dat(k.p, dau)
    k.chay()
    luc = time.time() + tuoi
    dat(k.p, dau + b"y" * (tang - 1) + b"\n", int(luc * 10**9))
    q = k.chay(bay_gio=luc)
    if luu:
        assert "goi_truoc" not in goi.manifest_trong(k.thu_muc_goi / q["goi"])
    assert q["tep_vao_goi"] == (1 - luu if sai else luu)


def test_drive_mat_truoc_luot(tmp_path, monkeypatch, sai):
    """5. Mất Drive trước lúc mở lệnh, mất nguồn trước khi Drive về."""
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    dat(p, _tin())
    drive = tmp_path / "drive"
    drive.rename(tmp_path / "vang")
    assert m.main(["--chep"]) == 2
    p.unlink()
    (tmp_path / "vang").rename(drive)
    assert m.main(["--kiem"]) == 1
    assert m.main(["--chep"]) == 1
    ra = tmp_path / "ra"
    assert m.main(["--khoi-phuc", "x.jsonl", "--ra", str(ra)]) == 4
    assert (ra.read_bytes() == _tin()) != sai


def test_nhap_danh_muc_cu(k, sai):
    """6. Giữ cả gói vắng lẫn nguồn chưa công bố của đời 1."""
    k.lv.mkdir()
    goc = goi._thuc(k.drive)
    with sqlite3.connect(k.lv / "danh-muc.db") as db:
        db.executescript("""CREATE TABLE goi(goc,ten,sha256,size,mtime_ns,so_tep);
            CREATE TABLE thay(goc,khoa,size,mtime_ns);
            CREATE TABLE muc(goc,khoa,size,mtime_ns);""")
        db.execute("INSERT INTO goi VALUES(?, 'cu', 'h', 1, 2, 1)", (goc,))
        db.execute("INSERT INTO thay VALUES(?, 't', 1, 2)", (goc,))
    k.chay()
    dc = kiem(k)
    assert (dc["goi_thieu"], dc["ton_cu"]) == (([], []) if sai else (["cu"], ["t"]))


def test_khong_co_danh_muc(k, sai):
    """9, 10. Gói vắng cả cặp, hay chỉ hiện manifest, đều không được kết luận đủ."""
    _hai_ban(k)
    cu, moi = map(Path, _theo_thu_tu(k))
    moi.rename(k.tmp / "vang")
    (k.lv / goi.TEN_DANH_MUC).unlink()
    assert goi.khoi_phuc(k.drive, "s.jsonl", k.tmp / "ra", lam_viec=k.lv)[0] == 4
    (k.thu_muc_goi / goi.ten_manifest(moi.name)).unlink()
    dat(k.p, b"A1\n", T0)
    k.chay()
    assert kiem(k)["danh_muc_trong"]
    assert goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", k.nguon)["day_du"] == sai


def test_bu_lich(k, sai):
    """12. Gói duy nhất mang lịch bị mất."""
    g = _lich_biet_muon(k)["goi"]
    (k.thu_muc_goi / g).unlink()
    (k.thu_muc_goi / goi.ten_manifest(g)).unlink()
    assert kiem(k)["lich_thieu"]
    assert k.chay()["goi"]
    dc = kiem(k)
    assert not dc["lich_thieu"] and dc["goi_thieu"] == [g]
    q = goi.dung_lai_chi_muc(k.drive, k.lv, k.lv / "moi.db", k.nguon)
    assert not q["day_du"]
    assert q["so_tin_anh"] == (2 if sai else 1)


@pytest.mark.parametrize("truong", ["goi", "size"])
def test_ngoai_sai_ten_co(k, truong, sai):
    """13. Bản phụ sai vẫn lấy được nội dung, phải có cảnh báo."""
    dat(k.p, b"1\n", T0)
    k.chay()
    pm = k.thu_muc_goi / goi.ten_manifest(cac_goi(k)[0])
    m = json.loads(pm.read_bytes())
    m[truong] = "khac" if truong == "goi" else m["size"] + 1
    pm.write_text(json.dumps(m), "utf-8")
    assert kiem(k)["manifest_loi"]
    assert goi.khoi_phuc(k.drive, "s.jsonl", k.tmp / "ra", lam_viec=k.lv)[0] == (0 if sai else 4)


def test_noi_tiep_sau_khi_hoan(tmp_path, monkeypatch, sai):
    """Nguồn lớn thêm sau khi chụp trong chính lượt chép, bản đã chụp hoãn hợp lệ: phiên đang ghi, không phải báo động."""
    m = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude/projects/p/x.jsonl"
    dat(p, _tin())
    assert m.main(["--chep"]) == 0
    dat(p, _tin() + _tin("hai"))
    goc = goi.dong_goi

    def chen(*a, **kw):
        q = goc(*a, **kw)
        assert q["hoan_nguong"] == 1
        with p.open("ab") as f:
            f.write(_tin("ba"))
        return q

    monkeypatch.setattr(goi, "dong_goi", chen)
    assert m.main(["--chep"]) == (1 if sai else 0)
