"""Một lượt --chep kẹp giữa hai lần băm đủ cây Drive. Chỉ chạy thật khi truyền --chay."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
from an_toan import TEN_TAM, TEN_NHAT_KY, bam_on_dinh
from chung import CauHinh, duong_dai
from goi import MAU_GOI, MAU_MANIFEST, THU_MUC_GOI


def loi(exc):
    raise exc


def anh(goc):
    goc = Path(duong_dai(goc))
    return {p.relative_to(goc): bam_on_dinh(duong_dai(p))[:2]
            for root, _, files in os.walk(goc, onerror=loi) for p in (Path(root) / f for f in files)}


def ten_la(moi):
    """Tệp mới trên Drive mà không phải gói hay manifest trong goi/ (tệp tạm sót, tên lạ): phải báo."""
    return sorted(p for p in moi if not (len(p.parts) == 2 and p.parts[0] == THU_MUC_GOI and
                                         (MAU_GOI.fullmatch(p.name) or MAU_MANIFEST.fullmatch(p.name))))


def _bo_tien_to(s):
    for dau, thay in (("\\\\?\\UNC\\", "\\\\"), ("//?/UNC/", "\\\\"), ("\\\\?\\", ""), ("//?/", "")):
        if s.startswith(dau):
            return thay + s[len(dau):]
    return s


def _chuan_duong(p):
    return os.path.normcase(_bo_tien_to(str(Path(duong_dai(_bo_tien_to(str(p)))).resolve())))


def tam_duoc_don(ch, truoc):
    """Chỉ trừ tên tạm chưa xong, có chứng từ đúng nội dung trước lượt."""
    p = ch.lam_viec / TEN_NHAT_KY
    if not p.exists():
        return set()
    muc, xong = {}, set()
    for dong in p.read_bytes().splitlines():
        try:
            o = json.loads(dong)
        except ValueError:
            continue
        if isinstance(o, dict):
            if isinstance(o.get("xong"), str):
                xong.add(_chuan_duong(o["xong"]))
            elif isinstance(o.get("tam"), str):
                muc[_chuan_duong(o["tam"])] = (o.get("bam"), o.get("n"))
    hop_le = {t: muc[t] for t in muc.keys() - xong}
    return {p for p, dau in truoc.items() if TEN_TAM.fullmatch(p.name)
            and hop_le.get(_chuan_duong(ch.drive / p)) == dau}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--chay", action="store_true", required=True)
    ap.parse_args()
    ch = CauHinh()
    if not ch.drive.is_dir() or not ch.lam_viec.is_dir():
        raise SystemExit("Không thấy kho hoặc thư mục làm việc")
    truoc = anh(ch.drive)
    tam = tam_duoc_don(ch, truoc)
    print("Trước", len(truoc), sum(n for _, n in truoc.values()), flush=True)
    r = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", GOC / "dong-bo.py", "--chep"],
                       stdout=subprocess.PIPE, encoding="utf-8")
    sau = anh(ch.drive)
    mat = len(truoc.keys() - sau.keys() - tam)
    doi = sum(truoc[p] != sau[p] for p in truoc.keys() & sau.keys())
    la = ten_la(sau.keys() - truoc.keys())
    print("Sau", len(sau), "thêm", len(sau.keys() - truoc.keys()), "đổi", doi, "mất", mat, "lạ", len(la),
          "mã chép", r.returncode)
    for p in la[:10]:
        print("  tệp mới lạ:", p)
    for line in r.stdout.splitlines()[-6:]:
        if line[9:].startswith('{"'):
            q = json.loads(line[9:])
            print({k: q.get(k) for k in ("goi", "tep_vao_goi", "goi_byte", "byte_cho", "day_du", "trang_thai", "codex_vang", "cho_luot_sau", "giay")})
        elif r.returncode:
            print(line[:150])
    return 1 if mat or doi or la else r.returncode


if __name__ == "__main__":
    sys.exit(main())
