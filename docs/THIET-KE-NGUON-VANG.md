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
đã tạo trước giờ đó, cỡ nguồn, mtime và băm trùng, mục đã ngừng ghi. Cột `luc` kiểu TEXT, đo trên danh mục
thật ngày 22/12/2026 thấy cả hai dạng: 305/379 dòng Codex là ISO, 74 dòng là nano giây dạng chữ số. Vậy nhánh
này còn chạy; dòng chữ số không qua được bước đọc giờ nên phải xác nhận tay. Không dùng giờ hiện tại
để bù tuổi cho tệp đã mất. Thiếu chứng cứ thì giữ cảnh báo.

Ghi sổ SQLite xac_nhan loại tu_vang trong một giao dịch gồm giờ, khóa, băm, cỡ và gói. Đếm riêng số mới nhận tu_xac_nhan_vang
trong trạng thái. Hủy hiệu lực khi thấy lại kể cả cùng băm, giữ lịch sử. Luôn đối chiếu
gói lại các lượt sau. Thử ca đúng, thấy lại, từng điều kiện sai và đột biến trên CI.

## Hủy dấu quan sát

Không chắc đã lưu đủ thì không bao giờ tự nhận là vắng. Lượt kiểm cuối lượt chép đọc lại nguồn, nên có thể
thấy nội dung mới mà bước chụp chưa lấy. Nếu tệp khác dấu quan sát, không đọc được, hoặc hiện lại sau khi đã
nhận vắng thì đặt dấu về rỗng, kể cả khi lượt chép đã có lỗi khác. Việc hủy chốt ngay, không nằm chung giao
dịch với việc nhận. Tệp mất sau đó phải xác nhận tay; tệp còn thì cần hai lượt chép sạch mới có dấu lại.

## Hệ quả chấp nhận

- Một lỗi bất kỳ trong bước chụp, kể cả ở nguồn Claude, làm mọi tệp Codex thấy trong lượt đó mất dấu. Tệp
  biến mất trước khi qua hai lượt sạch mới sẽ phải xác nhận tay. Sai về phía an toàn nên giữ.
- Codex dọn cả một ngày lớn trong một lần (đã đếm 109/376 tệp, trần 25% là 94) thì cả đợt bị chặn và không
  tự gỡ ở lượt sau. Lệnh tay chỉ nhận mỗi lần một khóa. Giữ trần; nếu hay gặp thì cho lệnh tay nhận nhiều khóa.
- `--kiem` chỉ đọc nên không hủy dấu: nội dung mới chỉ `--kiem` nhìn thấy rồi mất trước lượt chép kế tiếp thuộc
  giới hạn «không thể biết có ghi thêm sau lần thấy cuối». Lúc đó `--kiem` đã báo `chua_luu`. Lỗi duyệt cả
  thư mục cũng vậy: tệp bên trong chưa được thấy ở lượt đó, dấu của lượt trước vẫn giữ.
