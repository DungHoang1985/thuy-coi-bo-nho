# Tự xác nhận nguồn Codex vắng

Chưa xác minh được quy tắc tự dọn tệp phiên. [Cấu hình Codex](https://developers.openai.com/codex/config-reference/)
giới hạn lịch sử lệnh qua `history.max_bytes`, không đủ để kết luận nguyên nhân mất tệp phiên.
Chỉ chứng minh đến lần cuối quan sát được nguồn. Không thể biết có ghi thêm sau đó rồi mất hay không.

Trong lượt chép giữ khóa, dùng kết quả đọc gói của Kho. Chỉ nhận khi bản cuối trong danh mục
khớp khóa, số byte và SHA-256 đã kiểm trong gói tốt, n = size, không có dấu hiệu chụp lỗi,
nén cụt hay báo động khác (trừ phần hoãn hợp lệ). Giữ dấu quan sát chưa chụp xong qua các lượt.
Không đổi dữ liệu Drive. Kiểm chỉ đọc không ghi xác nhận.

Chỉ xét nhãn nguồn codex, gốc còn và vẫn thấy phiên khác. Ngày 22/12 đếm theo thư mục ngày
được 376 tệp trong 20 ngày, cao nhất 109. Chặn cả lượt nếu có nguồn khác vắng chưa xác nhận
hoặc số vắng chưa nhận vượt mức nhỏ hơn giữa 120 và 25% số phiên Codex đang theo dõi
(làm tròn xuống, loại phiên đã tự nhận). Không suy nguyên nhân theo tuổi hay tên tệp.

Tại lần thấy cuối, mtime phải cũ ít nhất 24 giờ. Hai lượt chép phải thấy cùng cỡ và băm.
Với danh mục cũ chưa có sổ quan sát, chỉ dùng giờ ISO có múi giờ trong bảng thay nếu gói
đã tạo trước giờ đó, cỡ nguồn, mtime và băm trùng, mục đã ngừng ghi. Không dùng giờ hiện tại
để bù tuổi cho tệp đã mất. Thiếu chứng cứ thì giữ cảnh báo.

Ghi sổ SQLite xac_nhan loại tu_vang trong một giao dịch gồm giờ, khóa, băm, cỡ và gói. Đếm riêng số mới nhận tu_xac_nhan_vang
trong trạng thái. Hủy hiệu lực khi thấy lại kể cả cùng băm, giữ lịch sử. Luôn đối chiếu
gói lại các lượt sau. Thử ca đúng, thấy lại, từng điều kiện sai và đột biến trên CI.
