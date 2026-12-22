"""Một lệnh làm cả hai việc: đóng gói hội thoại lên Drive rồi cập nhật chỉ mục.

    python -I -X utf8 dong-bo.py            đóng gói + chỉ mục
    python -I -X utf8 dong-bo.py --chep     chỉ đóng gói lên Drive
    python -I -X utf8 dong-bo.py --chi-muc  chỉ cập nhật chỉ mục (từ nguồn trên máy)
    python -I -X utf8 dong-bo.py --kiem     đối chiếu danh mục với Drive và máy (chỉ đọc; đọc sha256 mọi gói)
    python -I -X utf8 dong-bo.py --khoi-phuc <khóa hay mã phiên> --ra <tệp MỚI> [--goi <tên gói>]
    python -I -X utf8 dong-bo.py --dung-lai-chi-muc --ra <tệp .db MỚI>   chỉ mục chỉ từ các gói trên Drive
    python -I -X utf8 dong-bo.py --kiem-giu-phien [3650]
                                            CHỈ ĐỌC cleanupPeriodDays trong ~/.claude/settings.json,
                                            thiếu hay nhỏ hơn thì cảnh báo (mã ra 1), không bao giờ ghi

Drive chỉ được THÊM tệp: mỗi lượt một gói bất biến + manifest (xem đầu goi.py). Ngắt giữa chừng rồi chạy lại là
tiếp tục. Chỉ một bản chạy một lúc (khóa tệp). Mã ra: 0 đủ hoặc chép có bản chờ bền trong ngưỡng; 1 chưa đủ hay có báo động (lỗi đóng gói, gói
thiếu/hỏng, tệp bị máy xóa mà chưa lưu, lỗi đọc/duyệt); 2 không thấy Drive, sai cấu hình hay sai tham số;
3 đã có bản đang chạy; 4 (khôi phục) đã ghi ra nhưng có thể không phải bản mới nhất
(gói mới hơn vắng/hỏng, đồng hồ lệch: xem cảnh báo).
"""
import argparse
import json
import os
import shutil
import sqlite3
import uuid
from contextlib import ExitStack, closing
import subprocess
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I bỏ thư mục script

import cau_hinh_claude  # noqa: E402
import chi_muc  # noqa: E402
import an_toan  # noqa: E402
import goi  # noqa: E402
from chung import VN, CauHinh, duong_dai  # noqa: E402


khoa_mot_ban = an_toan.khoa_mot_ban


def lich_orca(db, canh=None):
    """Nhớ cả prompt của lịch Orca đã xóa: thêm vào bảng, không bao giờ bớt. Lỗi gọi orca ghi vào `canh`."""
    db.execute("CREATE TABLE IF NOT EXISTS lich(prompt TEXT PRIMARY KEY)")
    orca = shutil.which("orca")
    if orca:
        try:
            r = subprocess.run([orca, "automations", "list", "--json"], capture_output=True,
                               encoding="utf-8", timeout=30)
            if r.returncode:
                raise OSError(f"orca trả mã {r.returncode}: {(r.stdout or '')[:80]}")
            kq = json.loads(r.stdout).get("result")
            muc = kq.get("automations", []) if isinstance(kq, dict) else kq or []
            for a in muc:
                prompt = a.get("prompt") if isinstance(a, dict) else None
                if isinstance(prompt, str) and prompt.strip():
                    db.execute("INSERT OR IGNORE INTO lich VALUES(?)", (prompt.strip(),))
                elif prompt is not None and canh is not None:
                    canh.append(f"lịch Orca có prompt không phải chuỗi: {str(prompt)[:60]}")
        except (OSError, ValueError, AttributeError, TypeError, subprocess.TimeoutExpired) as e:
            if canh is not None:
                canh.append(f"không đọc được lịch Orca: {type(e).__name__}: {str(e)[:120]}")
    return [r[0] for r in db.execute("SELECT prompt FROM lich")]


def bao(s):
    s = str(s).encode("utf-8", "backslashreplace").decode("utf-8")  # tên tệp không hợp lệ UTF-8 không được làm sập lệnh
    print(f"{datetime.now(VN):%H:%M:%S} {s}", flush=True)


def _gon(dc):
    """Kết quả -> số liệu gọn (danh sách thì đếm)."""
    return {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in dc.items()}


