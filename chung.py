"""Đường dẫn, chuẩn hóa chữ và giờ Việt Nam dùng chung cho công cụ bộ nhớ."""
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

VN = timezone(timedelta(hours=7))
# bản lưu thêm trên Drive: «<tên>.v-<băm>» (bản ĐẦY ĐỦ, tự đứng được); «<tên>.cu-<băm|giây>» của thiết kế
# trước cũng là bản đầy đủ. «.cu-dang-chep» là tệp tạm cũ.
BAN_LUU = re.compile(r"\.(?:v|cu)-(?!dang-chep$)[\w-]+$")
# «<tên>.n-<vị trí>-<băm>»: ĐOẠN NỐI của thiết kế lần 3 (đã bỏ). Không phải bản đầy đủ: công cụ chỉ nhận ra để
# bỏ qua (không chép dựa vào, không đọc vào chỉ mục) và liệt kê; KHÔNG xóa (chưa được duyệt xóa trên Drive).
DOAN_NOI_CU = re.compile(r"\.n-\d+-[0-9a-f]+$")
_TU = re.compile(r"[^\W_]+")


class CauHinh:
    """Mọi đường dẫn nằm ở một chỗ; phép thử thay bằng thư mục tạm."""

    def __init__(self, nha=None, drive=None, lam_viec=None):
        nha = Path(nha or os.path.expanduser("~"))
        self.settings_claude = nha / ".claude" / "settings.json"
        drive_env = os.environ.get("BO_NHO_DRIVE")
        self.drive = Path(drive or drive_env or "G:/My Drive/THUY-COI-BO-NHO")
        self.lam_viec = Path(lam_viec or os.environ.get("BO_NHO_LAM_VIEC") or "D:/bo-nho-chi-muc")
        # nhãn trên Drive -> các thư mục nguồn trên máy
        self.nguon = [
            ("claude", nha / ".claude" / "projects", (".jsonl",)),
            ("codex", nha / ".codex" / "sessions", (".jsonl", ".jsonl.zst")),
            ("codex-luu-tru", nha / ".codex" / "archived_sessions", (".jsonl", ".jsonl.zst")),
        ]

    @property
    def hoi_thoai(self):
        return self.drive / "hoi-thoai"

    @property
    def db(self):
        return self.lam_viec / "chi-muc.db"

    @property
    def chi_muc_drive(self):
        """Thư mục bản chụp chỉ mục trên Drive: mỗi ngày một tệp `chi-muc-<YYYYMMDD>.db`, chỉ thêm."""
        return self.drive / "chi-muc"

    def db_drive(self):
        """Bản chụp chỉ mục mới nhất trên Drive (None nếu chưa có)."""
        ds = sorted(self.chi_muc_drive.glob("chi-muc-*.db")) or sorted(self.chi_muc_drive.glob("chi-muc.db"))
        return ds[-1] if ds else None


def duong_dai(p):
    """Windows giới hạn 260 ký tự: thêm tiền tố \\\\?\\ cho đường dẫn dài."""
    s = str(p)
    if os.name == "nt" and len(s) > 240 and not s.startswith("\\\\?\\"):
        s = "\\\\?\\" + os.path.abspath(s)
    return s


def bo_dau(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D").casefold()


def tach_tu(s):
    """Chuỗi đã bỏ dấu, mỗi từ cách nhau một dấu cách."""
    return " ".join(_TU.findall(bo_dau(s)))


def vi_tri_tu(goc):
    """[(từ đã bỏ dấu, đầu, cuối)] theo vị trí trong chuỗi gốc đã NFC."""
    return [(bo_dau(m.group()), m.start(), m.end()) for m in _TU.finditer(goc)]


def doc_gio(iso):
    """Chuỗi giờ UTC trong jsonl -> datetime giờ Việt Nam; sai định dạng -> None."""
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(VN)


def chuan_utc(iso):
    d = doc_gio(iso)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ") if d else ""
