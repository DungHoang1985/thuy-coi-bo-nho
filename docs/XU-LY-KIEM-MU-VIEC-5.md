# Xử lý kiểm mù mã việc 5 (PR #5, soát tại `15dc51d`)

Neon 6 điểm (1 NẶNG, 3 VỪA, 2 NHẸ), Helium 8 điểm (4 VỪA, 4 NHẸ): 14 điểm, gộp trùng còn 10 nhóm. Sửa cả 14, không
bác. Cả hai bên kết luận phần đụng việc 2 (`nho_chung.py`, `ho_so.py`, `chep_nho.py`) không lùi. Mỗi chỗ sửa có ca cố
ý sai trong `test_bai_hoc.py`; đột biến ở `cong-cu/dot_bien.py` mục «sửa theo kiểm mù 15dc51d».

## Lỗi lặp và cách chặn bằng máy

| Loại | Lần trước | Lần này | Gốc chung | Chặn |
|---|---|---|---|---|
| Luật sống khóa chết lệnh ghi | Phản biện `7afeb56` (lõi đầy chặn cả `chuyen`, `gop`; vá bằng lọc chuỗi) | Neon NẶNG (ngoại lệ quá hạn, `chan chua`, bài đã tắt), Neon NHẸ 2 (lọc chuỗi `": chan "` lệch) | Phép kiểm trước lệnh ghi lấy cả lỗi luật sống, rồi lọc bớt theo chuỗi; luật sống áp cả cho bài đã tắt hay đã gộp | `kiem_day_du` tách hai nhóm: CẤU TRÚC (bản kê, định dạng, vòng đời sửa tay, vòng gộp, an-toan rời lõi) chặn lệnh ghi; LUẬT SỐNG chỉ chạy khi `kiem`, chỉ cho bài đang hiệu lực. Bỏ lọc theo chuỗi. Phép thử bất biến `test_luat_song_khong_khoa_lenh_ghi`: với mọi loại vi phạm luật sống, `kiem` mã 1 nhưng lệnh ghi vẫn chạy (và `ngoai-le` gia hạn được) |
| Lớp kiểm trùng làm đột biến không bám | Việc 2 (`_kiem_goi` so JSON sau khi đã so băm) | Lớp `resolve()` dưới lớp cấm `..` ở `_noi_dung_kho` | Hai lớp kiểm cùng một điều | Giữ một lớp có ca thử và đột biến (cấm `..`, đường tuyệt đối, `:`, `\`) |

## Bảng điểm

| # | Điểm (nguồn, mức) | Xử lý | Chỗ sửa · Ca thử |
|---|---|---|---|
| 1 | Khóa chết vòng đời: ngoại lệ quá hạn chặn mọi lệnh ghi; tắt bài hook/mem rồi gỡ cơ chế làm `kiem` trượt mãi; `tat`/`gop` bài `chan chua` phá `kiem` (Neon NẶNG) | Sửa gốc (bảng lỗi lặp). `tat`, `gop` xóa ngoại lệ lõi của bài rời lõi | `kiem_day_du`, `_mo_de_ghi`, `lenh_tat`, `lenh_gop` · `test_luat_song_khong_khoa_lenh_ghi` (4 loại), `test_bai_da_tat_khong_bi_kiem_song` (4 loại) |
| 2 | Lọc lỗi `chan` theo chuỗi con lệch thông điệp (Neon NHẸ) | Sửa cùng gốc nhóm 1: bỏ lọc chuỗi, phân nhóm theo cờ `luat` | `_mo_de_ghi` · như nhóm 1 |
| 3 | Đếm lặp trùng khi gộp hai bài cùng nguồn; ghi được vào bài đã gộp (Neon VỪA; Helium VỪA) | Sửa: đếm số NGUỒN chuẩn hóa khác nhau trên cả nhóm gộp; từ chối `gap`/`bat` vào bài `da-gop-vao` (vẫn cho ghi vào bài `tat` để giữ cảnh báo gặp lại) | `dem_gap`, `_nguon_gap`, `lenh_ghi` · `test_gop_cung_nguon_dem_mot`, `test_ghi_vao_bai_da_gop` |
| 4 | Thiếu `khoi-tao-lai` cho sổ (Neon VỪA) | Sửa: như hồ sơ, chỉ khi bản kê thiếu hay hỏng, từ bản kê trong gói (`ho_so._ban_ke_trong_goi`, từ chối gói chụp giữa lượt ghi), mọi dòng bài/gap/bat của bản sao phải còn, bản kê dựng lại qua ĐỦ phép kiểm, lịch sử dựng lại báo mãi | `lenh_khoi_tao_lai` · `test_khoi_tao_lai_so`, `test_khoi_tao_lai_so_tu_choi` (bản kê còn tốt, mất gap) |
| 5 | `chan phep-thu/ci` đọc được tệp ngoài kho (`..`, đường tuyệt đối); mẫu `def` khớp dòng chú thích, không nhận `async def`; API trả rỗng với tệp lớn (Neon VỪA; Helium VỪA ×2) | Sửa: đường trong kho phải tương đối, không `..`/`:`/`\`; mẫu neo đầu dòng `^\s*(async\s+)?def\s+<tên>\s*\(`; API không trả nội dung base64 thì coi là không kiểm được (lỗi) | `_noi_dung_kho`, `kiem_chan` · `test_chan_phep_thu_doi_pho` (2 kiểu), `test_chan_phep_thu_async` |
| 6 | `chan may hook` đạt khi chưa có bảng phản xạ (Helium VỪA) | Sửa: chưa có `phan-xa.json` thì `chan hook` chưa trỏ cơ chế có thật: lỗi (dùng `chua` tới khi việc 4 có bảng) | `kiem_chan` · `test_chan_hook_chua_co_bang` |
| 7 | `_ngay_tep` lấy ngày sửa tệp khi tệp hỏng (nhịp tim hỏng trông như còn mới), có thể văng `OSError` (Neon NHẸ; Helium NHẸ) | Sửa: rỗng, sai dạng, lỗi đọc thì `None` (báo cơ chế có thể hỏng), không đoán theo ngày sửa | `_ngay_tep` · `test_nhip_tim_hong` |
| 8 | Hạn xét sai lịch văng traceback (Helium NHẸ) | Sửa: `nc.doc_ngay` (mã 2) | `lenh_chan` · `test_chua_ngay_khong_co_that` |
| 9 | Luật 30 ngày nhánh hook vẫn đề xuất tắt khi cụm đã lệch (Helium NHẸ) | Sửa: kiểm `kiem_chan` trước, lệch thì báo, không đề xuất | `de_xuat_30_ngay` · `test_hook_lech_khong_de_xuat` |
| 10 | `ngoai-le` không lưu người duyệt (Helium NHẸ) | Sửa: `--duyet` bắt buộc, trường `duyet-ngoai-le` thuộc vòng đời (sửa tay bị bắt) | `lenh_ngoai_le` · `test_ngoai_le_can_duyet` |
