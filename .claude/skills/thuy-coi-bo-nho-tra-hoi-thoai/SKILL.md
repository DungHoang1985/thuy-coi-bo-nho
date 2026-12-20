---
name: thuy-coi-bo-nho-tra-hoi-thoai
description: Tra lại hội thoại cũ của người dùng với Claude Code và Codex qua chỉ mục lời người dùng của dự án thuy-coi-bo-nho (tra.py) — tìm theo từ khóa (xếp phiên theo số lần nhắc, kèm trích đoạn và mã phiên), theo ngày (hôm nay, hôm qua, tuần trước, một ngày hay khoảng ngày giờ Việt Nam), rồi mở lời người dùng trong một phiên. Dùng ngay khi cần biết "anh đã nói gì về …", "hôm qua/tuần trước bàn gì", "anh chốt … lúc nào", "tìm phiên có nhắc …", "nguyên văn anh dặn …", hay khi cần nguồn (mã phiên) cho hồ sơ việc, bàn giao, bài học — kể cả khi không nhắc tên skill; nên tra trước khi hỏi lại người dùng điều có thể đã nói. KHÔNG dùng để sao lưu, kiểm hay khôi phục tệp hội thoại (dùng thuy-coi-bo-nho-chay-luot), để đọc lời tác tử hay kết quả công cụ (chỉ mục chỉ giữ lời người dùng gõ), hay để tra tài liệu, mã nguồn.
---

# Tra hội thoại cũ

Chạy từ gốc repo. Chỉ mục mặc định `D:/bo-nho-chi-muc/chi-muc.db` (đổi bằng `BO_NHO_LAM_VIEC`). Lệnh chỉ đọc.

## Ba bước: tìm phiên → mở phiên → trích

1. **Tìm phiên**
   - Theo từ khóa: `python -I -X utf8 tra.py --tu 'từ khóa' [--so 10]`. Bỏ dấu khi so, khớp nguyên từ; cụm
     nhiều từ khớp cả cụm. Kết quả xếp theo số lần nhắc, mỗi phiên có mã phiên, giờ, trích đoạn.
   - Theo ngày: `python -I -X utf8 tra.py --ngay hom-qua` (`hom-nay`, `tuan-truoc` = thứ Hai–Chủ nhật tuần
     trước, `2026-12-18`, `2026-12-15..2026-12-18`). Giờ hiển thị là giờ Việt Nam.
   - Không ra gì: thử từ đồng nghĩa, bỏ bớt từ, viết không dấu; tiếng Anh và tiếng Việt khác nhau.
2. **Mở phiên**: `python -I -X utf8 tra.py --mo <8 ký tự đầu mã phiên>` in lời người dùng theo thứ tự, đã cắt
   gọn; thêm `--day` khi cần nguyên văn để trích.
3. **Trích**: dẫn nguyên văn câu người dùng kèm ngày giờ và mã phiên ngắn. Tách rõ "người dùng nói" với
   "tác tử suy ra".

## Đọc gọn, không đổ vào ngữ cảnh

Kết quả `--mo --day` của phiên dài có thể rất lớn. Lọc bằng script hay `grep` lấy đúng đoạn cần, không đọc
cả phiên. Chỉ mục chỉ có lời người dùng: muốn biết tác tử đã trả lời gì thì phải mở tệp `.jsonl` gốc trong
thư mục phiên của tác tử (hay khôi phục từ gói bằng skill thuy-coi-bo-nho-chay-luot), lọc bằng script.

## Giới hạn

- Chỉ mục được cập nhật ở mỗi lượt `dong-bo.py`; lời vừa gõ trong phiên hiện tại có thể chưa có.
- Lời tác tử gửi dạng tin thường có thể lọt vào như lời người dùng; câu trả lời hộp hỏi (AskUserQuestion)
  và đoạn dán không đánh dấu có thể thiếu hay tính như lời gõ. Gặp câu lạ thì mở phiên để kiểm ngữ cảnh.
- Không thấy không có nghĩa là chưa từng nói: báo "chưa tìm thấy trong chỉ mục với từ khóa …".

## Riêng tư

Kết quả tra là hội thoại riêng: không chép vào repo, issue, PR hay dịch vụ ngoài. Chỉ trích phần cần cho việc.
