# Thiết kế chung cho việc 2–5 · Ghi an toàn, chỉ thêm, nguồn kiểm được, sao lưu Drive

Bản 2 (21/12/2026), sau kiểm mù Neon + Helium. Các việc 2–5 dùng chung phần dưới; mỗi thiết kế việc chỉ trỏ
tới đây, không chép lại. Đánh số việc theo `docs/KE-HOACH.md`: 3 là gọt tệp nhớ, 5 là sổ bài học.

## Module `nho_chung.py` (một nơi, ca thử riêng)
1. **Ghi an toàn:** giữ khóa `an_toan.khoa_mot_ban(<lam_viec>/khoa/<tên>.khoa)`. Băm SHA-256 lúc đọc và băm lại
   ngay trước khi ghi; lệch thì dừng mã 1. Tệp tạm đặt CÙNG thư mục đích, `os.replace`, rồi đọc lại so băm.
   Tệp tạm xóa trong `finally`; `PermissionError` của Windows thì báo lỗi, không ghi nửa chừng.
2. **Sổ dòng chỉ thêm:** với mục chỉ thêm (Đã chốt, Đã bác, lần gặp), lưu bản kê băm từng dòng ở
   `<lam_viec>/so-dong/<tên>.json`, ghi trong cùng khóa. `kiem` so tệp hiện tại với bản kê:
   - dòng mất, hay dòng bị sửa tại chỗ, thì mã 1;
   - dòng chuyển nguyên văn sang tệp khác thì hợp lệ khi băm dòng xuất hiện ở tệp đích.
   Sửa tay ngoài công cụ cũng bị phát hiện qua bản kê.
3. **Nguồn kiểm được** (một bộ phân tích chung):
   - `phien:<khóa đầy đủ>` kèm trích đoạn ít nhất 4 từ và 16 ký tự. Tra chỉ mục việc 1 ở chế độ `mode=ro`,
     theo ĐÚNG `khoa` (bảng `tin`), so nguyên văn NFC sau chuẩn hóa khoảng trắng. Bỏ dấu chỉ dùng để tìm ứng
     viên; ứng viên lệch dấu thì báo, không nhận.
   - `hoi:<khóa đầy đủ>:<uuid bản ghi>` cho câu trả lời hộp hỏi `AskUserQuestion`. Chỉ mục việc 1 lọc loại này
     (`README.md:192`), nên đọc thẳng bản ghi trong tệp phiên gốc, chỉ đọc.
   - `<owner>/<repo>#<số>`, `<owner>/<repo>@<sha>`: chỉ kiểm mạng (`gh`) lúc ghi hay khi có cờ `--kiem-mang`.
     Kết quả lưu ở `<lam_viec>/nguon-da-xac-minh.json`. `kiem` mặc định và CI chạy ngoại tuyến.
   - `[CHỜ CHỈ MỤC]`: phiên đang chạy chưa vào chỉ mục. Hợp lệ 2 ngày, quá hạn thì `kiem` mã 1.
4. **Mã thoát:** 0 đạt, 1 vi phạm hay lỗi đọc, 2 sai đối số. Tên tệp: chữ thường không dấu `[a-z0-9-]`, không
   `..`, không ký tự cấm của Windows.

## Riêng tư (repo công khai)
`cong-cu/kiem_rieng_tu.py` mở rộng, có ca thử, cùng PR với việc đầu tiên dùng tới:
- `TEP_CAM` thêm `ho-so/`, `bai-hoc/`, `goi-nho/`, `hook-luot/`, `so-dong/`, `MEMORY*.md`, `phan-xa.json`;
- `MAU` thêm UUID dạng mã phiên;
- loại trừ tường minh `docs/mau-*.md` và `docs/mau-*.json` (chỉ chứa câu tự đặt).

## Sao lưu thư mục nhớ lên Drive (làm cùng việc 2)
Tệp nhớ bị sửa tại chỗ, không nối thêm, nên KHÔNG đưa vào nguồn của gói việc 1: phép «nguồn bị cắt hay đổi»
sẽ báo mãi. Thay vào đó, `chep_nho.py` làm như sau:
- đóng `nho-<YYYYMMDD-HHMMSS>-<sha12>.tar.zst` gồm `MEMORY.md`, `memory/` (cả `ho-so/`, `bai-hoc/`);
- tạo MỚI trên Drive bằng `an_toan.tao_moi`, chỉ khi băm nội dung khác bản gần nhất;
- không đè, không xóa, không nối junction; chạy cùng lịch với `dong-bo.py`.
Phép thử: hai lần liên tiếp không đổi thì không tạo gói thứ hai; quét mã chặn thao tác phá như việc 1.

## Ổ C và RAM
- Thư mục nhớ của bot nằm trên ổ C (sát đầy). Bản nháp, bản kê, bản `.bak` để ở `<lam_viec>` trên ổ D
  (`D:/bo-nho-chi-muc/...`, ngoài repo).
- Mọi thử dùng phiên mới chạy TUẦN TỰ, một phiên một lúc, qua `cho_may.py`.
- Đọc SQLite theo con trỏ từng dòng, không `fetchall()` toàn bảng.

## Thứ tự và phụ thuộc
- Làm theo thứ tự 2 → 5 → 3 → 4.
- Liên kết chỉ được trỏ tới tệp ĐÃ có; `kiem` liên kết đối chiếu thư mục thật.
- Trước khi có việc 5, «Lỗi đã mắc» của hồ sơ dùng dạng tạm `- [SUY RA] <lỗi> — phien:<khóa>`, đổi sang `BH-<số>`
  khi sổ có bài.
- Việc 3 gọt sau khi có `ho-so/`, `bai-hoc/` để mục lục trỏ được. Nhưng chặn phình (luật đầu vào) bật ngay.
