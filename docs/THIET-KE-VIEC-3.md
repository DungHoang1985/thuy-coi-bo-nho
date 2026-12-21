# Thiết kế việc 3 · Gọt tệp nhớ chính thành mục lục dưới 25.000 byte

Bản 3 (21/12/2026), đã duyệt. Xem lệnh ở [README](../README.md). Tệp nhớ chính của bot (`~/.orca/bots/<bot>/MEMORY.md`) chỉ ĐỌC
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
   một mã. Phần dư chưa có mã phải rỗng. Kế hoạch chuyển dòng phải chứa đúng SHA-256 của tệp tại lúc tách.
2. Bảng ánh xạ, mỗi mã một bản ghi `{ma, che_do: giu|chuyen, dich, neo}`:
   - `giu`: dòng ở nguyên văn trong mục lục;
   - `chuyen`: dòng chép NGUYÊN VĂN, nguyên khối, sang tệp chủ đề `dich`. Mục lục có dòng trỏ
     `- [<tên>](memory/<tệp>.md) — <câu móc khi nào cần>`.
   - Không có chế độ «gộp» ở việc này.
3. `kiem --that <thư mục bot> [--nhap <goi-nho>]`:
   - liên kết giải ở `--nhap` trước (tệp chủ đề mới), rồi ở `--that` (tệp đã có như `ho-so/`, `bai-hoc/loi.md`);
   - tên tệp mới trong `--nhap` không được trùng tên trong `--that`;
   - sau `lap` chỉ kiểm `--that`.
4. Thay bản thật, chỉ sau khi duyệt, do Thủy Còi hay chủ máy làm, bằng `goi_nho.py lap`:
   - so SHA-256 `MEMORY.md` hiện hành với bản chụp lúc `tach`. Lệch thì DỪNG, liệt kê dòng mới để đưa vào lượt
     sau; không ghi đè;
   - khi áp thật cần `--bot <tên> --xac-nhan`, đúng thư mục bot và có sẵn lõi bài học;
   - sao lưu bản cũ sang `<lam_viec>/sao-luu/MEMORY-<thời điểm>.md` và tạo các chủ đề, đều tạo độc quyền.
     Tên trùng tệp đã có trong `memory/` thì `kiem` trượt;
   - bỏ từng dòng chuyển bằng `orca bot memory forget --bot <tên> --fact <nguyên dòng>`. Sau từng lượt,
     đọc lại và dừng nếu phần còn lại khác dự kiến. Chỉ sau đó mới ghi an toàn mục lục và kiểm lại.
     Cờ `--mo-phong` chỉ dùng trên bản sao ngoài thư mục bot, dùng hàm giả thay cho Orca.

## Bất biến
1. Bảo toàn theo BỘI SỐ. Mỗi dòng không rỗng của bản gốc (chuẩn hóa khoảng trắng) có số lần xuất hiện ở bản mới
   (mục lục cộng các tệp chủ đề được trỏ tới) BẰNG số lần ở bản gốc. Dòng lặp hợp lệ như `---` không trượt
   giả; chép thừa một lần thì trượt.
   - Mỗi mã `chuyen` phải nằm đúng tệp `dich` khai trong `anh-xa.json`.
   - Dòng mới chỉ được thuộc danh sách mẫu cho phép: dòng trỏ `- [<tên>](memory/<tệp>.md) — …`, tiêu đề `#` của
     tệp chủ đề mới, và các dòng luật cố định (luật đầu vào, chỉ dẫn đọc `memory/bai-hoc/loi.md`) liệt kê
     nguyên văn trong `goi_nho.py`.
   - Nhờ vậy giữ được cả phủ định, ngoại lệ, con số, đường dẫn mà không cần đếm từ.
2. Cỡ `<= 25000` byte và `<= 200` dòng. Mỗi tệp chủ đề `<= 15000` byte, có tiêu đề mục.
3. Liên kết đúng cú pháp trên và tồn tại. Tên tệp chủ đề mới không trùng tên đã có.
4. Bước `lap` không ghi khi băm bản hiện hành lệch bản chụp.

## Chống phình lại
- Luật đầu vào (ghi vào chính mục lục và hướng dẫn bot): điều mới vào tệp chủ đề, hồ sơ hay sổ bài học;
  `MEMORY.md` chỉ thêm một dòng trỏ, không quá 300 byte.
- `goi_nho.py co` chạy hằng ngày, là bước ĐỘC LẬP sau `dong-bo.py` và `chep_nho.py`, không nối bằng điều kiện
  lỗi, nên không chặn sao lưu. Báo ở 22.000 byte, mã 1 ở 25.000 byte.

## Mô hình đe dọa
- Trong phạm vi:
  - chép thiếu hay diễn đạt lại một dòng; chọn chuyển mà câu móc không gợi đúng lúc;
  - bot ghi thêm vào `MEMORY.md` trong lúc gọt; ghi đè bản cũ;
  - tệp chủ đề trùng tên; tệp phình lại; bộ nạp cắt phần đuôi của tệp quá dài.
- Ngoài phạm vi: nội dung ý sai từ trước.

## Phép thử (ca cố ý sai phải trượt, đưa vào bước đột biến CI)
- Ca sai về bản gốc và cỡ:
  - bỏ một dòng; sửa một chữ («không» → «có»); chép một dòng hai lần; dòng `chuyen` nằm sai tệp `dich`;
  - thêm dòng mới ngoài danh sách mẫu. Đối chứng: bản gốc có `---` hai lần thì đạt;
  - bỏ sót tiêu đề hay dòng thụt lề;
  - 25.001 byte, hay 201 dòng.
- Ca sai về liên kết và tệp: liên kết hỏng; tệp chủ đề trùng tên đã có; tệp chủ đề quá cỡ.
- Ca sai về `lap`: `MEMORY.md` đổi sau `tach` mà vẫn ghi.
- Thử dùng 20 câu:
  - Đáp án chuẩn lấy từ TOÀN VĂN bản gốc hiện hành, không cắt.
  - Theo quy trình chốt ngày 21/12, lập đề và đáp án trước khi gọt. Hai phiên mới độc lập trả lời,
    mỗi phiên chỉ đọc đề và một bản. Chấm từ khóa bằng script và chuyển bảng lệch cho bên soát xác nhận.
    Chia nhóm gồm ít nhất 4 câu về quy tắc lõi giữ tại chỗ, ít nhất 4 câu về
    ý nằm sau mốc 25.000 byte của bản gốc; ít nhất 10 câu về ý đã chuyển sang tệp chủ đề (kiểm câu móc);
    2 câu ngoài bộ nhớ.
  - Chạy trong thư mục thử cô lập `goi-nho/thu-<ban>/`: bản sao thư mục bot, một bản cũ, một bản mới. Các phiên
    chạy tuần tự, một lúc một phiên, qua `cho_may.py`; không đụng bộ nhớ thật.
  - Người chấm đánh đạt/trượt từng câu (sai, thiếu ngoại lệ, thiếu đường dẫn, bịa đều là trượt).
  - Đạt khi đủ cả hai điều kiện:
    - ngưỡng tuyệt đối trên đáp án chuẩn: tổng ít nhất 18/20; nhóm quy tắc lõi 100%; nhóm sau mốc 25.000 byte
      ít nhất 3/4; nhóm ý đã chuyển ít nhất 9/10;
    - bản mới không trượt câu nào mà bản cũ đạt.

## Không làm
- Không viết lại, không gộp, không «làm gọn» câu nào; không xóa tệp nào trong `memory/`.
- Không tự thay bản thật; không dùng AI chấm phủ; không đưa nội dung tệp nhớ vào repo.
