# Xử lý kiểm mù mã việc 2 (PR #3, soát tại `716ad05`)

Neon 8 điểm (2 NẶNG, 4 VỪA, 2 NHẸ), Helium 9 điểm (0 NẶNG, 4 VỪA, 5 NHẸ): 17 điểm, gộp trùng còn 11 nhóm.
Kết quả: sửa 16 điểm và ý 5c của Helium NHẸ 5; bác ý 5a, 5b của điểm đó (nhóm 11), có dẫn chứng. Mỗi chỗ sửa có ca cố ý sai trong `test_ho_so.py`; đột biến
tương ứng ở `cong-cu/dot_bien.py` (mục «sửa theo kiểm mù 716ad05»).

## Lỗi lặp (cùng loại với phản biện Opus trên `0d14bee`) và cách chặn bằng máy

| Loại | Lần trước | Lần này | Gốc chung | Chặn |
|---|---|---|---|---|
| Đường dựng lại bản kê nhận nội dung chưa kiểm | Opus NẶNG (`khoi-tao-lai` rửa dòng bị xóa) | Neon NẶNG 1, 2; Helium VỪA 1 | Bản kê được ghi ra mà không qua đủ phép kiểm của `kiem`; lệnh ghi dựng bản kê mới từ đầu nên rơi trường | `khoi-tao-lai` gán bản kê dựng lại vào hồ sơ rồi chạy `kiem_day_du` (định dạng, lưu trữ, nguồn) trước khi ghi; `_ghi` chép mọi trường của bản kê cũ, chỉ thay `dong`. Phép thử bất biến «dựng lại thành công thì `kiem` đạt và còn báo» qua 4 kiểu dòng xấu |
| Một đường ghi quên kiểm tách khỏi Drive | Opus NHẸ (`ho_so` không gọi `kiem_tach_roi`) | Neon VỪA 2 (`kiem --kiem-mang` ghi bộ đệm) | Kiểm đặt ở từng lệnh gọi, không ở cửa ghi | `nho_chung.ngoai_drive` chạy ở đầu `ghi_an_toan` và `giu_khoa` (mọi ghi và mọi tệp khóa của việc 2–5 đều qua đây); `Chung` kiểm cho mọi lệnh |
| Lấy mã dòng bằng `split(" ")[1]` rời rạc | (mới, 2 chỗ trong lượt này) | Neon NẶNG 2b, NHẸ 1 | Mỗi chỗ tự tách chuỗi | Một hàm `ho_so.ma_dong`; phép thử quét mã `test_quet_tach_ma_roi` trượt nếu còn `.split(" ")[1]` |

## Bảng điểm

