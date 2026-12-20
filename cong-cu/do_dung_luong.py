"""Đo lượt chép ở kho giả, không dùng cấu hình Drive. Chạy qua cho_may.py."""
import base64
import os
import random
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import goi


def do(tong, goc, kho_nen=False):
    """kho_nen: mỗi dòng toàn base64 ngẫu nhiên (khó nén). In thêm tổng byte chép vào bản chờ lam/cho-*."""
    that, chep = goi.chup, [0]

    def dem_chup(*a, **kw):
        r = that(*a, **kw)
        chep[0] += r[3].st_size  # cả tệp nguồn được chép sang bản chờ
        return r

    goi.chup = dem_chup
    try:
        _do(tong, goc, kho_nen, chep)
    finally:
        goi.chup = that


def _do(tong, goc, kho_nen, chep):
    with tempfile.TemporaryDirectory(dir=goc) as tmp:
        kho = Path(tmp)
        drive, lv, tep = kho / "drive", kho / "lv", kho / "nguon/phien.jsonl"
        rng = random.Random(42)
        tep.parent.mkdir()
        nguon = [("claude", tep.parent, (".jsonl",))]
        cho_max = 0
        for i in range(1, 101):
            n = tong * i // 100 - tong * (i - 1) // 100
            # Mỗi dòng có phần ngẫu nhiên và phần lặp, khoảng 17% sau nén.
            ngau = base64.b64encode(rng.randbytes((n - 9) * 3 // 4))[:n - 9] if kho_nen else \
                base64.b64encode(rng.randbytes(n // 6))
            with tep.open("ab") as f:
                f.write(b'{"x":"' + ngau.ljust(n - 9, b"x") + b'"}\n')
            kq = goi.dong_goi(nguon, drive, lv)
            assert not kq["loi"], kq["loi"]
            cho_max = max(cho_max, kq["byte_cho"])
        truoc = sum(p.stat().st_size for p in (drive / "goi").iterdir())
        os.utime(tep, (time.time() - 700,) * 2)
        assert not goi.dong_goi(nguon, drive, lv)["loi"]
        assert goi.kiem(nguon, drive, lv)["day_du"]
        ds = list((drive / "goi").glob("*.tar.*"))
        print("kho_nen" if kho_nen else "nen_17%", "nguon", tep.stat().st_size, "chep_vao_cho", chep[0], "cho_max", cho_max, "sau_100", truoc, "sau_yen",
              len(ds), "goi", sum(p.stat().st_size for p in ds), "kem_manifest",
              sum(p.stat().st_size for p in (drive / "goi").iterdir()), flush=True)


def do_nghi(goc):
    with tempfile.TemporaryDirectory(dir=goc) as tmp:
        kho = Path(tmp)
        drive, lv, tep = kho / "drive", kho / "lv", kho / "nguon/phien.jsonl"
        tep.parent.mkdir()
        nguon = [("claude", tep.parent, (".jsonl",))]
        chu = base64.b64encode(random.Random(7).randbytes(512000))
        with tep.open("xb") as f:
            f.write(b'{"x":"' + chu.ljust(985 * 1024 - 9, b"x") + b'"}\n')
        moc = time.time()
        for i in range(11):
            if i:
                with tep.open("ab") as f:
                    f.write(b'{"x":"' + b"a" * 20 + b'"}\n')
            luc = moc + 660 * i
            os.utime(tep, (luc - 660,) * 2)
            kq = goi.dong_goi(nguon, drive, lv, bay_gio=luc)
            assert not kq["loi"], kq["loi"]
        def dem():
            ds = list((drive / "goi").glob("*.tar.*"))
            return len(ds), sum(p.stat().st_size for p in ds), sum(p.stat().st_size for p in (drive / "goi").iterdir())
        print("10 lan noi cach 11 phut", tep.stat().st_size - 985 * 1024, "byte", dem())
        assert not goi.dong_goi(nguon, drive, lv, bay_gio=moc + 7201)["loi"]
        print("sau 2 gio", dem())


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        raise SystemExit("Cách dùng: python -X utf8 cong-cu/do_dung_luong.py <thư mục có sẵn để đặt kho giả>")
    do_nghi(sys.argv[1])
    for size in (100 * 65536, 30 << 20):
        do(size, sys.argv[1])
    do(5 << 20, sys.argv[1], kho_nen=True)
