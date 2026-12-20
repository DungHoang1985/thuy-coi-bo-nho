"""Tra lời anh trong chỉ mục.

    python -I -X utf8 tra.py --tu 'Key API' [--so 10]
    python -I -X utf8 tra.py --ngay hom-qua|hom-nay|tuan-truoc|2026-12-18|2026-12-15..2026-12-18
    python -I -X utf8 tra.py --mo <mã phiên (hoặc vài ký tự đầu)> [--day]
"""
import argparse
import os
import sqlite3
import sys
from datetime import date, datetime, time, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I bỏ thư mục script

from chung import VN, CauHinh, doc_gio, tach_tu, vi_tri_tu  # noqa: E402


def mot_dong(s, toi_da):
    s = " ".join(s.split())
    return s if len(s) <= toi_da else s[: toi_da - 1] + "…"


def gio(iso):
    d = doc_gio(iso)
    return f"{d:%d/%m/%Y %H:%M}" if d else "?"


def du_an_gon(p):
    p = p.replace("\\", "/").rstrip("/")
    phan = p.split("/")
    return "/".join(phan[-2:]) if len(phan) > 2 else p


def dem_cum(kd, cum):
    """Số lần cụm từ (đã bỏ dấu) xuất hiện nguyên từ."""
    tu, can = kd.split(), cum.split()
    n = len(can)
    return sum(1 for i in range(len(tu) - n + 1) if tu[i:i + n] == can) if n else 0


def trich(goc, cum, rong=70):
    vt, can = vi_tri_tu(goc), cum.split()
    for i in range(len(vt) - len(can) + 1):
        if [v[0] for v in vt[i:i + len(can)]] == can:
            a, b = vt[i][1], vt[i + len(can) - 1][2]
            dau = max(0, a - rong)
            doan = goc[dau:b + rong]
            return ("…" if dau else "") + mot_dong(doan, 3 * rong + len(cum)) + ("…" if b + rong < len(goc) else "")
    return mot_dong(goc, 2 * rong)


def tim(db, cau):
    """[(số lần, giờ tin khớp mới nhất, khóa, đoạn trích)] giảm dần theo số lần rồi độ mới."""
    cum = tach_tu(cau)
    if not cum:
        return [], cum
    phien = {}
    for khoa, ts, goc, kd in db.execute(
            "SELECT t.khoa,t.ts,t.goc,t.kd FROM tim JOIN tin t ON t.id=tim.rowid "
            "WHERE tim MATCH ? ORDER BY t.ts", ('"' + cum + '"',)):
        n = dem_cum(kd, cum)
        if n:
            p = phien.setdefault(khoa, [0, "", khoa, ""])
            p[0] += n
            p[1] = max(p[1], ts)
            p[3] = goc  # tin khớp mới nhất làm đoạn trích
    ra = sorted(phien.values(), key=lambda p: (p[0], p[1]), reverse=True)
    return [(p[0], p[1], p[2], trich(p[3], cum)) for p in ra], cum


def khoang_ngay(s, hom_nay=None):
    """Trả (ngày đầu, ngày cuối) theo lịch Việt Nam, tính cả hai đầu."""
    hom_nay = hom_nay or datetime.now(VN).date()
    if s == "hom-nay":
        return hom_nay, hom_nay
    if s == "hom-qua":
        d = hom_nay - timedelta(1)
        return d, d
    if s == "tuan-truoc":  # thứ Hai đến Chủ nhật của tuần trước
        dau = hom_nay - timedelta(hom_nay.weekday() + 7)
        return dau, dau + timedelta(6)
    a, _, b = s.partition("..")
    dau = date.fromisoformat(a)
    cuoi = date.fromisoformat(b) if b else dau
    if cuoi < dau:
        raise ValueError("ngày cuối đứng trước ngày đầu")
    return dau, cuoi


def theo_ngay(db, dau, cuoi):
    """[(giờ đầu, số tin trong khoảng, khóa, câu đầu trong khoảng)] theo thời gian."""
    def utc(d):
        return datetime.combine(d, time(), VN).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")

    phien = {}
    for khoa, ts, goc in db.execute(
            "SELECT khoa,ts,goc FROM tin WHERE ts>=? AND ts<? ORDER BY ts",
            (utc(dau), utc(cuoi + timedelta(1)))):
        p = phien.setdefault(khoa, [ts, 0, khoa, goc])
        p[1] += 1
    return sorted((tuple(p) for p in phien.values()), key=lambda p: p[0])