| # | Điểm (nguồn, mức) | Xử lý | Chỗ sửa · Ca thử |
|---|---|---|---|
| 1 | `_ghi` làm rơi `khoi_tao_lai`, `kiem` thôi báo dựng lại (Neon NẶNG) | Sửa: giữ mọi trường bản kê | `ho_so._ghi` · `test_khoi_tao_lai_con_bao_sau_lan_ghi_ke` |
| 2 | `khoi-tao-lai` không kiểm định dạng, nguồn dòng mới; dòng lạ ở lưu trữ thành `dau`; `IndexError`; bản kê trong gói không kiểm cấu trúc, có `dang_ghi` (Neon NẶNG; Helium VỪA) | Sửa: kiểm đủ trước khi ghi; `nho_chung.doc_ban_ke` dùng chung cho bản kê đang dùng và bản trong gói; gói chụp giữa lượt ghi bị từ chối | `lenh_khoi_tao_lai`, `_ban_ke_trong_goi` · `test_khoi_tao_lai_kiem_du` (4 kiểu), `test_khoi_tao_lai_ban_sao_hong` (2 kiểu), `test_khoi_tao_lai_ban_ke_con_tot` |
| 3 | Đã bác nguồn PR/commit không kiểm tồn tại (Neon VỪA; Helium NHẸ 5c) | Sửa: `ton_tai_mang` lúc ghi và khi `--kiem-mang`; ngoại tuyến so bộ đệm | `kiem_nguon_khac` · `test_bac_nguon_pr_co_that`, `test_bac_nguon_mang_khong_co` |
| 4 | `kiem --kiem-mang` ghi bộ đệm khi thư mục làm việc trong Drive; `ghi_an_toan` không tự kiểm (Neon VỪA) | Sửa tại cửa ghi (bảng lỗi lặp) | `ngoai_drive` · `test_ghi_an_toan_tu_choi_drive`, `test_kiem_mang_lam_viec_trong_drive` |
| 5 | `ZstdError` không bị bắt khi đọc phiên `.zst` (Neon VỪA); `kiem_hoi` đọc thô tệp `.zst` (Helium VỪA) | Sửa gốc chung: một bộ đọc (`chi_muc._mo_dong`, giải nén theo luồng) và một bộ lỗi (`_loi_doc_phien`) cho cả hai đường | `_loi_tu_phien`, `kiem_hoi` · `test_phien_zst_hong_ma_1`, `test_hoi_phien_zst` |
| 6 | `chep_nho`: lstat trước khi lọc `.ghi-tam` (đua xóa); tar tạm theo PID không dọn; tự tạo gốc Drive giả; bỏ kết quả `don()` (Neon VỪA; Helium NHẸ 1) | Sửa: lọc tên trước, bỏ qua tệp biến mất; tên `uuid`, dọn `nho-*.tar.zst` sót dưới khóa; Drive vắng thì mã 1; nối lỗi, cảnh báo của `don()` | `chep_nho.chep`, `_gom_cay` · `test_chep_nho_don_goi_cuc_bo_sot`, `test_chep_nho_drive_vang`, `test_chep_nho_tep_tam_bien_mat` |
| 7 | `chep_nho` không giữ khóa từng hồ sơ: gói có thể ghép tệp cũ với bản kê mới (Helium VỪA) | Sửa: giữ khóa mọi hồ sơ của bot (không chờ, bận thì mã 1, lượt sau chép) trong lúc chụp | `_ten_ho_so`, `chep` · `test_chep_nho_cho_khoa_ho_so` |
| 8 | `chep_nho` giữ cả cây nhớ và cả gói trong RAM (Neon NHẸ; Helium VỪA) | Sửa: `gom` chỉ giữ (đường, sha256, cỡ), băm theo khối; tar thêm theo luồng từ đĩa, băm trên đường đi; kiểm lại gói theo luồng. Tệp đổi trong lúc đóng gói thì bỏ gói, mã 1 | `gom`, `_dong_goi` · `test_chep_nho_tep_doi_luc_dong_goi`, `test_chep_nho_khong_giu_noi_dung` |
| 9 | `xem` văng `IndexError` với dòng một từ (Neon NHẸ) | Sửa gốc (bảng lỗi lặp) | `ma_dong` · `test_xem_dong_mot_tu`, `test_quet_tach_ma_roi` |
| 10 | `tarfile.open(goi)` thiếu `duong_dai` (Helium NHẸ 2); `DAU_TAC_TU` khớp chuỗi con «orca orchestration» (Helium NHẸ 3); bộ đệm xác minh ghi trước khi `_ghi` xong (Helium NHẸ 4) | Sửa: `duong_dai`; dấu tác tử neo theo dòng chữ ký (`Co-Authored-By:`, `Claude-Session:`, `[DUET` đầu dòng, «Generated with Claude Code», 🤖); nguồn đã xác minh gom vào `ch.cho_luu`, chỉ lưu sau khi ghi xong (hay cuối `kiem`) | `_ban_ke_trong_goi`, `DAU_TAC_TU`, `_ghi`, `lenh_kiem` · `test_nguon_pr_nhac_ten_lenh`, `test_bo_dem_khong_mo_coi` |
| 11 | Tên bot từ chối chữ hoa, `_` (Helium NHẸ 5a); `them-loi` thiếu `--ngay` nên không có ân hạn (Helium NHẸ 5b) | BÁC 5a: đã đo tên thư mục bot thật trên máy (21/12): `khi-con`, `thuy-coi`, `thuy-coi-2`, đều hợp quy tắc tên chung (`THIET-KE-CHUNG-2-5.md` mục 4). BÁC 5b: dạng tạm của «Lỗi đã mắc» do thiết kế chốt không có ngày (`THIET-KE-CHUNG-2-5.md` «Thứ tự và phụ thuộc»: `- [SUY RA] <lỗi> — phien:<khóa>`); lúc ghi phiên phải thấy được (không có ân hạn ở lệnh ghi nào), nên không cần ân hạn | — |

## Xác nhận hẹp `1c04748` (Neon DUYỆT, Helium DUYỆT, chấp nhận bác 5a, 5b): sửa nốt các NHẸ

| # | Điểm (nguồn) | Xử lý | Chỗ sửa · Ca thử |
|---|---|---|---|
| 12 | Đọc lại gói không so `MANIFEST.json`, không chặn trùng tên mục (Neon); chưa `with extractfile`, chưa `json.loads` lại manifest (Helium) | Sửa: `_kiem_goi` tách riêng; `MANIFEST.json` vào `can` theo băm byte vừa ghi; mục không phải tệp hay trùng tên thì lỗi; `with tar.extractfile`; `json.loads` so lại manifest (lớp thứ hai, byte đã so băm nên không có đột biến riêng) | `_kiem_goi` · `test_kiem_goi_bat_goi_hong` (trùng tên, manifest khác, manifest hỏng), `test_kiem_goi_dung` |
| 13 | Tệp `.md` lạ trong `ho-so/` (README.md, chữ hoa, `_`) làm `chep_nho` thoát mã 2 (Neon, Helium) | Sửa: chỉ khóa tên đúng dạng `<du-an>--<viec>`, tệp lạ thì cảnh báo và vẫn chép | `_ten_ho_so`, `_ten_hop_le` · `test_chep_nho_tep_la_trong_ho_so` (3 tên) |
| 14 | Hồ sơ tạo sau lúc lấy khóa không được khóa khi chụp (Helium) | Sửa: liệt kê lại sau `gom()`, có hồ sơ mới thì mã 1, lượt sau chép | `chep` · `test_chep_nho_ho_so_moi_trong_luc_chup` |
| 15 | Giữ khóa hồ sơ suốt lúc tải lên Drive (Helium) | Sửa: nhả khóa từng hồ sơ ngay sau khi đóng gói cục bộ; lúc tải chỉ giữ `chep-nho` | `chep` · `test_chep_nho_nha_khoa_ho_so_khi_tai_len` |
