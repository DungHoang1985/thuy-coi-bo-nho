# Thiết kế chung cho việc 2–5 · Ghi an toàn, chỉ thêm, nguồn kiểm được, sao lưu Drive

Bản 3 (21/12/2026), sau xác nhận hẹp bản 2. Các việc 2–5 dùng chung phần dưới; mỗi thiết kế việc chỉ trỏ
tới đây, không chép lại. Đánh số việc theo `docs/KE-HOACH.md`: 3 là gọt tệp nhớ, 5 là sổ bài học.

## Module `nho_chung.py` (một nơi, ca thử riêng)
1. **Ghi an toàn:** giữ khóa `an_toan.khoa_mot_ban(<lam_viec>/khoa/<tên>.khoa)`. Băm SHA-256 lúc đọc và băm lại
   ngay trước khi ghi; lệch thì dừng mã 1. Tệp tạm đặt CÙNG thư mục đích, `os.replace`, rồi đọc lại so băm.
   Tệp tạm xóa trong `finally`; `PermissionError` của Windows thì báo lỗi, không ghi nửa chừng.
2. **Sổ dòng chỉ thêm:** công cụ gọi khai báo những dòng nào vào bản kê và chính sách từng mục:
   - `cho_phep_chuyen`: hồ sơ cấm chuyển Đã chốt, Đã bác; cho chuyển Đang chờ đã xong. Sổ bài học cho chuyển
     bài giữa các tệp.
   - Bản kê băm từng dòng lưu ở `<lam_viec>/so-dong/<tên>.json`, ghi trong cùng khóa.
   `kiem` so tệp hiện tại với bản kê:
   - dòng mất, hay dòng bị sửa tại chỗ: mã 1;
   - dòng chuyển nguyên văn: chỉ hợp lệ khi mục cho phép và băm dòng có ở tệp đích;
   - sửa tay ngoài công cụ: lộ qua bản kê;
   - tệp đã có mà bản kê thiếu hay hỏng: mã 1, không coi là rỗng. Dựng lại bằng `khoi-tao-lai --xac-nhan`, chỉ
     sau khi khôi phục từ bản sao Drive.
3. **Nguồn kiểm được** (một bộ phân tích chung):
   - `phien:<khóa đầy đủ>` kèm trích đoạn ít nhất 4 từ và 16 ký tự. Tra chỉ mục việc 1 ở chế độ `mode=ro`,
     theo ĐÚNG `khoa` (bảng `tin`), so nguyên văn NFC sau chuẩn hóa khoảng trắng.
     - Loại bằng chứng: tin có `bang_chung_nguoi` là chứng minh được. Tin phiên Orca (`entrypoint=orca`,
       `promptSource=sdk`, không có origin) ghi lời chủ máy và lời máy gửi hộ cùng một dạng, nên chỉ là «chưa rõ»
       (`nho_chung.CHUA_RO`): không trượt, luôn kèm cảnh báo. Loại này chỉ xét trên tệp phiên gốc, vì chỉ mục
       không giữ entrypoint; phiên gốc đã mất thì từ chối.
     - `loc.loi_orca` tách phần máy theo hướng ngược với bộ lọc chỉ mục: chỗ không chắc ranh giới thì bỏ. Trích
       đoạn không được nối qua phần đã gỡ. Tin còn sót dấu máy ở đầu dòng thì bỏ cả tin. Bỏ phiên worker, prompt
       lịch có trong chỉ mục, bình luận trên Item không phải của chủ máy.
     - Giới hạn: lời tác tử gửi vào phiên Orca mà không mang dấu nào thì vẫn thuộc loại «chưa rõ». Tin Telegram
       trong Orca có thể của người khác trong nhóm. Vì vậy loại này không bao giờ được coi là đã chứng minh.
     - Bỏ dấu chỉ dùng để tìm ứng viên; ứng viên lệch dấu thì báo, không nhận.
     - Phiên chưa vào chỉ mục (đang chạy): `kiem` báo cảnh báo, mã 0, trong 2 ngày kể từ `<ngày>` ghi trên
       dòng; quá 2 ngày mà vẫn chưa có thì mã 1. KHÔNG có nhãn tạm, nên không bao giờ phải sửa dòng.
   - `hoi:<khóa đầy đủ>:<uuid bản ghi>` cho câu trả lời hộp hỏi `AskUserQuestion`.
     - Chỉ mục việc 1 lọc loại này (`README.md:192`), nên đọc thẳng bản ghi trong tệp phiên gốc, chỉ đọc.
     - Khớp nguyên văn phương án đã chọn kèm tiêu đề câu hỏi; không áp ngưỡng 4 từ, vì phương án thường ngắn.
   - `<owner>/<repo>#<số>`, `<owner>/<repo>@<sha>`: chỉ kiểm mạng (`gh`) lúc ghi hay khi có cờ `--kiem-mang`.
     - Lúc đó lưu `(nguồn, trích đoạn, sha256 trích đoạn)` đã khớp vào `<lam_viec>/nguon-da-xac-minh.json`.
     - `kiem` mặc định và CI chạy ngoại tuyến, đối chiếu trích đoạn trên dòng với băm đã lưu.
   - `<ngày>` trên dòng phải là ngày hợp lệ, không sau ngày hiện tại theo `chung.VN`.
4. **Mã thoát:** 0 đạt, 1 vi phạm hay lỗi đọc, 2 sai đối số. Tên tệp: chữ thường không dấu `[a-z0-9-]`, không
   `..`, không ký tự cấm của Windows.

## Riêng tư (repo công khai)
`cong-cu/kiem_rieng_tu.py` mở rộng, có ca thử, cùng PR với việc đầu tiên dùng tới:
- `TEP_CAM` thêm `ho-so/`, `bai-hoc/`, `goi-nho/`, `hook-luot/`, `hook-thong-ke/`, `so-dong/`, `sao-luu/`,
  `khoa/`, `MEMORY*.md`, `phan-xa.json`, `nguon-da-xac-minh.json`, `anh-xa-kho.json`;
- `MAU` thêm UUID dạng mã phiên. UUID giả trong phép thử dùng tiền tố cố định `00000000-0000-4000-8000-` và được
  loại trừ; có ca thử cho cả hai phía;
- loại trừ tường minh `docs/mau-*.md` và `docs/mau-*.json` (chỉ chứa câu tự đặt).

## Sao lưu thư mục nhớ lên Drive (làm cùng việc 2)
Tệp nhớ bị sửa tại chỗ, không nối thêm, nên KHÔNG đưa vào nguồn của gói việc 1: phép «nguồn bị cắt hay đổi»
sẽ báo mãi. Thay vào đó, `chep_nho.py` làm như sau:
- thư mục đích riêng `<drive>/nho/`, tách khỏi `<drive>/goi/` (báo động `tep_la` của việc 1 chỉ quét `goi/`,
  `goi.py:550-553`);
- đóng `nho-<YYYYMMDD-HHMMSS>-<sha12>.tar.zst` gồm `MEMORY.md`, `memory/` (cả `ho-so/`, `bai-hoc/`), `so-dong/`,
  `phan-xa.json`;
- băm nội dung tất định: SHA-256 của danh sách `(đường tương đối, sha256 tệp)` đã sắp xếp, không phụ thuộc
  mtime hay đầu tar. Băm gần nhất lưu ở `<lam_viec>/chep-nho.json`. Chỉ tạo gói khi băm khác;
- tạo MỚI bằng `an_toan.tao_moi` với `NhatKyTam`, kiểm chỗ trống Drive, giữ khóa `khoa_mot_ban` như việc 1;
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
