# Tự xác nhận nguồn Codex vắng

Chưa xác minh được quy tắc tự dọn tệp phiên. [Cấu hình Codex](https://developers.openai.com/codex/config-reference/)
giới hạn lịch sử lệnh qua `history.max_bytes`, không đủ để kết luận nguyên nhân mất tệp phiên.
Chỉ chứng minh đến lần cuối quan sát được nguồn. Không thể biết có ghi thêm sau đó rồi mất hay không.

Trong lượt chép giữ khóa, dùng kết quả đọc gói của Kho. Chỉ nhận khi bản cuối trong danh mục
khớp khóa, số byte và SHA-256 đã kiểm trong gói tốt, n = size, không có dấu hiệu chụp lỗi,
nén cụt hay báo động khác (trừ phần hoãn hợp lệ). Giữ dấu quan sát chưa chụp xong qua các lượt.
Không đổi dữ liệu Drive. Kiểm chỉ đọc không ghi xác nhận.

Chỉ xét nhãn nguồn codex, gốc còn và vẫn thấy phiên khác. Chặn cả lượt nếu hơn 20 khóa
vắng chưa xác nhận hoặc có nguồn khác vắng. Ngưỡng 20 là giới hạn vận hành đề xuất,
không suy nguyên nhân theo tuổi hay tên tệp.

Ghi sổ SQLite trong một giao dịch gồm giờ, khóa, băm, cỡ và gói. Đếm riêng số mới nhận
trong trạng thái. Hủy hiệu lực khi thấy lại kể cả cùng băm, giữ lịch sử. Luôn đối chiếu
gói lại các lượt sau. Thử ca đúng, thấy lại, từng điều kiện sai và đột biến trên CI.