BAO_DONG = goi.BAO_DONG


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--chi-muc", action="store_true")
    ap.add_argument("--kiem", action="store_true",
                    help="chỉ đọc kho; vẫn giữ khóa nên tạo thư mục làm việc và tệp khóa nếu chưa có")
    ap.add_argument("--chep", action="store_true")
    ap.add_argument("--khoi-phuc", metavar="MAU")
    ap.add_argument("--dung-lai-chi-muc", action="store_true")
    ap.add_argument("--goi", metavar="TEN_GOI")
    ap.add_argument("--ra")
    ap.add_argument("--kiem-giu-phien", type=int, nargs="?", const=cau_hinh_claude.MUC_MONG_MUON,
                    metavar="SO_NGAY")
    nhom = ap.add_mutually_exclusive_group()
    nhom.add_argument("--xac-nhan-vang", metavar="KHOA")
    nhom.add_argument("--da-doi-chieu-lich-su", action="store_true")
    nhom.add_argument("--xac-nhan-mat", metavar="KHOA", help="phần chưa lưu của đúng khóa này đã mất hẳn; cần --nguoi")
    ap.add_argument("--nguoi", help="tên người xác nhận, dùng với --xac-nhan-mat")
    ap.add_argument("--ly-do")
    ap.add_argument("--ma-luot", help="ghi vào trang-thai.json để bên gọi biết kết luận là của đúng lượt này")
    a = ap.parse_args(argv)
    a.xac_nhan = a.xac_nhan_vang is not None or a.da_doi_chieu_lich_su or a.xac_nhan_mat is not None
    if a.xac_nhan and (not a.ly_do or a.kiem or a.chep or a.chi_muc or a.khoi_phuc is not None
                       or a.dung_lai_chi_muc or a.kiem_giu_phien is not None):
        ap.error("Xác nhận cần --ly-do và chạy riêng")
    if a.ly_do is not None and not a.xac_nhan:
        ap.error("--ly-do cần lệnh xác nhận")
    if bool(a.nguoi) != (a.xac_nhan_mat is not None):
        ap.error("--xac-nhan-mat và --nguoi phải đi cùng nhau")
    ch = CauHinh()
    loi_tach = an_toan.kiem_tach_roi(ch.drive, ch.lam_viec, goc_drive=ch.drive.parent)
    if loi_tach:  # mọi thao tác ghi cục bộ (chỉ mục, danh mục, trang-thai.json) sẽ đụng tệp trên Drive
        bao("LỖI: " + loi_tach)
        return 2
    if a.kiem_giu_phien is not None:  # chỉ đọc, không bao giờ ghi settings.json
        kq = cau_hinh_claude.kiem_thoi_han(ch.settings_claude, a.kiem_giu_phien)
        bao(("CẢNH BÁO: " + kq["canh_bao"]) if kq["canh_bao"] else f"cleanupPeriodDays = {kq['gia_tri']}: đủ")
        return 0 if kq["dat"] else 1
    if (a.xac_nhan or a.kiem or a.khoi_phuc or a.dung_lai_chi_muc) and not ch.drive.parent.exists():
        bao(f"LỖI: không thấy {ch.drive.parent} (Google Drive chưa chạy?)")
        return 2
    try:
        with ExitStack() as phien:
            khoa = ["dong-bo.khoa"]
            if a.xac_nhan or a.kiem or a.khoi_phuc or a.dung_lai_chi_muc:
                khoa.append("goi.khoa")
            for ten in khoa:
                giu = khoa_mot_ban(ch.lam_viec / ten)
                if giu is None:
                    bao("đã có một bản đang chạy, dừng.")
                    return 3
                phien.enter_context(giu)
            return _chay(ch, a, phien)
    except (OSError, sqlite3.Error, json.JSONDecodeError) as e:
        bao(f"LỖI lưu trữ: {e}")
        return 1