def thong_tin(db, khoa):
    r = db.execute("SELECT ma,du_an,bat_dau,ket_thuc FROM phien WHERE khoa=?", (khoa,)).fetchone()
    return r or (khoa.rsplit("/", 1)[-1], "?", "", "")


def ma_ngan(db, khoa):
    ma = thong_tin(db, khoa)[0]
    # phiên Codex mở đầu bằng 'rollout-' nếu thiếu id; còn lại 13 ký tự là đủ phân biệt
    return ma[:13]


def in_tu(db, cau, so):
    ket, cum = tim(db, cau)
    print(f"«{cau}»: {len(ket)} phiên" + (f", hiện {so}" if len(ket) > so else ""))
    for n, ts, khoa, doan in ket[:so]:
        _, du_an, _, _ = thong_tin(db, khoa)
        print(f"{n:>3}× {ma_ngan(db, khoa)}  {gio(ts)}  {du_an_gon(du_an)}\n     {doan}")


def in_ngay(db, s, so):
    dau, cuoi = khoang_ngay(s)
    ket = theo_ngay(db, dau, cuoi)
    khoang = f"{dau:%d/%m/%Y}" + ("" if dau == cuoi else f" - {cuoi:%d/%m/%Y}")
    print(f"{khoang} (giờ VN): {len(ket)} phiên, {sum(p[1] for p in ket)} tin của anh"
          + (f", hiện {so} phiên mới nhất" if len(ket) > so else ""))
    for ts, n, khoa, cau in ket[-so:]:
        _, du_an, _, _ = thong_tin(db, khoa)
        print(f"{gio(ts)}  {ma_ngan(db, khoa)}  {n:>2} tin  {du_an_gon(du_an)} | {mot_dong(cau, 80)}")


def in_mo(db, ch, ma, day):
    khop = db.execute("SELECT khoa,ma,du_an,bat_dau,ket_thuc FROM phien WHERE ma LIKE ? ESCAPE '!'",
                      (ma.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%",)).fetchall()
    if not khop:
        print(f"không thấy phiên {ma}")
        return 1
    if len({k[1] for k in khop}) > 1:
        print(f"{len(khop)} phiên cùng bắt đầu bằng {ma}, gõ dài hơn:")
        for k in khop[:10]:
            print(f"  {k[1]}  {gio(k[3])}  {du_an_gon(k[2])}")
        return 1
    for khoa, ma_du, du_an, dau, ket in khop:
        tin = db.execute("SELECT ts,goc FROM tin WHERE khoa=? ORDER BY ts,id", (khoa,)).fetchall()
        print(f"Phiên {ma_du}\nDự án: {du_an}\nTừ {gio(dau)} đến {gio(ket)} (giờ VN), {len(tin)} tin của anh"
              f"\nKhóa trong gói: {khoa} (lấy lại: dong-bo.py --khoi-phuc {khoa} --ra <tệp mới>)")
        for ts, goc in tin:
            print(f"[{gio(ts)}] {goc if day else mot_dong(goc, 300)}")
    return 0


def mo_chi_muc(ch):
    for p in (ch.db, ch.db_drive()):
        if p and p.exists():
            return sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    nhom = ap.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--tu")
    nhom.add_argument("--ngay")
    nhom.add_argument("--mo")
    ap.add_argument("--so", type=int, help="số phiên tối đa (--tu mặc định 10, --ngay 40)")
    ap.add_argument("--day", action="store_true", help="--mo: in nguyên văn, không cắt")
    a = ap.parse_args(argv)
    ch = CauHinh()
    db = mo_chi_muc(ch)
    if db is None:
        print("chưa có chỉ mục: chạy dong-bo.py trước")
        return 2
    try:
        if a.tu:
            in_tu(db, a.tu, a.so or 10)
        elif a.ngay:
            try:
                in_ngay(db, a.ngay, a.so or 40)
            except ValueError as e:
                print(f"--ngay không hiểu «{a.ngay}»: {e}")
                return 2
        else:
            return in_mo(db, ch, a.mo, a.day)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
