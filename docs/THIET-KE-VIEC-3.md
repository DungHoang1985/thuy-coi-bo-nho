# Thiết kế việc 3 · Gọt tệp nhớ chính thành mục lục dưới 25.000 byte

Bản 2 (21/12/2026), sau kiểm mù. Chưa viết mã. Tệp nhớ chính của bot (`~/.orca/bots/<bot>/MEMORY.md`) chỉ ĐỌC
cho tới bước thay có duyệt. Phần chung ở `docs/THIET-KE-CHUNG-2-5.md`.

Số đo 21/12: 32.029 byte, 76 dòng không rỗng, 73 gạch đầu dòng, 44 dòng dài hơn 400 byte, 0 liên kết. Tệp tăng
27 KB → 32 KB trong một ngày.

## Mục tiêu và phạm vi
- Tệp nhớ chính thành MỤC LỤC: `len(bytes UTF-8 như lưu trên đĩa) <= 25000`, đích `<= 20000`, không quá 200 dòng.
- Phạm vi việc này: chỉ TÁCH và CHUYỂN NGUYÊN VĂN, không sửa nội dung ý.
- Hợp nhất hay dọn ý cũ là đề xuất riêng về sau, có duyệt từng cặp.

## Tệp đụng tới
- Chỉ đọc: `MEMORY.md`, `memory/` thật.
- Nháp ngoài repo, trên ổ D: `<lam_viec>/goi-nho/` (`D:/bo-nho-chi-muc/goi-nho/`):
  - `MEMORY.nhap.md`, tệp chủ đề nháp;
  - bảng ánh xạ `anh-xa.json`;
  - bản chụp `MEMORY.goc.md` kèm băm.
- Repo: `cong-cu/goi_nho.py`, phép thử với câu tự đặt.

## Quy trình
1. `tach`: chụp `MEMORY.md` kèm SHA-256. Mỗi dòng không rỗng (tiêu đề, đoạn, gạch đầu dòng mọi cấp, bảng) có
   một mã. Phần dư chưa có mã phải rỗng.
2. Bảng ánh xạ, mỗi mã một bản ghi `{ma, che_do: giu|chuyen, dich, neo}`:
   - `giu`: dòng ở nguyên văn trong mục lục;
   - `chuyen`: dòng chép NGUYÊN VĂN, nguyên khối, sang tệp chủ đề `dich`. Mục lục có dòng trỏ
     `- [<tên>](memory/<tệp>.md) — <câu móc khi nào cần>`.
   - Không có chế độ «gộp» ở việc này.
3. `kiem --goc <thư mục>` giải liên kết tương đối từ gốc tham số: thử với `goi-nho/`, lắp với thư mục bot.
4. Thay bản thật, chỉ sau khi duyệt, do Thủy Còi hay chủ máy làm, bằng `goi_nho.py lap`:
   - so SHA-256 `MEMORY.md` hiện hành với bản chụp lúc `tach`. Lệch thì DỪNG, liệt kê dòng mới để đưa vào lượt
     sau; không ghi đè;
   - sao lưu bản cũ sang `<lam_viec>/sao-luu/MEMORY-<thời điểm>.md` (tạo độc quyền), rồi ghi an toàn;
   - tệp chủ đề mới chỉ được tạo mới: tên trùng tệp đã có trong `memory/` thì `kiem` trượt.

## Bất biến
1. MỌI dòng không rỗng của bản gốc xuất hiện NGUYÊN VĂN (chuẩn hóa khoảng trắng) đúng một lần: trong mục lục,
   hoặc trong tệp chủ đề được mục lục trỏ tới. Nhờ vậy giữ được cả phủ định, ngoại lệ, con số, đường dẫn,
   không cần đếm từ.
2. Cỡ `<= 25000` byte và `<= 200` dòng. Mỗi tệp chủ đề `<= 15000` byte, có tiêu đề mục.
3. Liên kết đúng cú pháp trên và tồn tại. Tên tệp chủ đề mới không trùng tên đã có.
4. Bước `lap` không ghi khi băm bản hiện hành lệch bản chụp.

## Chống phình lại
- Luật đầu vào (ghi vào chính mục lục và hướng dẫn bot): điều mới vào tệp chủ đề, hồ sơ hay sổ bài học;
  `MEMORY.md` chỉ thêm một dòng trỏ, không quá 300 byte.
- `goi_nho.py co` chạy cùng lịch với `dong-bo.py` (hằng ngày, không chờ rà soát tuần): báo ở 22.000 byte, mã 1
  ở 25.000 byte.

## Mô hình đe dọa
- Trong phạm vi:
  - chép thiếu hay diễn đạt lại một dòng; chọn chuyển mà câu móc không gợi đúng lúc;
  - bot ghi thêm vào `MEMORY.md` trong lúc gọt; ghi đè bản cũ;
  - tệp chủ đề trùng tên; tệp phình lại; bộ nạp cắt phần đuôi của tệp quá dài.
- Ngoài phạm vi: nội dung ý sai từ trước.

## Phép thử (ca cố ý sai phải trượt, đưa vào bước đột biến CI)
- Ca sai về bản gốc và cỡ:
  - bỏ một dòng; sửa một chữ («không» → «có»); chép một dòng hai lần;
  - bỏ sót tiêu đề hay dòng thụt lề;
  - 25.001 byte, hay 201 dòng.
- Ca sai về liên kết và tệp: liên kết hỏng; tệp chủ đề trùng tên đã có; tệp chủ đề quá cỡ.
- Ca sai về `lap`: `MEMORY.md` đổi sau `tach` mà vẫn ghi.
- Thử dùng 20 câu:
  - Đáp án chuẩn lấy từ TOÀN VĂN bản gốc 32 KB, không cắt.
  - Bên soát đặt câu, không phải bên gọt, chia nhóm: ít nhất 4 câu về quy tắc lõi giữ tại chỗ; ít nhất 4 câu về
    ý nằm sau mốc 25.000 byte của bản gốc; ít nhất 10 câu về ý đã chuyển sang tệp chủ đề (kiểm câu móc);
    2 câu ngoài bộ nhớ.
  - Chạy trong thư mục thử cô lập `goi-nho/thu-<ban>/`: bản sao thư mục bot, một bản cũ, một bản mới. Các phiên
    chạy tuần tự, một lúc một phiên, qua `cho_may.py`; không đụng bộ nhớ thật.
  - Người chấm đánh đạt/trượt từng câu (sai, thiếu ngoại lệ, thiếu đường dẫn, bịa đều là trượt).
  - Đạt khi bản mới không trượt câu nào mà bản cũ đạt.

## Không làm
- Không viết lại, không gộp, không «làm gọn» câu nào; không xóa tệp nào trong `memory/`.
- Không tự thay bản thật; không dùng AI chấm phủ; không đưa nội dung tệp nhớ vào repo.
