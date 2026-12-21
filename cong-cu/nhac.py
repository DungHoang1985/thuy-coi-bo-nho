"""Logic hook, dùng lại khi đo ngoại tuyến."""
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path, PureWindowsPath

import loc
import nho_chung as nc
from chung import VN, CauHinh, bo_dau

PHIEN = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", re.I)


def doc_json(raw):
    def duy_nhat(cap):
        d = dict(cap)
        if len(d) != len(cap):
            raise ValueError("Trùng khóa")
        return d

    def hang_la(s):
        raise ValueError(s)

    return json.loads(raw.decode("utf-8"), object_pairs_hook=duy_nhat, parse_constant=hang_la)


def chuan(s):
    return " ".join(unicodedata.normalize("NFC", s).casefold().split())


def nap(p, kiem=False):
    with p.open("rb") as f:
        raw = f.read(262145)
    if len(raw) > 262144:
        raise ValueError("Bảng quá lớn")
    bang = doc_json(raw)["cum"]
    if not bang or len(bang) > 512:
        raise ValueError("Cần 1–512 cụm")
    da_co, ra = set(), []
    for ma, muc in bang.items():
        nc.kiem_ten(ma)
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ma):
            raise ValueError(ma)
        cum = chuan(muc["chu"])
        n = len(cum.split())
        tu = cum if n == 2 else bo_dau(cum)
        if len(cum) < 8 or n < 2 or tu in da_co or not re.fullmatch(r"\w+(?: \w+)+", tu):
            raise ValueError(ma)
        da_co.add(tu)
        tep = muc["tep"]
        win = PureWindowsPath(tep)
        if (win.drive.lower() not in ("c:", "d:") or not win.is_absolute()
                or ".." in win.parts or not tep.isprintable() or ":" in tep[2:]):
            raise ValueError(ma)
        if kiem and not Path(tep).is_file():
            raise ValueError(ma)
        ra.append((ma, tu, n, tep))
    return sorted(ra, key=lambda x: -len(x[1]))


def do(chu, bang):
    raw = chu.encode()
    dau = raw[:8192].decode("utf-8", "ignore")
    # Không coi chỗ cắt giữa từ là ranh giới từ.
    if len(raw) > 8192 and re.match(r"\w", chu[len(dau):]):
        dau = re.sub(r"\w+$", "", dau)
    giu = []
    khoi = None
    for dong in dau.splitlines():
        s = dong.lstrip()
        if khoi:
            if s.startswith(khoi):
                khoi = None
        elif s.startswith(("~~~", chr(96) * 3)):
            khoi = s[:3]
            giu.append("|")
        elif dong.startswith(("    ", "\t")) or len(dong.encode()) > 1024:
            giu.append("|")
        else:
            giu.append(dong)
    co = chuan(" ".join(giu))
    khong = bo_dau(co)
    ma, tep = [], {}
    for k, tu, n, p in bang:
        if re.search(r"\b" + re.escape(tu) + r"\b", co if n == 2 else khong):
            ma.append(k)
            if len(tep) < 3:
                tep.setdefault(PureWindowsPath(p), p)
    return ma, list(tep.values())


def loi_nguoi(prompt):
    if len(prompt.encode()) > 50 * 1024 or loc.la_tin_may(prompt):
        return None
    return loc.go_boc(re.sub(r"<pasted_content\b[^>]*>.*?(?:</pasted_content>|$)", "|", prompt, flags=re.S))


def ghi_ngay(p, ngay):
    cu, h = nc.doc_tep(p)
    if cu != ngay:
        nc.ghi_an_toan(p, ngay, h)
        return True
    return False


def cap_nhat(goc, sid, luc, ma):
    ngay = luc.date().isoformat().encode()
    cach = ""
    with nc.giu_khoa(goc, "hook-nhac"):
        if PHIEN.fullmatch(sid):
            thu = goc / "hook-luot"
            p = thu / (sid.lower() + ".txt")
            cu, h = nc.doc_tep(p)
            if cu:
                try:
                    giay = int((luc - datetime.fromisoformat(cu.decode())).total_seconds())
                except (ValueError, TypeError, OverflowError):
                    giay = -1  # Mốc hỏng hoặc thiếu múi giờ, thay theo băm đã đọc.
                if giay >= 0:
                    cach = f", cách lượt trước {giay // 60} phút"
            nc.ghi_an_toan(p, luc.isoformat().encode(), h)
            if ghi_ngay(thu / "_don.txt", ngay):
                for f in thu.glob("*.txt"):
                    if PHIEN.fullmatch(f.stem) and luc.timestamp() - f.stat().st_mtime > 30 * 86400:
                        f.unlink()
        if ma is not None:
            tk = goc / "hook-thong-ke"
            for k in ma:
                ghi_ngay(tk / (k + ".txt"), ngay)
            ghi_ngay(tk / "_chay.txt", ngay)
    return cach


def xu_ly(o, phan_xa, luc=None):
    if o["hook_event_name"] != "UserPromptSubmit":
        return
    for k in ("prompt", "session_id", "cwd"):
        s = o[k]
        if not isinstance(s, str) or not s.strip() or "\0" in s:
            return
        s.encode()
    chu = loi_nguoi(o["prompt"])
    if not chu:
        return
    goc = CauHinh().lam_viec
    ma, tep = do(chu, nap(goc / "phan-xa.json")) if phan_xa else (None, [])
    luc = luc or datetime.now(VN)
    thu = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")[luc.weekday()]
    h = luc.hour
    buoi = "đêm" if h < 5 else "sáng" if h < 11 else "trưa" if h < 13 else "chiều" if h < 18 else "tối"
    cach = ""
    if ma is not None or PHIEN.fullmatch(o["session_id"]):
        try:
            cach = cap_nhat(goc, o["session_id"], luc, ma)
        except (OSError, nc.LoiNho):
            pass  # Đã lọc và dò xong, lỗi trạng thái chỉ làm mất khoảng cách.
    return "\n".join([f"{thu}, {luc:%d/%m/%Y %H:%M} giờ Việt Nam, buổi {buoi}{cach}", *tep])