def _chay(ch, a, phien):
    if a.xac_nhan:
        try:
            if a.xac_nhan_mat is not None:
                goi.xac_nhan_mat(ch.nguon, ch.drive, ch.lam_viec, a.xac_nhan_mat, a.nguoi, a.ly_do)
            else:
                goi.xac_nhan(ch.nguon, ch.drive, ch.lam_viec, a.xac_nhan_vang, a.ly_do)
        except ValueError as e:
            bao(str(e))
            return 1
        bao("Đã ghi nhật ký xác nhận")
        a.kiem = True
    if a.khoi_phuc:
        if not a.ra:
            bao("LỖI: cần --ra <tệp MỚI>")
            return 2
        if os.path.lexists(duong_dai(a.ra)):
            bao(f"LỖI: {a.ra} đã có: không đè")
            return 2
        ma, thong_bao = goi.khoi_phuc(ch.drive, a.khoi_phuc, a.ra, a.goi, lam_viec=ch.lam_viec, nguon=ch.nguon)
        bao(thong_bao)
        return ma
    if a.kiem:
        kq = goi.kiem(ch.nguon, ch.drive, ch.lam_viec)
        print(json.dumps(_gon(kq), ensure_ascii=False))
        for k in BAO_DONG:
            for x in kq[k][:5]:
                bao(f"BÁO ĐỘNG {k}: {x}")
            if kq[k] and k in goi.XU_LY_TAY:
                bao(f"  cách gỡ ({k}): {goi.XU_LY_TAY[k]}")
        if any(x.startswith("codex/") for x in kq["chua_luu"] + kq["chua_co_ban"]):
            bao("NHẮC: có phiên Codex chưa lưu phần mới. Chạy --chep sớm: tệp Codex có thể biến mất, khi đó phần này "
                "không lấy lại được")
        bao(kq["ket_luan"])
        for x in kq["codex_vang"][:5]:
            bao(f"  không còn trên máy (đã xem thì --xac-nhan-vang được): {x}")
        for x in kq["tep_tam_tren_drive"][:5]:
            bao(f"CẢNH BÁO: tệp tạm sót trên Drive (lượt sau dọn nếu nhật ký có và khớp băm; không thì xóa tay): {x}")
        return 1 if kq["trang_thai"] == goi.CHUA_DU else 0
    if a.dung_lai_chi_muc:
        if not a.ra:
            bao("LỖI: cần --ra <tệp .db MỚI>")
            return 2
        ra = an_toan.trong_lam_viec(os.path.abspath(a.ra), ch.lam_viec, ch.drive.parent, ch.settings_claude)
        kq = goi.dung_lai_chi_muc(ch.drive, ch.lam_viec, ra, ch.nguon, bao=bao,
                                  du_phong=ch.hoi_thoai if ch.hoi_thoai.exists() else None)
        bao(json.dumps(_gon(kq), ensure_ascii=False))
        for x in kq["can_thu_lai"][:10]:
            bao(f"CHƯA ĐỦ, cần thử lại: {x}")
        for x in kq["can_xu_ly_tay"][:10]:
            bao(f"CẦN XỬ LÝ TAY: {x}")
        bao(kq["ket_luan"])
        if kq["trang_thai"] == goi.CHUA_DU:
            bao(f"Đã ghi phần đọc được vào {ra}. Thử lại thì dùng một tên --ra MỚI (không đè tệp đã có).")
        return 1 if kq["trang_thai"] == goi.CHUA_DU else 0
    loi, tk = [], {"ma_luot": a.ma_luot}
    duong_db = an_toan.trong_lam_viec(ch.db, ch.lam_viec, ch.drive.parent, ch.settings_claude)
    db = phien.enter_context(closing(chi_muc.mo_db(duong_db)))
    canh_lich = []
    lich = lich_orca(db, canh_lich)
    db.commit()
    for x in canh_lich:
        bao("CẢNH BÁO: " + x)
    if not a.chi_muc:
        da_doc = {}
        kq = goi.dong_goi(ch.nguon, ch.drive, ch.lam_viec, lich=lich, bao=bao, da_doc=da_doc)
        loi += kq.pop("loi")
        canh = kq.pop("canh_bao")
        if kq.get("drive_vang"):
            bao(loi[-1])
            _ghi_trang_thai(ch, dict(tk, **kq), loi)
            return 2
        hoan = kq.pop("phien_hoan", {})
        dc = goi.kiem(ch.nguon, ch.drive, ch.lam_viec, hoan, da_doc)
        them = dc["ghi_them_sau_chup"]
        goi.ghi_da_thay(ch.drive, ch.lam_viec, them)
        hoan, bao_dong = set(dc["hoan_hop_le"]), []
        for k in BAO_DONG:
            muc = [x for x in dc[k] if k not in ("cho", "chua_luu") or x not in hoan]
            if muc:
                loi.append(f"{k}: {len(muc)} mục, xem --kiem")
                bao_dong += [f"{k}: {x}" for x in muc]
        if loi:
            goi.dat_ket_luan(dc, True)
        tk.update(_gon(kq), **_gon({k: dc[k] for k in ("day_du", "trang_thai", "ket_luan", "codex_vang")}),
                  cho_luot_sau=len(hoan | set(them)), ghi_them_sau_chup=them, bao_dong=bao_dong)
        bao(dc["ket_luan"])
        if hoan:
            bao(f"CẢNH BÁO: còn {kq['byte_cho']} byte trên ổ làm việc, tuổi {kq['tuoi_cho_giay']} giây")
        bao(json.dumps(_gon(tk), ensure_ascii=False))
        for x in loi[:5] + [f"CẢNH BÁO: {c}" for c in canh[:5]]:
            bao("  " + x)
    if a.chep:
        _ghi_trang_thai(ch, tk, loi)
        return 1 if loi else 0
    kq = chi_muc.cap_nhat(db, ch.nguon, lich=lich, bao=bao, du_phong=ch.hoi_thoai if ch.hoi_thoai.exists() else None)
    db.commit()
    tk.update(chi_muc.thong_ke(db, lich))
    # Bản lưu cũ vắng, hỏng hay cụt là bất thường: báo bằng mã khác 0, không chỉ đếm.
    loi += kq["loi_doc"] + kq["loi_duyet"] + kq["ban_vang"] + kq["ban_hong"] + kq["ban_cut"]
    tk.update(phien_can_quet=kq["phien_can_quet"], phien_da_quet=kq["phien_da_quet"],
              loi_doc=len(kq["loi_doc"]), loi_duyet_chi_muc=len(kq["loi_duyet"]), bo_tin_lich=kq["bo_lich"],
              ban_luu_vang=len(kq["ban_vang"]), ban_drive_hong=len(kq["ban_hong"]), ban_cut=len(kq["ban_cut"]),
              co_chi_muc_byte=ch.db.stat().st_size,
              claude_cleanupPeriodDays=cau_hinh_claude.xem_thoi_han(ch.settings_claude))
    giu_phien = cau_hinh_claude.kiem_thoi_han(ch.settings_claude)
    if giu_phien["canh_bao"]:  # chỉ cảnh báo, không ghi settings.json
        tk["canh_bao_giu_phien"] = giu_phien["canh_bao"]
        bao("CẢNH BÁO: " + giu_phien["canh_bao"])
    _ghi_trang_thai(ch, tk, loi, chi_muc=a.chi_muc)
    bao(json.dumps(_gon(tk), ensure_ascii=False))
    for x in loi[:5]:
        bao("  " + x)
    return 1 if loi else 0


