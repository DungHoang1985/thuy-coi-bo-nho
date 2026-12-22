"""Lượt sao lưu hằng ngày và kết luận của nó: dong-bo, chep_nho, rồi kiểm hồ sơ, sổ bài học, cỡ MEMORY.md.

    python -I -X utf8 cong-cu/kiem_hang_ngay.py --bot <thư mục bot> --gio HH:MM        chạy một lượt
    python -I -X utf8 cong-cu/kiem_hang_ngay.py --bot <thư mục bot> --gio HH:MM --xem-nhip   kỳ này đã đạt chưa

--gio là giờ lịch sao lưu chạy hằng ngày, để biết lượt thuộc kỳ nào.

Mã thoát: 10 = đạt, CHỈ trả sau khi dấu «dat» của đúng lượt này đã ghi xuống đĩa và đọc lại khớp. 11 = hỏng. Mã khác
(1, 2, 120, 124...) là script sập hay bị giết: bên gọi phải coi là hỏng, nên không dùng 0 hay 1 cho kết luận nào.
Dấu nhịp `<lam_viec>/kiem-hang-ngay.json` ghi «dang_chay» lúc đầu; lượt sau còn thấy nó là lượt trước đã chết.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
import goi  # noqa: E402
import nho_chung as nc  # noqa: E402
from chung import VN, CauHinh  # noqa: E402

DAT, HONG = 10, 11
TONG_GIAY = 330  # trần chung cả lượt: lịch gọi giết ở 600 giây thì không ai kịp báo
TEN_NHIP = "kiem-hang-ngay.json"
CHO_TOI_DA = 2  # phiên chờ chép nốt mà số byte đã giữ chắc không tiến quá chừng này lượt liền là kẹt


def _chay(lenh, giay):
    """(mã, chữ in ra). Ghi ra tệp chứ không qua ống: tiến trình cháu còn giữ ống thì chờ mãi dù đã hết giờ."""
    with tempfile.TemporaryFile() as f:
        try:
            ma = subprocess.run(lenh, stdout=f, stderr=subprocess.STDOUT, timeout=giay,
                                creationflags=0x08000000 if os.name == "nt" else 0).returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            return -1, type(e).__name__
        f.seek(0)
        return ma, f.read().decode("utf-8", "replace")


def _doc_json(p):
    try:
        o = json.loads(p.read_bytes())
    except (OSError, ValueError):
        return {}
    return o if isinstance(o, dict) else {}


def ky_lich(gio, luc):
    """Kỳ lịch hằng ngày gần nhất đã tới giờ, tính tại `luc`."""
    ky = datetime.fromisoformat(f"{luc:%Y-%m-%d}T{gio}{luc:%z}")
    return (ky if ky <= luc else ky - timedelta(days=1)).isoformat()


def xet_dong_bo(ma, tt, ma_luot, truoc=None):
    """Lý do hỏng của lượt dong-bo, hoặc None. Chỉ tin kết luận mới ghi, mang đúng mã lượt vừa chạy."""
    if tt.get("ma_luot") != ma_luot or tt == truoc:
        return f"mã {ma}, không để lại kết luận của lượt này"
    if ma or tt.get("loi") != [] or tt.get("bao_dong") != []:
        return f"mã {ma}, {tt.get('bao_dong') or tt.get('loi')}"
    if tt.get("trang_thai") in (goi.DU, goi.DU_TRU_CODEX_VANG) or (
            tt.get("trang_thai") == goi.CHUA_DU and tt.get("cho_luot_sau")):  # chỉ còn phần lượt sau chép nốt
        return None
    return f"trạng thái lạ: {tt.get('trang_thai')}"


def luot(bot, ky, lam_viec, chay=_chay):
    nhip, ma_luot, het = lam_viec / TEN_NHIP, uuid.uuid4().hex, time.monotonic() + TONG_GIAY
    hong, cho, vang = [], {}, None

    def ghi(ket_qua, bam):
        o = {"ma_luot": ma_luot, "bot": bot, "ky": ky, "luc": datetime.now(VN).isoformat(timespec="seconds"), "ket_qua": ket_qua,
             "hong": hong, "cho": cho, "codex_vang": vang}
        nc.ghi_an_toan(nhip, json.dumps(o, ensure_ascii=False, indent=1).encode(), bam)
        return nc.doc_tep(nhip)[1]

    def buoc(ten, *lenh):
        ma, ra = chay(list(lenh), max(1, het - time.monotonic()))
        print(f"== {ten}: mã {ma}\n{ra[-1500:]}", flush=True)
        return ma, ra

    du, bam = nc.doc_tep(nhip)
    cu = _doc_json(nhip)
    if du is not None and cu.get("ket_qua") not in ("dat", "hong"):
        hong.append(f"lượt trước ({cu.get('luc')}) chết giữa chừng")
    bam = ghi("dang_chay", bam)
    ma, ra = buoc("git", "git", "-C", str(GOC), "status", "-sb", "--porcelain")
    if ma or ra.split("\n")[0].split("...")[0].strip() != "## main" or len(ra.strip().splitlines()) > 1:
        hong.append("git: kho không ở main hoặc không sạch, chưa sao lưu")
    else:
        py = [sys.executable, "-I", "-X", "utf8"]
        truoc = _doc_json(lam_viec / "trang-thai.json")
        ma, _ = buoc("dong-bo", *py, str(GOC / "dong-bo.py"), "--ma-luot", ma_luot)
        tt = _doc_json(lam_viec / "trang-thai.json")
        ly_do = xet_dong_bo(ma, tt, ma_luot, truoc)
        if ly_do:
            hong.append(f"dong-bo: {ly_do}")
        else:
            vang = tt.get("codex_vang")
            for k, moc in tt["cho_luot_sau"].items():
                moc_cu, lan = cu.get("cho", {}).get(k, (-1, 0))
                cho[k] = (moc, lan + 1 if moc <= moc_cu else 1)
            hong += [f"dong-bo: {k} chờ {lan} lượt mà phần đã giữ chắc không tiến" for k, (_, lan) in cho.items()
                     if lan > CHO_TOI_DA]
        for ten, *doi in (("chep_nho", "--bot", bot), ("ho_so", "kiem", "--bot", bot), ("bai_hoc", "kiem", "--bot", bot),
                          ("goi_nho", "co", "--that", bot)):
            ma, _ = buoc(ten, *py, str(GOC / "cong-cu" / f"{ten}.py"), *doi)
            hong += [f"{ten}: mã {ma}"] if ma else []
    print("HỎNG: " + "; ".join(hong) if hong else "ĐẠT", flush=True)
    ghi("hong" if hong else "dat", bam)
    return HONG if hong else DAT


def xem_nhip(bot, gio, luc, lam_viec):
    """Kỳ lịch hiện tại của đúng bot này đã có lượt «dat» chưa. Bắt được cả ca lịch không chạy hay bị giết sớm."""
    o = _doc_json(lam_viec / TEN_NHIP)
    print(json.dumps(o, ensure_ascii=False))
    ky = ky_lich(gio, luc)
    try:  # giờ xong phải có múi giờ và nằm trong kỳ, không ở tương lai (đồng hồ bị chỉnh)
        trong_ky = datetime.fromisoformat(ky) <= datetime.fromisoformat(o.get("luc")) <= luc
    except (ValueError, TypeError):
        return HONG
    dung = trong_ky and o.get("ma_luot") and (o.get("ket_qua"), o.get("bot"), o.get("ky")) == ("dat", bot, ky)
    return DAT if dung else HONG


def main(argv=None, chay=_chay):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bot", required=True)
    p.add_argument("--gio", required=True)
    p.add_argument("--xem-nhip", action="store_true")
    a = p.parse_args(argv)
    luc, lam_viec = datetime.now(VN), Path(CauHinh().lam_viec)
    return xem_nhip(a.bot, a.gio, luc, lam_viec) if a.xem_nhip else luot(a.bot, ky_lich(a.gio, luc), lam_viec, chay)


if __name__ == "__main__":
    sys.exit(main())
