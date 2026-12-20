"""Sao lưu thư mục nhớ của bot lên Drive (làm cùng việc 2, `docs/THIET-KE-CHUNG-2-5.md` mục «Sao lưu»).

Tệp nhớ bị sửa tại chỗ nên KHÔNG đi vào gói hội thoại của việc 1. Công cụ này đóng bản chụp
`<drive>/nho/<bot>/nho-<YYYYMMDD-HHMMSS>-<sha12>.tar.zst` gồm `MEMORY.md`, `memory/` (cả `ho-so/`, `bai-hoc/`) và từ
thư mục làm việc: `so-dong/`, `phan-xa.json`, `nguon-da-xac-minh.json`. Chỉ TẠO tệp mới trên Drive
(`an_toan.tao_moi`, nhật ký tệp tạm riêng), không đè, không xóa, không đi theo liên kết hay điểm nối.

Băm nội dung tất định: SHA-256 của danh sách `(đường trong gói, sha256 tệp)` đã sắp xếp (không phụ thuộc mtime hay
đầu tar). Băm gần nhất ở `<lam_viec>/chep-nho.json`; chỉ tạo gói khi băm khác hoặc gói lần trước không còn trên Drive.

    python -I -X utf8 cong-cu/chep_nho.py --bot <thư mục bot> [--drive …] [--lam-viec …]

Mã thoát: 0 đạt (đã chép hoặc không đổi), 1 lỗi, 2 sai đối số.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import stat
import sys
import tarfile
from datetime import datetime
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
import an_toan  # noqa: E402
import nho_chung as nc  # noqa: E402
from chung import VN, CauHinh, duong_dai  # noqa: E402

TEP_LAM_VIEC = ("phan-xa.json", nc.TEN_NGUON_XAC_MINH)
THU_MUC_LAM_VIEC = ("so-dong",)
TEN_TRANG_THAI = "chep-nho.json"
DU_TRONG_DRIVE = 10**9


def _la_lien_ket(p):
    st = os.lstat(p)
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0)
                                            & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _gom_cay(goc, tien_to, ra, canh, bo=lambda ten: False):
    """Thêm mọi tệp thường dưới `goc` vào `ra` (đường trong gói -> bytes). Bỏ qua liên kết và điểm nối."""
    if not os.path.isdir(goc) or _la_lien_ket(goc):
        return
    for thu_muc, cac_thu_muc, cac_tep in os.walk(goc):  # followlinks=False
        for t in list(cac_thu_muc):
            if _la_lien_ket(os.path.join(thu_muc, t)):
                cac_thu_muc.remove(t)
                canh.append(f"bỏ qua điểm nối/liên kết: {os.path.join(thu_muc, t)}")
        for t in cac_tep:
            p = os.path.join(thu_muc, t)
            if _la_lien_ket(p):
                canh.append(f"bỏ qua liên kết: {p}")
                continue
            if t.endswith(".ghi-tam") or bo(t):  # tệp tạm sót của nho_chung.ghi_an_toan; tệp của bot khác
                continue
            rel = os.path.relpath(p, goc).replace("\\", "/")
            _gom_tep(p, f"{tien_to}/{rel}", ra)


def _gom_tep(p, ten, ra):
    with open(duong_dai(p), "rb") as f:
        ra[ten] = f.read()


def gom(bot, lam_viec):
    """({đường trong gói: bytes}, [cảnh báo])."""
    ra, canh = {}, []
    bot, lam_viec = Path(bot), Path(lam_viec)
    if (bot / "MEMORY.md").is_file() and not _la_lien_ket(bot / "MEMORY.md"):
        _gom_tep(bot / "MEMORY.md", "MEMORY.md", ra)
    _gom_cay(bot / "memory", "memory", ra, canh)
    rieng = f"ho-so--{bot.name}--"
    for t in THU_MUC_LAM_VIEC:  # bản kê hồ sơ của bot khác không vào gói của bot này
        _gom_cay(lam_viec / t, f"lam-viec/{t}", ra, canh, lambda ten: ten.startswith("ho-so--")
                 and not ten.startswith(rieng))
    for t in TEP_LAM_VIEC:
        if (lam_viec / t).is_file() and not _la_lien_ket(lam_viec / t):
            _gom_tep(lam_viec / t, f"lam-viec/{t}", ra)
    return ra, canh


def bam_noi_dung(tep):
    """SHA-256 tất định của danh sách (đường, sha256) đã sắp xếp."""
    h = hashlib.sha256()
    for ten in sorted(tep):
        h.update(f"{ten}\t{hashlib.sha256(tep[ten]).hexdigest()}\n".encode("utf-8"))
    return h.hexdigest()


def _dong_goi(tep, duong_tar, bam):
    """Ghi tar.zst mới (mở độc quyền) có MANIFEST.json đầu gói, rồi đọc lại kiểm từng mục."""
    manifest = {"phien_ban": 1, "bam_noi_dung": bam,
                "tep": [{"duong": t, "sha256": hashlib.sha256(tep[t]).hexdigest(), "size": len(tep[t])}
                        for t in sorted(tep)]}
    with open(duong_dai(duong_tar), "xb") as ra:
        with tarfile.open(fileobj=ra, mode="w:zst") as tar:
            for ten, du in [("MANIFEST.json", json.dumps(manifest, ensure_ascii=False, indent=1).encode())] + \
                           [(t, tep[t]) for t in sorted(tep)]:
                ti = tarfile.TarInfo(ten)
                ti.size, ti.mode = len(du), 0o644
                tar.addfile(ti, io.BytesIO(du))
        ra.flush()
        os.fsync(ra.fileno())
    with tarfile.open(duong_dai(duong_tar), "r:zst") as tar:
        doc = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
    if json.loads(doc.pop("MANIFEST.json")) != manifest or doc != tep:
        raise nc.LoiNho("gói cục bộ đọc lại không khớp")


def chep(bot, drive, lam_viec, du_trong_drive=DU_TRONG_DRIVE, bay_gio=None):
    """Một lượt. Trả dict: {"ma", "goi" (tên hay None), "bam", "canh_bao"}."""
    bot, drive, lam_viec = Path(bot), Path(drive), Path(lam_viec)
    ten_bot = nc.kiem_ten(bot.name)
    loi = an_toan.kiem_tach_roi(drive, lam_viec)
    if loi:
        raise nc.LoiNho(loi)
    if not (bot / "memory").is_dir() and not (bot / "MEMORY.md").is_file():
        raise nc.LoiNho(f"không thấy MEMORY.md hay memory/ trong {bot}")
    with nc.giu_khoa(lam_viec, "chep-nho"):
        tep, canh = gom(bot, lam_viec)
        bam = bam_noi_dung(tep)
        thu_muc = drive / "nho" / ten_bot
        tt_p = lam_viec / TEN_TRANG_THAI
        tt_du, tt_bam = nc.doc_tep(tt_p)
        try:
            tt = json.loads(tt_du.decode("utf-8")) if tt_du else {}
            if not isinstance(tt, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            canh.append(f"{TEN_TRANG_THAI} hỏng: coi như chưa chép lần nào (tạo gói mới, không mất gì)")
            tt = {}
        cu = tt.get(ten_bot) if isinstance(tt.get(ten_bot), dict) else {}
        if cu.get("bam") == bam and cu.get("goi") and (thu_muc / cu["goi"]).is_file():
            return {"ma": 0, "goi": None, "bam": bam, "canh_bao": canh}
        lam = lam_viec / "lam-nho"
        lam.mkdir(parents=True, exist_ok=True)
        tar_tam = lam / f"nho-{os.getpid()}-{bam[:12]}.tar.zst"
        try:
            _dong_goi(tep, tar_tam, bam)
            bam_tar, n = an_toan._bam_tep(tar_tam)
            thu_muc.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(thu_muc).free < n + du_trong_drive:
                raise nc.LoiNho(f"Drive còn dưới {(n + du_trong_drive) / 1e9:.1f} GB: chưa đưa gói lên")
            luc = bay_gio or datetime.now(VN)
            ten = f"nho-{luc:%Y%m%d-%H%M%S}-{bam[:12]}.tar.zst"
            nhat_ky = an_toan.NhatKyTam(lam)  # nhật ký riêng, không chung với lượt chép hội thoại
            nhat_ky.don()
            an_toan.tao_moi(tar_tam, bam_tar, n, thu_muc / ten, nhat_ky)
        finally:
            if os.path.exists(duong_dai(tar_tam)):
                an_toan.trong_lam_viec(tar_tam, lam_viec, drive)
                os.remove(duong_dai(tar_tam))  # bản cục bộ ở ổ làm việc
        tt[ten_bot] = {"bam": bam, "goi": ten, "luc": luc.isoformat(timespec="seconds"), "so_tep": len(tep)}
        nc.ghi_an_toan(tt_p, (json.dumps(tt, ensure_ascii=False, indent=1) + "\n").encode("utf-8"), tt_bam)
        return {"ma": 0, "goi": ten, "bam": bam, "canh_bao": canh}


def main(argv=None):
    p = argparse.ArgumentParser(description="Sao lưu thư mục nhớ của bot lên Drive")
    p.add_argument("--bot", required=True)
    p.add_argument("--drive")
    p.add_argument("--lam-viec")
    a = p.parse_args(argv)
    ch = CauHinh()
    try:
        kq = chep(a.bot, a.drive or ch.drive, a.lam_viec or ch.lam_viec)
    except (nc.LoiNho, OSError) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return getattr(e, "ma", 1)
    for c in kq["canh_bao"]:
        print(f"cảnh báo: {c}")
    print(f"đã chép {kq['goi']}" if kq["goi"] else "không đổi, không tạo gói mới")
    return kq["ma"]


if __name__ == "__main__":
    sys.exit(main())
