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
   - `phien:<khóa đầy đủ>` kèm trích đoạn ít nhất 4 từ và 16 ký tự. Mối nguy cần chặn: tác tử bịa hay ghép câu rồi
     ghi là lời chủ máy. Luật: trích đoạn phải có nguyên văn, liền mạch trong chữ THÔ của một bản ghi vai người dùng
     ở ĐÚNG phiên, trước mọi bước lọc; chỉ chuẩn hóa khoảng trắng và NFC.
     - Luôn đọc tệp phiên gốc. Chỉ mục đã lọc và nối chữ nên không dùng để kết luận. Mỗi khối chữ của tin đứng riêng.
     - Khớp thì LUÔN là «chưa rõ người gõ», ở mọi loại phiên, kể cả Claude Desktop có `origin=human`: trường đó chỉ nói
       ai gửi tin, không nói ai viết câu (tin có thể chứa đoạn dán). Không trượt, nhưng luôn kèm cảnh báo và nhãn riêng.
     - Chỉ bỏ bản ghi khi trường cấu trúc nói rõ là máy (`promptSource=system`, task-notification, phiên con, meta, bản
       tóm tắt, kết quả công cụ, lượt hẹn giờ). Không dò theo chữ và không tách lời người với lời máy trong một tin.
     - **Giới hạn chấp nhận, không phải lỗi:** câu khớp có thể là lời máy (thư tác tử, lịch, hook, lời giao worker) hay
       đoạn dán. Người đọc phải mở phiên khi cần chắc.
     - Lệch dấu hay không liền mạch thì báo, không nhận.
     - Không còn tệp gốc: «không kiểm lại được», cảnh báo trong 2 ngày kể từ `<ngày>` trên dòng, quá hạn thì mã 1;
       lúc ghi thì từ chối ngay.
     - Tệp phiên có trường sai kiểu: mã 1, nêu khóa, số dòng và tên trường, không in nội dung; các hồ sơ sau vẫn được
       kiểm.
     - **Nợ (22/12/2026, chỉ gây từ chối oan hoặc rất hiếm):**
       - nửa UTF-16 lẻ trong tệp phiên bị thay bằng U+FFFD trước khi so, nên trích đoạn chứa đúng ký tự đó được nhận;
       - tin vừa có kết quả công cụ (`toolUseResult`) vừa có khối chữ của người dùng bị bỏ cả tin;
       - khóa phiên chỉ nhận ký tự ASCII, nên thư mục dự án có dấu bị từ chối.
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
