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


def do(tong, goc):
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
            with tep.open("ab") as f:
                f.write(b'{"x":"' + base64.b64encode(rng.randbytes(n // 6)).ljust(n - 9, b"x") + b'"}\n')
            kq = goi.dong_goi(nguon, drive, lv)
            assert not kq["loi"], kq["loi"]
            cho_max = max(cho_max, kq["byte_cho"])
        truoc = sum(p.stat().st_size for p in (drive / "goi").iterdir())
        os.utime(tep, (time.time() - 700,) * 2)
        assert not goi.dong_goi(nguon, drive, lv)["loi"]
        assert goi.kiem(nguon, drive, lv)["day_du"]
        ds = list((drive / "goi").glob("*.tar.*"))
        print("nguon", tep.stat().st_size, "cho_max", cho_max, "sau_100", truoc, "sau_yen",
              len(ds), "goi", sum(p.stat().st_size for p in ds), "kem_manifest",
              sum(p.stat().st_size for p in (drive / "goi").iterdir()), flush=True)


if __name__ == "__main__":
    for size in (100 * 65536, 30 << 20):
        do(size, sys.argv[1])
