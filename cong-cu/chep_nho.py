"""Sao lưu thư mục nhớ của bot lên Drive (làm cùng việc 2, `docs/THIET-KE-CHUNG-2-5.md` mục «Sao lưu»).

Tệp nhớ bị sửa tại chỗ nên KHÔNG đi vào gói hội thoại của việc 1. Công cụ này đóng bản chụp
`<drive>/nho/<bot>/nho-<YYYYMMDD-HHMMSS>-<sha12>.tar.zst` gồm `MEMORY.md`, `memory/` (cả `ho-so/`, `bai-hoc/`) và từ
thư mục làm việc: `so-dong/`, `phan-xa.json`, `nguon-da-xac-minh.json`. Chỉ TẠO tệp mới trên Drive
(`an_toan.tao_moi`, nhật ký tệp tạm riêng), không đè, không xóa, không đi theo liên kết hay điểm nối.

Băm nội dung tất định: SHA-256 của danh sách `(đường trong gói, sha256 tệp)` đã sắp xếp (không phụ thuộc mtime hay
đầu tar). Băm gần nhất ở `<lam_viec>/chep-nho.json`; chỉ tạo gói khi nội dung khác, hoặc gói lần trước trên
Drive mất hay lệch băm (khi đó mã 1 để có người xem).

    python -I -X utf8 cong-cu/chep_nho.py --bot <thư mục bot> [--drive …] [--lam-viec …]

Mã thoát: 0 đạt (đã chép hoặc không đổi), 1 lỗi, 2 sai đối số.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import shutil
import stat
import sys
import tarfile
import uuid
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
KHOI = 1 << 20


def _la_lien_ket(p):
    st = os.lstat(p)
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0)
                                            & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _bam_tep(p):
    """(sha256, cỡ) đọc theo khối, không nạp cả tệp vào RAM."""
    h, n = hashlib.sha256(), 0
    with open(duong_dai(p), "rb") as f:
        while k := f.read(KHOI):
            h.update(k)
            n += len(k)
    return h.hexdigest(), n


def _gom_tep(p, ten, ra, canh):
    try:
        if _la_lien_ket(p):
            canh.append(f"bỏ qua liên kết: {p}")
            return
        ra[ten] = (str(p), *_bam_tep(p))
    except FileNotFoundError:  # vừa bị xóa (tệp tạm của lượt ghi khác): không có gì để chép
        pass


def _gom_cay(goc, tien_to, ra, canh, bo=lambda ten: False):
    """Thêm mọi tệp thường dưới `goc` vào `ra` (đường trong gói -> (đường đĩa, sha256, cỡ)). Bỏ qua liên kết, điểm
    nối, tệp tạm `.ghi-tam`; lọc tên TRƯỚC khi lstat (tệp tạm có thể biến mất giữa lúc liệt kê và lúc xem)."""
    if not os.path.isdir(goc) or _la_lien_ket(goc):
        return
    def nem(e):  # thư mục con không đọc được: dừng, không tạo gói thiếu tệp
        raise e

    for thu_muc, cac_thu_muc, cac_tep in os.walk(goc, onerror=nem):  # followlinks=False
        for t in list(cac_thu_muc):
            try:
                lk = _la_lien_ket(os.path.join(thu_muc, t))
            except FileNotFoundError:
                lk = True
            if lk:
                cac_thu_muc.remove(t)
                canh.append(f"bỏ qua điểm nối/liên kết: {os.path.join(thu_muc, t)}")
        for t in cac_tep:
            if t.endswith(".ghi-tam") or bo(t):  # tệp tạm của nho_chung.ghi_an_toan; tệp của bot khác
                continue
            rel = os.path.relpath(os.path.join(thu_muc, t), goc).replace("\\", "/")
            _gom_tep(os.path.join(thu_muc, t), f"{tien_to}/{rel}", ra, canh)


def gom(bot, lam_viec):
    """({đường trong gói: (đường đĩa, sha256, cỡ)}, [cảnh báo]). Chỉ băm theo khối, không giữ nội dung."""
    ra, canh = {}, []
    bot, lam_viec = Path(bot), Path(lam_viec)
    if (bot / "MEMORY.md").is_file():
        _gom_tep(bot / "MEMORY.md", "MEMORY.md", ra, canh)
    _gom_cay(bot / "memory", "memory", ra, canh)
    rieng = f"ho-so--{bot.name}--"
    for t in THU_MUC_LAM_VIEC:  # bản kê hồ sơ của bot khác không vào gói của bot này
        _gom_cay(lam_viec / t, f"lam-viec/{t}", ra, canh, lambda ten: (ten.startswith("ho-so--")
                 and not ten.startswith(rieng)) or (ten.startswith("bai-hoc--") and ten != f"bai-hoc--{bot.name}.json"))
    for t in TEP_LAM_VIEC:
        if (lam_viec / t).is_file():
            _gom_tep(lam_viec / t, f"lam-viec/{t}", ra, canh)
    return ra, canh


def bam_noi_dung(tep):
    """SHA-256 tất định của danh sách (đường trong gói, sha256) đã sắp xếp."""
    h = hashlib.sha256()
    for ten in sorted(tep):
        h.update(f"{ten}\t{tep[ten][1]}\n".encode("utf-8"))
    return h.hexdigest()


class _DocBam(io.RawIOBase):
    """Đọc đúng `n` byte từ tệp và băm trên đường đi (tệp đổi trong lúc đóng gói thì băm lệch, bị bắt)."""

    def __init__(self, f, n):
        self.f, self.con, self.h = f, n, hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, b):
        k = self.f.read(min(len(b), self.con))
        b[:len(k)] = k
        self.con -= len(k)
        self.h.update(k)
        return len(k)


def _dong_goi(tep, duong_tar, bam):
    """Ghi tar.zst mới (mở độc quyền) có MANIFEST.json đầu gói, thêm từng tệp theo luồng từ đĩa, rồi đọc lại theo
    luồng so sha256 từng mục với manifest. Tệp đổi trong lúc đóng gói: LoiNho (lượt sau chép lại)."""
    manifest = {"phien_ban": 1, "bam_noi_dung": bam,
                "tep": [{"duong": t, "sha256": tep[t][1], "size": tep[t][2]} for t in sorted(tep)]}
    with open(duong_dai(duong_tar), "xb") as ra:
        with tarfile.open(fileobj=ra, mode="w:zst") as tar:
            du = json.dumps(manifest, ensure_ascii=False, indent=1).encode()
            ti = tarfile.TarInfo("MANIFEST.json")
            ti.size, ti.mode = len(du), 0o644
            tar.addfile(ti, io.BytesIO(du))
            for m in manifest["tep"]:
                ti = tarfile.TarInfo(m["duong"])
                ti.size, ti.mode = m["size"], 0o644
                try:
                    with open(duong_dai(tep[m["duong"]][0]), "rb") as f:
                        doc = _DocBam(f, m["size"])
                        tar.addfile(ti, io.BufferedReader(doc))
                except OSError as e:  # tệp ngắn đi hay biến mất sau khi băm
                    raise nc.LoiNho(f"{m['duong']} đổi trong lúc đóng gói ({e}): lượt sau chép lại") from e
                if doc.con or doc.h.hexdigest() != m["sha256"]:
                    raise nc.LoiNho(f"{m['duong']} đổi trong lúc đóng gói: bỏ gói này, lượt sau chép lại")
        ra.flush()
        os.fsync(ra.fileno())
    _kiem_goi(duong_tar, manifest, du)


def _kiem_goi(duong_tar, manifest, du_manifest):
    """Đọc lại gói theo luồng: mỗi mục là tệp, không trùng tên, MANIFEST.json đúng byte vừa ghi và phân tích ra
    đúng manifest, mọi tệp dữ liệu khớp sha256 và cỡ. Sai thì LoiNho."""
    can = {m["duong"]: (m["sha256"], m["size"]) for m in manifest["tep"]}
    can["MANIFEST.json"] = (hashlib.sha256(du_manifest).hexdigest(), len(du_manifest))
    thay, doc_manifest = {}, None
    with tarfile.open(duong_dai(duong_tar), "r:zst") as tar:
        for m in tar:
            if not m.isfile():
                raise nc.LoiNho(f"gói cục bộ có mục không phải tệp: {m.name}")
            if m.name in thay:
                raise nc.LoiNho(f"gói cục bộ có hai mục cùng tên: {m.name}")
            h, n, giu = hashlib.sha256(), 0, []
            with tar.extractfile(m) as f:
                while k := f.read(KHOI):
                    h.update(k)
                    n += len(k)
                    if m.name == "MANIFEST.json":
                        giu.append(k)
            if m.name == "MANIFEST.json":
                doc_manifest = b"".join(giu)
            thay[m.name] = (h.hexdigest(), n)
    if thay != can:
        raise nc.LoiNho("gói cục bộ đọc lại không khớp manifest")
    try:
        if json.loads(doc_manifest.decode("utf-8")) != manifest:
            raise ValueError("khác")
    except (ValueError, UnicodeDecodeError, AttributeError) as e:
        raise nc.LoiNho(f"MANIFEST.json trong gói cục bộ không khớp ({e})") from e


def _ten_hop_le(ten):
    try:
        nc.kiem_ten(ten)
    except nc.LoiDoiSo:
        return False
    return ten.count("--") == 1


def _ten_ho_so(bot, lam_viec, canh):
    """Khóa của các hồ sơ của bot (tệp chính, lưu trữ, bản kê) để chụp nhất quán. Tệp `.md` không đúng dạng tên hồ
    sơ `<du-an>--<viec>` (vd README.md) không phải hồ sơ: không khóa, chỉ cảnh báo, nội dung vẫn được chép."""
    goc = Path(bot) / "memory" / "ho-so"
    ten = {p.stem for p in goc.glob("*.md")} | {p.stem for p in (goc / "luu-tru").glob("*.md")}
    tien_to = f"ho-so--{Path(bot).name}--"
    ten |= {p.stem[len(tien_to):] for p in (Path(lam_viec) / "so-dong").glob(f"{tien_to}*.json")}
    for t in sorted(x for x in ten if not _ten_hop_le(x)):
        canh.append(f"tệp lạ trong ho-so/ (không phải tên hồ sơ, không khóa, vẫn chép): {t}")
    khoa = sorted(f"{tien_to}{t}" for t in ten if _ten_hop_le(t))
    so_bh = Path(lam_viec) / "so-dong" / f"bai-hoc--{Path(bot).name}.json"
    if (Path(bot) / "memory" / "bai-hoc").is_dir() or so_bh.is_file():
        khoa.append(f"bai-hoc--{Path(bot).name}")  # sổ bài học (việc 5): chụp sổ và bản kê nhất quán
    return khoa


def chep(bot, drive, lam_viec, du_trong_drive=DU_TRONG_DRIVE, bay_gio=None):
    """Một lượt. Trả dict: {"ma", "goi" (tên hay None), "bam", "canh_bao"}. Khóa từng hồ sơ chỉ giữ trong lúc chụp
    và đóng gói cục bộ; lúc tải lên Drive chỉ giữ khóa chep-nho (Drive chậm không chặn lệnh ghi hồ sơ)."""
    bot, drive, lam_viec = Path(bot), Path(drive), Path(lam_viec)
    ten_bot = nc.kiem_ten(bot.name)
    loi = an_toan.kiem_tach_roi(drive, lam_viec, goc_drive=drive.parent)
    if loi:
        raise nc.LoiNho(loi)
    if not drive.is_dir():  # Drive chưa gắn hay sai đường: không tự tạo gốc giả
        raise nc.LoiNho(f"Drive vắng: {drive}")
    if not (bot / "memory").is_dir() and not (bot / "MEMORY.md").is_file():
        raise nc.LoiNho(f"không thấy MEMORY.md hay memory/ trong {bot}")
    with nc.giu_khoa(lam_viec, "chep-nho"):
        lam = lam_viec / "lam-nho"
        tar_tam = lam / f"nho-{uuid.uuid4().hex}.tar.zst"
        try:
            with contextlib.ExitStack() as khoa:
                canh = []
                ten_khoa = _ten_ho_so(bot, lam_viec, canh)
                for t in ten_khoa:  # chụp cặp hồ sơ + bản kê nhất quán: không chen giữa một lượt ghi
                    khoa.enter_context(nc.giu_khoa(lam_viec, t))
                tep, canh_gom = gom(bot, lam_viec)
                canh += canh_gom
                moi = set(_ten_ho_so(bot, lam_viec, [])) - set(ten_khoa)
                if moi:  # hồ sơ tạo sau lúc lấy khóa: chưa được khóa khi chụp
                    raise nc.LoiNho(f"hồ sơ mới xuất hiện trong lúc chụp ({', '.join(sorted(moi))}): lượt sau chép")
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
                p, ma = thu_muc / str(cu.get("goi")), 0
                if not tep.get("MEMORY.md", (0, 0, 0))[2] or not any(t.startswith("memory/") for t in tep):
                    ma = 1  # vẫn chép phần còn lại; gói cũ trên Drive không bị đụng
                    canh.append("MEMORY.md thiếu hay rỗng, hoặc memory/ không còn tệp nào")
                nguyen = "tep_goi" in cu and p.is_file() and list(_bam_tep(p)) == cu["tep_goi"]
                if "tep_goi" in cu and not nguyen:
                    ma = 1
                    canh.append(f"gói {p.name} trên Drive mất hoặc hỏng: tạo gói mới")
                if nguyen and cu.get("bam") == bam:
                    return {"ma": ma, "goi": None, "bam": bam, "canh_bao": canh}
                lam.mkdir(parents=True, exist_ok=True)
                for t in lam.glob("nho-*.tar.zst"):  # gói cục bộ sót của lượt trước (tắt máy); đang giữ chep-nho
                    an_toan.trong_lam_viec(t, lam_viec, drive)
                    os.remove(duong_dai(t))
                _dong_goi(tep, tar_tam, bam)
            # đã nhả khóa từng hồ sơ: gói cục bộ là bản chụp cố định, tải lên không cần chặn lệnh ghi hồ sơ
            bam_tar, n = _bam_tep(tar_tam)
            thu_muc.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(thu_muc).free < n + du_trong_drive:
                raise nc.LoiNho(f"Drive còn dưới {(n + du_trong_drive) / 1e9:.1f} GB: chưa đưa gói lên")
            luc = bay_gio or datetime.now(VN)
            ten = f"nho-{luc:%Y%m%d-%H%M%S}-{bam[:12]}.tar.zst"
            nhat_ky = an_toan.NhatKyTam(lam)  # nhật ký riêng, không chung với lượt chép hội thoại
            _, loi_don, canh_don = nhat_ky.don()
            canh += [f"dọn tệp tạm Drive: {x}" for x in loi_don + canh_don]
            an_toan.tao_moi(tar_tam, bam_tar, n, thu_muc / ten, nhat_ky)
        finally:
            if os.path.exists(duong_dai(tar_tam)):
                an_toan.trong_lam_viec(tar_tam, lam_viec, drive)
                os.remove(duong_dai(tar_tam))  # bản cục bộ ở ổ làm việc
        tt[ten_bot] = {"bam": bam, "goi": ten, "luc": luc.isoformat(timespec="seconds"), "so_tep": len(tep),
                       "tep_goi": [bam_tar, n]}
        nc.ghi_an_toan(tt_p, (json.dumps(tt, ensure_ascii=False, indent=1) + "\n").encode("utf-8"), tt_bam)
        return {"ma": ma, "goi": ten, "bam": bam, "canh_bao": canh}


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
