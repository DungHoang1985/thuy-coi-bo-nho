"""Phép thử đột biến: gỡ từng phần mã bảo vệ, chạy ca thường tương ứng, ca đó PHẢI trượt.

Chặn lỗi đã gặp hai lần (kiểm mù Antigravity và Duet): phép thử vẫn xanh khi gỡ mã bảo vệ.
Chỉ sửa BẢN SAO các tệp mã trong thư mục tạm, không bao giờ đụng tệp của kho.
Chạy: python -X utf8 cong-cu/dot_bien.py   (mã 0: mọi đột biến đều bị bắt; 1: còn đột biến sống)
Đoạn mã gốc đổi khiến một dòng không còn khớp đúng một lần thì dừng mã 2: cập nhật bảng DOT_BIEN."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

GOC = pathlib.Path(__file__).resolve().parent.parent

# (tệp, đoạn gốc, đoạn đột biến, -k chọn ca thường trong test_sua_kiem_mu.py)
DOT_BIEN = [
    ("goi.py", "lech = bool(c) and (mo.st_size < c[0] or",
     "lech = bool(c) and c[3] is not None and (mo.st_size < c[0] or", "cat_sau_luot_chua_bam"),
    ("goi.py", "if c and (n < c[0] or (c[3] is not None",
     "if c and c[3] is not None and (n < c[0] or (c[3] is not None", "kiem_cat_truoc_khi_bam"),
    ("goi.py", 'kq["canh_bao"] += _don_lam(lam_viec, dm)\n', "\n",
     "don_rac_truoc_khi_do_cho or don_rac_khi_drive_vang"),
    ("goi.py", "        _doi_ten_khong_de(db_tam, duong_dai(ra_db))",
     "        if not kq['loi_doc']:\n            _doi_ten_khong_de(db_tam, duong_dai(ra_db))", "dung_lai_loi_doc_van_ghi_ra"),
    ("dong-bo.py", "        if not isinstance(cu, dict):\n            bao(", "        if False:\n            bao(",
     "trang_thai_khong_phai_doi_tuong"),
    ("goi.py", "            if _mo_coi_da_co(p, ban_cho, da_luu, nho):", "            if True:", "mo_coi_khi_chua_co_goi"),
    ("goi.py", "    if n == 0 or (n, sha) in da_luu:", "    if n == 0:", "mo_coi_da_luu_tren_drive"),
    ("goi.py", "    if n == 0 or (n, sha) in da_luu:", "    if (n, sha) in da_luu:", "mo_coi_rong_thu_hoi"),
    ("goi.py", "    _thu_hoi_mo_coi(lam_viec, dm, set(), kq, nho)\n    ds = chi_muc", "    ds = chi_muc",
     "mo_coi_thu_hoi_truoc_khi_do_cho"),
    ("goi.py", '        if k.endswith(".zst") and (k, n, sha) not in da_cut:', '        if k.endswith(".zst"):',
     "zst_cut_nguon_mat_khi_drive_vang or zst_cut_da_ghi_nhan_nguon_doi"),
    ("goi.py", "if not (yen and (st is None or (st.st_size", "if not (yen and ((st.st_size",
     "zst_cut_cu_nguon_mat"),
    ("goi.py", "            except ThieuZstd:\n                raise  #", "            except KeyError:\n                raise  #",
     "thieu_zstd_khong_ghi_nhan_cut"),
    ("dong-bo.py", "            if r.returncode:", "            if False:", "lich_orca_ma_loi"),
    ("goi.py", "            if _dau_trung(q, n, sha):\n                return True",
     "            if False:\n                return True", "don_rac_khi_drive_vang or don_mo_coi_giu"),
    ("goi.py", "if not _dau_trung(nguon, st.st_size, _bam_dau(p, st.st_size)):", "if True:",
     "chi_doi_mtime_khi_doc"),
    ("goi.py", 'lưu nguyên byte")\n                with dm.db:\n                    dm.db.execute(',
     'lưu nguyên byte")\n                with dm.db:\n                    0 and dm.db.execute(', "zst_cut_mat_danh_muc"),
    ("goi.py", 'kq["day_du"] = not kq["can_thu_lai"] and not kq["can_xu_ly_tay"]',
     'kq["day_du"] = not kq["can_thu_lai"]', "ban_sao_xung_dot"),
    ("goi.py", 'canh.append(f"chưa dọn được {t}: {e}")', "raise", "tep_tam_bi_giu"),
    ("goi.py", "continue  # vẫn còn chỗ cho các phiên nhỏ phía sau", "break", "het_cho_tep_lon"),
    ("goi.py", "m = None  # nội dung", "pass  # ", "goi_lech_bam_ten"),
    ("goi.py", "if doi and sau.st_size == st.st_size:", "if False:", "ghi_de_cung_co"),
    ("goi.py", 'dc["tep_la"] = tep_la_tren_drive(drive)', 'dc["tep_la"] = []', "ban_sao_xung_dot"),
    ("dong-bo.py", ' + kq["ban_vang"] + kq["ban_hong"] + kq["ban_cut"]', "", "chi_muc_ban_cut"),
    ("goi.py", "(t is bool or not isinstance(v, bool))", "True", "manifest_bool"),
    ("goi.py", "if kq.manifest is not None:\n", "if False:\n", "hai_manifest"),
    ("dong-bo.py", "elif prompt is not None and canh is not None:", "elif False:", "lich_orca_loi"),
    ("goi.py", "if cut is None or st.st_mtime_ns > bay_gio_ns", "if True or st.st_mtime_ns > bay_gio_ns",
     "zst_cut_dung_yen"),
    ("goi.py", "if cut is None or st.st_mtime_ns > bay_gio_ns - DANG_GHI_GIAY * 10**9:", "if cut is None:",
     "zst_cut_dang_ghi"),
    ("goi.py", '            if doi:\n                raise LoiChep("tệp nén đang đổi',
     '            if False:\n                raise LoiChep("tệp nén đang đổi', "zst_them_khung"),
    ("goi.py", "and _dau_trung(q, n, sha) for row in cho[k]", "for row in cho[k]", "ban_cho_hong"),
    ("goi.py", "if dau and dau == truoc and da_kiem.sha", "if da_kiem.sha", "da_doc_doi"),
    ("goi.py", "_kiem_zst(p, n)  # bản chờ do phiên bản cũ tạo", "pass  # ", "ban_cho_zst_cu"),
    ("goi.py", "noi_it = cu and 100 * (n - cu[0]) <= cu[0]", "noi_it = cu and 10 * (n - cu[0]) <= cu[0]",
     "nghi_noi"),
    ("goi.py", "if os.stat(duong_dai(cha)).st_dev != os.stat(duong_dai(lam)).st_dev:", "if False:",
     "dung_lai_khac_o"),
    ("goi.py", 'dc["nen_cut"].append(k)', "pass", "zst_cut_dung_yen"),
    ("goi.py", 'dc["cho_mo_coi"] = sorted(', 'dc["x"] = sorted(', "mo_coi_khi_chua_co_goi"),
    ("goi.py", "                if not (yen and (st is None or", "                if True or not (yen and (st is None or",
     "zst_cut_cu_nguon_mat"),
]


def main():
    tam = pathlib.Path(tempfile.mkdtemp(prefix="dot-bien-"))
    try:
        (tam / "cong-cu").mkdir()
        for p in [*GOC.glob("*.py"), *GOC.glob("cong-cu/*.py")]:
            shutil.copyfile(p, tam / p.relative_to(GOC))  # bản sao trong thư mục tạm
        song = 0
        for tep, cu, moi, k in DOT_BIEN:
            dich = tam / tep
            goc = (GOC / tep).read_text("utf-8")
            if goc.count(cu) != 1:
                print(f"LỖI: đoạn gốc trong {tep} khớp {goc.count(cu)} lần (cần 1): {cu[:60]!r}")
                return 2
            dich.write_text(goc.replace(cu, moi), "utf-8")  # chỉ bản sao trong thư mục tạm
            try:
                r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                    "test_sua_kiem_mu.py", "-k", f"({k}) and not sai"],
                                   cwd=tam, capture_output=True, text=True, encoding="utf-8", timeout=300)
                bat = r.returncode == 1 and " failed" in r.stdout  # 1: có ca trượt (2+ là lỗi thu thập, không tính)
            except subprocess.TimeoutExpired:
                bat = False  # treo không phải là «bắt được»: báo SỐNG để người xem
                print(f"QUÁ GIỜ  {tep}: {k}")
            finally:
                dich.write_text(goc, "utf-8")
            song += not bat
            print(("bắt được " if bat else "SỐNG     ") + f"{tep}: {k}")
        print(f"đột biến sống: {song}/{len(DOT_BIEN)}")
        return 1 if song else 0
    finally:
        shutil.rmtree(tam, ignore_errors=True)  # thư mục tạm của chính lượt này


if __name__ == "__main__":
    sys.exit(main())