def _ghi_trang_thai(ch, tk, loi, chi_muc=False):
    tt = an_toan.trong_lam_viec(ch.lam_viec / "trang-thai.json", ch.lam_viec, ch.drive.parent, ch.settings_claude)
    luc = datetime.now(VN).isoformat(timespec="seconds")
    if chi_muc:
        cu = {}
        if os.path.exists(duong_dai(tt)):
            try:
                with open(duong_dai(tt), "rb") as f:
                    cu = json.loads(f.read())
            except ValueError:  # JSON sai hay không phải UTF-8 (UnicodeDecodeError là ValueError)
                cu = None
        if not isinstance(cu, dict):
            bao("CẢNH BÁO: trang-thai.json cũ không đọc được thành đối tượng, ghi lại từ đầu")
            cu = {}
        tk = dict(cu, **tk, loi_chi_muc=loi[:20], luc_chi_muc=luc)
    else:
        tk = dict(tk, loi=loi[:20], luc=luc)
    tam = tt.with_name(f"{an_toan.TIEN_TO_TAM}{uuid.uuid4().hex}{an_toan.DUOI_TAM}")
    try:
        with open(duong_dai(tam), "xb") as f:
            f.write(json.dumps(tk, ensure_ascii=False, indent=2).encode("utf-8", "backslashreplace"))  # tên tệp lạ
            f.flush()
            os.fsync(f.fileno())
        os.replace(duong_dai(tam), duong_dai(tt))
    finally:
        an_toan._xoa_tam(duong_dai(tam))


if __name__ == "__main__":
    sys.exit(main())
