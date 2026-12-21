"""Phép thử đột biến: gỡ từng phần mã bảo vệ, chạy ca thường tương ứng, ca đó PHẢI trượt.

Chặn lỗi đã gặp hai lần (kiểm mù Antigravity và Duet): phép thử vẫn xanh khi gỡ mã bảo vệ.
Chỉ sửa BẢN SAO các tệp mã trong thư mục tạm, không bao giờ đụng tệp của kho.
Chạy: python -X utf8 cong-cu/dot_bien.py   (mã 0: mọi đột biến đều bị bắt; 1: còn đột biến sống)
Đoạn mã gốc đổi khiến một dòng không còn khớp đúng một lần thì dừng mã 2: cập nhật bảng DOT_BIEN."""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

GOC = pathlib.Path(__file__).resolve().parent.parent

# (tệp, đoạn gốc, đoạn đột biến, -k chọn ca thường[, tệp phép thử; mặc định test_sua_kiem_mu.py])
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
    # ---- việc 2: hồ sơ theo việc, phần chung, sao lưu thư mục nhớ (test_ho_so.py)
    ("nho_chung.py", '    if doc_tep(dich)[1] != bam_luc_doc:\n        raise LoiNho(f"{dich.name}: tệp đổi',
     '    if False:\n        raise LoiNho(f"{dich.name}: tệp đổi', "ghi_chen_bam_lech or ghi_tep_chua_co_ma_da_co",
     "test_ho_so.py"),
    ("nho_chung.py", '                dich = cho_phep_chuyen.get(e["muc"])', '                dich = "luu-tru"',
     "chuyen_chot_bac_sang_luu_tru", "test_ho_so.py"),
    ("nho_chung.py", "TU_TOI_THIEU, KY_TU_TOI_THIEU = 4, 16", "TU_TOI_THIEU, KY_TU_TOI_THIEU = 1, 1", "trich_duoi_4_tu",
     "test_ho_so.py"),
    ("nho_chung.py", '        if co_trich(g, t):\n            ra["khop"] = True',
     '        if co_trich(g, t) or tach_tu(t) in tach_tu(g):\n            ra["khop"] = True', "trich_lech_dau",
     "test_ho_so.py"),
    ("nho_chung.py", "    if tre <= AN_HAN_NGAY:\n        return None, f\"phiên {khoa} chưa có trong chỉ mục lẫn trên máy: ân hạn "
     "tới {AN_HAN_NGAY} ngày sau {ngay}\"\n    return f\"phiên {khoa} không có trong chỉ mục sau",
     "    if True:\n        return None, f\"phiên {khoa} chưa có trong chỉ mục lẫn trên máy: ân hạn "
     "tới {AN_HAN_NGAY} ngày sau {ngay}\"\n    return f\"phiên {khoa} không có trong chỉ mục sau",
     "chua_chi_muc_3_ngay", "test_ho_so.py"),
    ("nho_chung.py", "    tu_phien = _loi_tu_phien(khoa, nguon_phien)", "    tu_phien = None",
     "phien_dang_chay_doc_tep_goc", "test_ho_so.py"),
    ("nho_chung.py", "        if co_tep:\n            raise LoiNho(", "        if False:\n            raise LoiNho(",
     "ban_ke_thieu_hong", "test_ho_so.py"),
    ("nho_chung.py", "if isinstance(tl, str) and chuan(tl) == chuan(phuong_an) and chuan(phuong_an):", "if True:",
     "hoi_phuong_an_khac", "test_ho_so.py"),
    ("nho_chung.py", '            if n > 0:\n                loi.append(f"{nhan}: dòng không có trong bản kê',
     '            if False:\n                loi.append(f"{nhan}: dòng không có trong bản kê', "dong_la_sua_tay",
     "test_ho_so.py"),
    ("nho_chung.py", '        ghi_an_toan(t["duong"], t["noi_dung"].encode("utf-8"), t["truoc"])', "        pass",
     "ngat_giua_luot_ghi_lan_sau_hoan_tat", "test_ho_so.py"),
    ("nho_chung.py", "            os.remove(duong_dai(tam))", "            pass", "ghi_loi_quyen_windows_don_tam",
     "test_ho_so.py"),
    ("nho_chung.py", '    if f is None:\n        raise LoiNho(f"phiên khác đang ghi',
     '    if False:\n        raise LoiNho(f"phiên khác đang ghi', "khoa_mot_ban", "test_ho_so.py"),
    ("nho_chung.py", "if not _TEN.fullmatch(phan) or phan in _TEN_CAM_WIN:", "if not _TEN.fullmatch(phan):",
     "ten_khong_hop_le", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '        if muc == "chot" and ma in thay:\n            continue',
     "        if False:\n            continue", "xem_an_dong_bi_thay", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '    if nc.da_xac_minh(ch.lam_viec, m["nguon"], m["trich"], getattr(ch, "chi_nguoi_dung", True)):\n        return None, None\n    return f"nguồn',
     '    if True:\n        return None, None\n    return f"nguồn', "nguon_pr_bam_khac_ngoai_tuyen", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '    if loi:\n        raise nc.LoiNho("hồ sơ không qua kiểm, chưa ghi:',
     '    if False:\n        raise nc.LoiNho("hồ sơ không qua kiểm, chưa ghi:', "ghi_khi_ho_so_bi_sua_tay_bi_tu_choi",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", '        if cu.get("bam") == bam and', "        if False and", "chep_nho_hai_lan_khong_doi",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", ' and (thu_muc / cu["goi"]).is_file()', "", "chep_nho_goi_cu_mat_thi_chep_lai",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "if shutil.disk_usage(thu_muc).free < n + du_trong_drive:", "if False:",
     "chep_nho_het_cho_drive", "test_ho_so.py"),
    # ---- việc 2, sửa theo phản biện 0d14bee
    ("nho_chung.py", '"SELECT goc FROM tin WHERE khoa=?", (khoa,)', '"SELECT goc FROM tin WHERE ?=?", (khoa, khoa)',
     "trich_o_phien_khac", "test_ho_so.py"),
    ("cong-cu/ho_so.py", 'if "[SUY RA]" in d and muc not in ("muc-tieu", "cho", "loi"):', "if False:",
     "suy_ra_trong_da_chot", "test_ho_so.py"),
    ("nho_chung.py", "    if d > hom_nay:", "    if False:", "ngay_tuong_lai", "test_ho_so.py"),
    ("cong-cu/ho_so.py", "            if so not in x_luu:", "            if False:", "chuyen_tay_dang_cho_thieu_xong",
     "test_ho_so.py"),
    ("cong-cu/ho_so.py", "        if con_doc_duoc:", "        if False:", "khoi_tao_lai_ban_ke_con_tot", "test_ho_so.py"),
    # (đối chiếu bản sao ở khoi-tao-lai nay được phép kiểm đủ kiem_day_du bao trùm: không còn là đột biến riêng)
    ("cong-cu/ho_so.py", "    ten |= {p.stem[len(tien_to):]", "    ten |= set() and {p.stem[len(tien_to):]",
     "kiem_tat_ca_bat_xoa_ca_ho_so", "test_ho_so.py"),
    ("nho_chung.py", '{".", "..", "subagents"} & set(', "set() & set(", "khoa_phien_khong_an_toan", "test_ho_so.py"),
    ("cong-cu/ho_so.py", "    loi += nc.kiem_so(so, ho.dong(), CHO_PHEP_CHUYEN)",
     "    loi += [] if do else nc.kiem_so(so, ho.dong(), CHO_PHEP_CHUYEN)", "ghi_do_van_kiem_tep_khac", "test_ho_so.py"),
    ("nho_chung.py", '    if not an_han:\n        return f"không thấy phiên', '    if False:\n        return f"không thấy phiên',
     "ghi_phai_thay_phien", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '        if kq == "vang" and ch.dang_ghi:', "        if False:", "ghi_hoi_phai_doc_tep_phien",
     "test_ho_so.py"),
    ("nho_chung.py", "van = [x for x in van_ban_mang(loai, d, chay) if not (bo_tac_tu and DAU_TAC_TU.search(x))]",
     "van = van_ban_mang(loai, d, chay)", "nguon_pr_dau_tac_tu", "test_ho_so.py"),
    ("nho_chung.py", 'return re.search(r"(?<!\\w)" + re.escape(t) + r"(?!\\w)", g) is not None', "return t in g",
     "trich_cat_giua_tu", "test_ho_so.py"),
    ("nho_chung.py", "    _don_tam_sot(dich)\n", "\n", "don_tam_sot", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '    if loi:\n        raise nc.LoiDoiSo("nội dung mới không qua kiểm định dạng',
     '    if False:\n        raise nc.LoiDoiSo("nội dung mới không qua kiểm định dạng',
     "trich_co_suy_ra_khong_lam_ket_ho_so", "test_ho_so.py"),
    ("cong-cu/ho_so.py", 'and os.environ.get("BO_NHO_THU") != "1":', "and False:", "co_thu_can_bien_moi_truong",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "and not ten.startswith(rieng))", "and False)", "chep_nho_bo_ban_ke_bot_khac", "test_ho_so.py"),
    ("cong-cu/kiem_rieng_tu.py", 'r"(?<![0-9A-Fa-f])(?!"', 'r"(?<![0-9A-Fa-f-])(?!"', "bat_duoc", "test_rieng_tu.py"),
    # ---- việc 2, sửa theo kiểm mù 716ad05 (Neon, Helium)
    ("cong-cu/ho_so.py", '    so_moi = {k: v for k, v in (ho.so or {}).items() if k != "dang_ghi"}', "    so_moi = {}",
     "khoi_tao_lai_con_bao_sau_lan_ghi_ke", "test_ho_so.py"),
    ("cong-cu/ho_so.py", '        if loi:\n            raise nc.LoiNho("hồ sơ hiện tại không qua kiểm, không dựng',
     '        if False:\n            raise nc.LoiNho("hồ sơ hiện tại không qua kiểm, không dựng', "khoi_tao_lai_kiem_du",
     "test_ho_so.py"),
    ("cong-cu/ho_so.py", '    if o.get("dang_ghi"):\n        raise nc.LoiNho(f"gói {goi} chụp giữa',
     '    if False:\n        raise nc.LoiNho(f"gói {goi} chụp giữa', "khoi_tao_lai_ban_sao_hong", "test_ho_so.py"),
    ("cong-cu/ho_so.py", "        o = nc.doc_ban_ke(du)", "        o = json.loads(du)", "khoi_tao_lai_ban_sao_hong",
     "test_ho_so.py"),
    ("cong-cu/ho_so.py", '    return phan[1] if len(phan) > 1 else ""', "    return phan[1]", "xem_dong_mot_tu",
     "test_ho_so.py"),
    ("cong-cu/ho_so.py", "    if ch.kiem_mang:  # PR, commit: có thật trên GitHub", "    if False:",
     "bac_nguon_pr_co_that or bac_nguon_mang_khong_co", "test_ho_so.py"),
    ("nho_chung.py", "    ngoai_drive(dich.parent)\n", "\n", "ghi_an_toan_tu_choi_drive", "test_ho_so.py"),
    ("cong-cu/ho_so.py", "            nc.ngoai_drive(p)", "            pass", "kiem_mang_lam_viec_trong_drive",
     "test_ho_so.py"),
    ("nho_chung.py", "    return (*chi_muc._LOI_DOC, ValueError, UnicodeDecodeError)",
     "    return (OSError, EOFError, ValueError)", "phien_zst_hong_ma_1", "test_ho_so.py"),
    ("nho_chung.py", '_tim_hoi(chi_muc._mo_dong(p, khoa.endswith(".zst")), ', '_tim_hoi(open(duong_dai(p), "rb"), ',
     "hoi_phien_zst", "test_ho_so.py"),
    ("nho_chung.py", '|🤖",', '|🤖|orca orchestration",', "nguon_pr_nhac_ten_lenh", "test_ho_so.py"),
    ("cong-cu/ho_so.py", "            ch.cho_luu.append((a.nguon, _trich_hoi(cau, trich)))",
     "            nc.luu_xac_minh(ch.lam_viec, a.nguon, _trich_hoi(cau, trich))", "bo_dem_khong_mo_coi",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "    if not drive.is_dir():", "    if False:", "chep_nho_drive_vang", "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "            os.remove(duong_dai(t))", "            pass", "chep_nho_don_goi_cuc_bo_sot",
     "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "            khoa.enter_context(nc.giu_khoa(lam_viec, t))", "            pass",
     "chep_nho_cho_khoa_ho_so", "test_ho_so.py"),
    # ---- việc 2, xác nhận hẹp 1c04748
    ("cong-cu/chep_nho.py", "            if m.name in thay:", "            if False:", "kiem_goi_bat_goi_hong",
     "test_ho_so.py"),
    # (so json.loads MANIFEST.json là lớp thứ hai: byte của nó đã được so băm ở `can`, nên không là đột biến riêng)
    ("cong-cu/chep_nho.py", '    can["MANIFEST.json"] = (hashlib.sha256(du_manifest).hexdigest(), len(du_manifest))',
     '    thay_mf = None', "kiem_goi_bat_goi_hong or kiem_goi_dung", "test_ho_so.py"),
    ("cong-cu/chep_nho.py", '    khoa = sorted(f"{tien_to}{t}" for t in ten if _ten_hop_le(t))',
     '    khoa = sorted(f"{tien_to}{t}" for t in ten)', "chep_nho_tep_la_trong_ho_so", "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "                if moi:  # hồ sơ tạo sau", "                if False:  # hồ sơ tạo sau",
     "chep_nho_ho_so_moi_trong_luc_chup", "test_ho_so.py"),
    ("cong-cu/chep_nho.py", "            with contextlib.ExitStack() as khoa:",
     "            khoa = contextlib.ExitStack()\n            with contextlib.nullcontext():",
     "chep_nho_nha_khoa_ho_so_khi_tai_len", "test_ho_so.py"),
    # ---- việc 5: sổ bài học (test_bai_hoc.py)
    ("cong-cu/bai_hoc.py", 'if any(m["loai"] == a.lenh and nguon_chuan(m["nguon"]) == nguon_chuan(a.nguon) for m, _ in b.ghi):', "if False:",
     "ghi_trung", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "            if dem_gap(bai, b.ma) >= 2 and (not b.meta.get(\"chan\") or l3):", "            if False:",
     "tu_gap_hai_phai_co_chan or gop_dem_cong_don", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "            ra |= _nguon_gap(bai, b.ma, da_xet)", "            pass", "gop_dem_cong_don",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if dich in chuoi:\n                loi.append(f"{b.ma}: vòng gộp")',
     '            if False:\n                loi.append(f"{b.ma}: vòng gộp")', "vong_gop", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if not dich.hieu_luc():  # chặn chuỗi", "        if False:  # chặn chuỗi",
     "gop_vao_bai_da_gop", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if b.trang_thai == "da-chan" and loai != "may":', "    if False:", "da_chan_mem_sua_tay",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if a.da_chan and p[0] != "may":', "    if False:", "da_chan_ma_la_mem", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "            if date.fromisoformat(k[\"ngay\"]) < hom_nay:", "            if False:",
     "chan_chua_qua_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        elif not re.search(rf"(?m)^\\s*-?\\s*name:\\s*[\'\\"]?{re.escape(k[\'buoc\'].strip())}[\'\\"]?\\s*$", chu):',
     '        elif False:', "chan_may_khong_co", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        elif len(muc) < 8 or muc not in [x.strip() for x in chu.splitlines()]:', "        elif False:", "chan_mem_muc_khong_co",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if not isinstance(cum, (dict, list)) or k["cum"] not in cum:', "            if False:",
     "chan_hook_cum_khong_co", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "    if len(tinh) > TOI_DA_BAI_LOI:", "    if False:", "loi_bai_thu_16", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if len(du) - bo > TOI_DA_BYTE_LOI:", "        if False:", "loi_qua_4000_byte",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if b.tep == LOI and b.nhom == "an-toan" and b.hieu_luc():', "        if False:",
     "khong_day_bai_an_toan", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if "ngoai-le-den" in b.meta and b.tep == LOI and b.meta["ngoai-le-den"] < hom_nay.isoformat():', "            if False:",
     "ngoai_le_qua_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "    im = cuoi is None or (hom_nay - cuoi).days > NGAY_IM", "    im = True",
     "hook_doi_chung", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '[m["ngay"] for m, _ in b.ghi] + [b.meta.get("ngay-chan", "")]', '[m["ngay"] for m, _ in b.ghi]',
     "hook_doi_chung", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if nhip is None or (hom_nay - nhip).days > NGAY_NHIP_TIM:", "        if False:",
     "hook_doi_chung", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if khop is not None and (hom_nay - khop).days <= NGAY_IM:\n            return []",
     "        if False:\n            return []", "hook_doi_chung", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        return [f"{b.ma}: mục nạp đã lệch, không đề xuất', '        return [] or [f"{b.ma}: ĐỀ XUẤT TẮT lệch',
     "mem_31_ngay", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "                    if int(m[\"so\"]) != hien.so:", "                    if False:",
     "dong_ghi_lech_bai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        da = [b.so for b in bai.values()] + [int(e[\"ma\"][3:])",
     "        da = [b.so for b in bai.values() if b.tep == LOI] + [0 * int(e[\"ma\"][3:])",
     "ma_khong_tai_dung", "test_bai_hoc.py"),
    ("nho_chung.py", '                if dich == "*":', '                if False:', "chuyen_tay_bai_giua_tep",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        ch.chi_nguoi_dung = False", "        pass", "gap_nguon_pr_tac_tu_viet", "test_bai_hoc.py"),
    # ---- việc 5, sửa theo phản biện 7afeb56
    ("cong-cu/bai_hoc.py", "        if nguon.nhom != dich.nhom:  # chỉ hợp nhất", "        if False:  # chỉ hợp nhất",
     "gop_khong_day_an_toan", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if nguon.nhom == "an-toan" and nguon.tep == LOI and dich.tep != LOI:', "        if False:",
     "gop_khong_day_an_toan", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if e["tep"] == LOI and b.tep != LOI and b.nhom == "an-toan" and b.hieu_luc():',
     "        if False:", "chuyen_tay_an_toan_khoi_loi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if isinstance(vd, dict) and _lech_vong_doi(b, vd):",
     "        if False:", "sua_tay_vong_doi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "kiem_chan(b, ch.ban_ghi(), ch.hom_nay,", "kiem_chan(b, ch, ch.hom_nay,",
     "chan_kho_chua_anh_xa_khong_co_that", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if b.nhom != "an-toan" or b.tep != LOI:', "        if False:",
     "ngoai_le_chi_an_toan_co_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "len(muc) < 8 or muc not in [x.strip() for x in chu.splitlines()]", "muc not in chu",
     "chan_doi_pho", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "if not p.is_absolute() or p.suffix.lower() not in DUOI_SCRIPT:", "if False:",
     "chan_doi_pho or chan_script_khong_phai_script", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if p[0] == "chua" and (nc.doc_ngay(p[2]["ngay"], date.max) - moc).days > HAN_XET_TOI_DA:',
     '            if False:', "chan_doi_pho or chan_chua_gia_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if m and not nguon.startswith(("phien:", "hoi:")):', "    if False:",
     "trung_nguon_chuan_hoa", "test_bai_hoc.py"),
    ("nho_chung.py", 'and (not chi_nguoi_dung or m.get("nguoi_dung", True) is True)', "and True",
     "bo_dem_so_khong_lam_bang_chung_ho_so", "test_bai_hoc.py"),
    ("cong-cu/chep_nho.py", ' or (ten.startswith("bai-hoc--") and ten != f"bai-hoc--{bot.name}.json"))', " or False)",
     "chep_nho_bo_so_bot_khac", "test_bai_hoc.py"),
    # ---- việc 5, sửa theo kiểm mù 15dc51d (Neon, Helium)
    ("cong-cu/bai_hoc.py", "kiem_day_du(so, ch, ch.hom_nay, nguon=False, luat=False)  # chỉ lỗi cấu trúc",
     "kiem_day_du(so, ch, ch.hom_nay, nguon=False, luat=True)", "luat_song_khong_khoa_lenh_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'ra = {nguon_chuan(m["nguon"]) for m, _ in bai[ma].ghi if m["loai"] == "gap"}',
     'ra = {(nguon_chuan(m["nguon"]), ma) for m, _ in bai[ma].ghi if m["loai"] == "gap"}', "gop_cung_nguon_dem_mot",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if b.trang_thai.startswith("da-gop-vao"):', "        if False:", "ghi_vao_bai_da_gop",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if con_doc_duoc:\n            raise nc.LoiNho("bản kê hiện tại còn đọc được',
     '        if False:\n            raise nc.LoiNho("bản kê hiện tại còn đọc được', "khoi_tao_lai_so_tu_choi",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if thieu:\n            raise nc.LoiNho("sổ hiện tại thiếu',
     '        if False:\n            raise nc.LoiNho("sổ hiện tại thiếu', "khoi_tao_lai_so_tu_choi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if ".." in Path(duong).parts or Path(duong).is_absolute() or ":" in duong or "\\\\" in duong:', "    if False:", "chan_phep_thu_doi_pho",
     "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if not _phep_thu_chay(chu, k["ten"]):',
     '            if False:', "chan_phep_thu_doi_pho or chan_phep_thu_bo_qua or chan_may_khong_co", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            loi.append(f"{b.ma}: chưa có bảng phản xạ', '            canh.append(f"{b.ma}: chưa có bảng phản xạ',
     "chan_hook_chua_co_bang", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 're.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", s[0]) else None',
     're.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", s[0]) else date(2026, 5, 6)', "nhip_tim_hong", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '        if loi:\n            return [f"{b.ma}: cụm hook đã lệch',
     '        if False:\n            return [f"{b.ma}: cụm hook đã lệch', "hook_lech_khong_de_xuat", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'q.add_argument("--duyet", required=True, help="chủ máy duyệt',
     'q.add_argument("--duyet", required=False, help="chủ máy duyệt', "ngoai_le_can_duyet", "test_bai_hoc.py"),
    # ---- việc 5, xác nhận hẹp f2cca6c và sửa 3 điểm nhẹ
    ("cong-cu/bai_hoc.py", '        if "ngoai-le-den" in b.meta and not b.meta.get("duyet-ngoai-le"):', "        if False:",
     "thieu_nguoi_duyet_khi_dung_lai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if roi_loi:  # bản sao ghi bài an-toan ở lõi mà nay nằm ở mảng",
     "        if False:  # bản sao ghi bài an-toan ở lõi mà nay nằm ở mảng",
     "khoi_tao_lai_khong_rua_an_toan_roi_loi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "                if b.nhom != bai[ma_dich].nhom:", "                if False:",
     "khoi_tao_lai_khong_rua_gop_an_toan", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py",
     '                if b.nhom == "an-toan" and b.tep == LOI and bd is not None and bd.hieu_luc() and bd.tep != LOI:',
     "                if False:", "kiem_gop_an_toan_o_loi_ra_mang", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", "        if gop_ngoai_loi:", "        if False:",
     "khoi_tao_lai_khong_rua_gop_an_toan", "test_bai_hoc.py"),
    # ---- việc 5, Duet 3a10ff0
    ("cong-cu/bai_hoc.py", 'moc = _moc_chua(b, ch.hom_nay)',
     'moc = ch.hom_nay', "chan_chua_gia_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if (date.fromisoformat(k["ngay"]) - _moc_chua(b, hom_nay)).days > HAN_XET_TOI_DA:',
     '            if False:', "chan_chua_kiem_moc", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if any(map(bo_qua, x.decorator_list)) or any(bo_qua(d, than=True) for d in x.body):',
     'if False:', "chan_phep_thu_bo_qua", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'return any(not (isinstance(d, ast.Pass)',
     'return True or any(not (isinstance(d, ast.Pass)', "chan_phep_thu_bo_qua", "test_bai_hoc.py"),
    # ---- việc 5, C giai đoạn 1
    ("cong-cu/bai_hoc.py", '    print("chưa tắt: cần anh xác nhận, kênh xác nhận độc lập chưa có")\n    return 1',
     '    return 0', "tat_chi_de_nghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    print(f"Lý do: {ly_do}")',
     '    bai, tep, _ = so.phan_tich()\n    bai[a.ma].meta["trang-thai"] = "tat"\n    _ghi(so, tep, ch)\n    print(f"Lý do: {ly_do}")', "tat_chi_de_nghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if a.duyet is not None:',
     '    if False:', "tat_chi_de_nghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    if a.mang is not None:',
     '    _mo_de_ghi(ch)\n    if a.mang is not None:', "tat_khong_mo_de_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '    return "theo-doi" if self.tat_tay else self.meta.get("trang-thai", "theo-doi")',
     '    return self.meta.get("trang-thai", "theo-doi")', "tat_tay_khong_khoa_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'return not self.trang_thai.startswith("da-gop-vao")',
     'return not self.tat_tay and not self.trang_thai.startswith("da-gop-vao")', "tat_tay_an_toan_o_loi or tat_tay_van_tinh_han_muc", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if luat and b.tat_tay:',
     'if b.tat_tay:', "tat_tay_khong_khoa_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            loi.append(b.bao_tat_tay())',
     '            pass', "tat_tay_khong_dung_ban_ke or tat_tay_khong_khoa_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '            if b.tat_tay:\n                print(b.bao_tat_tay())',
     '            if False:\n                print(b.bao_tat_tay())', "tat_tay_khong_khoa_ghi", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if b.tat_tay and (not a.ma or b.ma == a.ma):',
     'if False:', "tat_tay_xem_thieu_ban_ke", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if b.tat_tay and vd.get("trang-thai") in (None, "theo-doi", "da-chan", "tat"):',
     'if b.tat_tay:', "tat_tay_khong_cat_gop", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'khoa = [k for k in khoa if k not in ("trang-thai", "ngay-tat", "duyet-tat")]',
     'khoa = []', "tat_tay_khong_rua_chan", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if a.lenh == "gap" and b.tat_tay:',
     'if False:', "tat_tay_gap_mo_lai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if a.lenh == "gap" and b.tat_tay:',
     'if b.tat_tay:', "tat_tay_chi_gap_moi_mo_lai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if not b.tat_tay:\n            b.meta["trang-thai"]',
     'if True:\n            b.meta["trang-thai"]', "tat_tay_chi_gap_moi_mo_lai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if nguon.tat_tay:',
     'if False:', "tat_tay_chi_gap_moi_mo_lai", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", 'if luat and b.hieu_luc():',
     'if luat and b.hieu_luc() and not b.tat_tay:', "tat_tay_chua_qua_han", "test_bai_hoc.py"),
    ("cong-cu/bai_hoc.py", '"skipUnless", "skipTest", "xfail"',
     '"skipUnless", "xfail"', "chan_phep_thu_skiptest", "test_bai_hoc.py"),
]


def ten_bi_loai(ma):
    """Tên ca thường có chữ «sai» bị `-k "not sai"` loại khỏi lượt đột biến, nên đột biến báo SỐNG giả (đã gặp ở
    việc 2). Chỉ ca cố ý sai mới được mang chữ đó: tên bắt đầu `test_sai_` hoặc id tham số `sai-co-y`."""
    return [t for t in re.findall(r"^def (test_\w+)", ma, re.M) if "sai" in t and not t.startswith("test_sai_")]


def main():
    for t in sorted({x[4] if len(x) > 4 else "test_sua_kiem_mu.py" for x in DOT_BIEN}):
        loai = ten_bi_loai((GOC / t).read_text("utf-8"))
        if loai:
            print(f"LỖI: {t}: ca thường có chữ «sai» trong tên sẽ bị bỏ khỏi lượt đột biến: {loai}")
            return 2
    tam = pathlib.Path(tempfile.mkdtemp(prefix="dot-bien-"))
    try:
        (tam / "cong-cu").mkdir()
        for p in [*GOC.glob("*.py"), *GOC.glob("cong-cu/*.py")]:
            shutil.copyfile(p, tam / p.relative_to(GOC))  # bản sao trong thư mục tạm
        song = 0
        for tep, cu, moi, k, *tep_thu in DOT_BIEN:
            dich = tam / tep
            goc = (GOC / tep).read_text("utf-8")
            if goc.count(cu) != 1:
                print(f"LỖI: đoạn gốc trong {tep} khớp {goc.count(cu)} lần (cần 1): {cu[:60]!r}")
                return 2
            dich.write_text(goc.replace(cu, moi), "utf-8")  # chỉ bản sao trong thư mục tạm
            try:
                # Hai đột biến cùng cỡ ghi trong một giây có thể dùng nhầm .pyc của nhau
                # (nguon_pr_dau_tac_tu và trich_cat_giua_tu đều bớt 57 byte). Bản sao ban đầu chỉ có .py.
                r = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                    *(tep_thu or ["test_sua_kiem_mu.py"]), "-k", f"({k}) and not sai"],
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
