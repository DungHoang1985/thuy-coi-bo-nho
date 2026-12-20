# Thiết kế việc 3 · Gọt tệp nhớ chính thành mục lục dưới 25 KB

Bản 21/12/2026, chờ soát. Chưa viết mã. Tệp nhớ chính của bot (`~/.orca/bots/<bot>/MEMORY.md`) chỉ ĐỌC trong
lượt thiết kế. Số đo 21/12: 32.029 byte, 76 dòng, 73 gạch đầu dòng, 44 dòng dài hơn 400 byte, 0 liên kết
tới tệp chi tiết. Tệp tăng từ 27 KB (20/12) lên 32 KB trong một ngày.

## Mục tiêu
Tệp nhớ chính thành MỤC LỤC: dưới 25 KB (đích 20 KB để chừa chỗ), không quá 200 dòng. Mỗi dòng: tên ngắn ·
một câu móc gợi lúc nào cần · trỏ tệp chi tiết trong `memory/`. Quy tắc lõi ngắn giữ nguyên văn tại chỗ.
Không mất ý nào.

## Tệp đụng tới
- Chỉ đọc: `MEMORY.md` hiện tại. Viết nháp: `<lam_viec>/goi-nho/MEMORY.nhap.md` và tệp chủ đề nháp.
- Repo: `cong-cu/goi_nho.py` (tách ý, kiểm phủ, kiểm cỡ, kiểm liên kết), phép thử với câu tự đặt.
- Thay bản thật: KHÔNG thuộc việc này. Sau khi duyệt, Thủy Còi hay chủ máy thay. Trước đó sao lưu
  `MEMORY.md.bak-<YYYYMMDD-HHMMSS>` (tạo mới, không đè) và tệp chủ đề chỉ thêm, không sửa tệp đã có.

## Quy trình
1. `goi_nho.py tach`: mỗi gạch đầu dòng thành một ý có mã (băm nội dung đã chuẩn hóa). Ghi bảng ý ở thư mục
   làm việc, ngoài repo.
2. Mỗi ý chọn một trong ba: giữ tại chỗ (quy tắc lõi), chuyển chi tiết sang tệp chủ đề kèm dòng trỏ, gộp với
   ý trùng (ghi mã cả hai).
3. `goi_nho.py kiem`: phủ ý, cỡ, liên kết, phủ định. Đạt mới đưa duyệt.

## Bất biến
1. Mọi mã ý cũ truy được tới dòng trong mục lục mới, hoặc tới đoạn trong tệp chủ đề được mục lục trỏ tới.
2. Câu «luôn», «không bao giờ», «cấm», «KHÔNG» giữ nguyên văn sau chuẩn hóa khoảng trắng; số chữ phủ định mỗi ý
   không đổi.
3. Cỡ dưới 25 KB, không quá 200 dòng; mọi liên kết trỏ tới tệp có thật.
4. Không sửa bản thật trong việc này; không đưa nội dung tệp nhớ vào repo công khai.

## Mô hình đe dọa
Trong phạm vi: tóm tắt làm mất hay đảo nghĩa (rơi chữ «không»); ý chuyển sang tệp không ai mở vì câu móc
không gợi đúng lúc; ghi đè bản cũ không sao lưu; bộ nạp cắt bớt khi tệp quá dài; tệp lại phình sau khi gọt.
Ngoài phạm vi: nội dung ý sai từ trước (gọt không sửa nội dung).

## Phép thử (ca cố ý sai phải trượt)
- Phủ ý: bỏ một ý thì trượt. Phủ định: xóa chữ «không» trong một quy tắc thì trượt.
- Cỡ: 25 KB + 1 byte, hay 201 dòng, thì trượt. Liên kết: trỏ tệp không có thì trượt.
- Thử dùng: bên soát (không phải bên gọt) đặt 20 câu hỏi về quy tắc và nơi để tệp. Hỏi trên phiên mới hai
  lần, một lần nạp bản cũ, một lần nạp bản mới. Bản mới phải đúng ít nhất bằng bản cũ, không câu nào tệ đi.
- Chống phình lại: mốc 25 KB thành phép kiểm định kỳ (rà soát tuần), báo khi vượt 22 KB.

## Không làm
- Không viết lại văn phong hay «làm gọn» quy tắc lõi; không xóa tệp nào trong `memory/`.
- Không tự thay bản thật; không dùng AI chấm phủ ý (script so, người xem phần không khớp).
