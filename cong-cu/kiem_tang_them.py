"""Một lượt --chep kẹp giữa hai lần băm đủ cây Drive. Chỉ chạy thật khi truyền --chay."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
from an_toan import bam_on_dinh
from chung import CauHinh, duong_dai


def loi(exc):
    raise exc


def anh(goc):
    goc = Path(duong_dai(goc))
    return {p.relative_to(goc): bam_on_dinh(duong_dai(p))[:2]
            for root, _, files in os.walk(goc, onerror=loi) for p in (Path(root) / f for f in files)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chay", action="store_true", required=True)
    ap.parse_args()
    ch = CauHinh()
    if not ch.drive.is_dir() or not ch.lam_viec.is_dir():
        raise SystemExit("Không thấy kho hoặc thư mục làm việc")
    truoc = anh(ch.drive)
    print("Trước", len(truoc), sum(n for _, n in truoc.values()), flush=True)
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", GOC / "dong-bo.py", "--chep"],
                       stdout=subprocess.PIPE, encoding="utf-8")
    sau = anh(ch.drive)
    mat = len(truoc.keys() - sau.keys())
    doi = sum(truoc[p] != sau[p] for p in truoc.keys() & sau.keys())
    print("Sau", len(sau), "thêm", len(sau.keys() - truoc.keys()), "đổi", doi, "mất", mat, "mã chép", r.returncode)
    for line in r.stdout.splitlines()[-6:]:
        if line[9:].startswith('{"'):
            q = json.loads(line[9:])
            print({k: q.get(k) for k in ("goi", "tep_vao_goi", "goi_byte", "byte_cho", "day_du", "giay")})
        elif r.returncode:
            print(line[:150])
    return 1 if mat or doi else r.returncode


if __name__ == "__main__":
    sys.exit(main())
