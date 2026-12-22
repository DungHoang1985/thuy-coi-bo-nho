# Phiên Codex không còn trên máy

Tệp phiên `codex/` có lúc biến mất khỏi máy; chưa xác minh được quy tắc dọn của Codex. Khi tệp đã mất, công cụ
chỉ biết chắc: bản lưu gần nhất có còn trong gói tốt không. Nó không thể biết tệp có ghi thêm sau bản đó hay
không. Vì vậy công cụ không bao giờ tự khẳng định một phiên đã mất là «đã lưu đủ».

## Ba trạng thái

| `trang_thai` | `day_du` | Mã thoát | Khi nào |
|---|---|---|---|
| `du` | true | 0 | Không báo động, không có phiên Codex vắng chưa xác nhận tay |
| `du_tru_codex_vang` | false | 0 | Không báo động, còn phiên trong nhóm `codex_vang` |
| `chua_du` | false | 1 (chép chỉ hoãn trong ngưỡng: 0) | Còn báo động, lỗi hoặc phần chờ |

Câu cho người đọc (`ket_luan`): «Đủ, trừ N phiên Codex không còn trên máy; bản lưu gần nhất vẫn còn, phần ghi
sau đó (nếu có) thì không biết». Trạng thái, `day_du` và câu này cùng do `goi.dat_ket_luan` đặt; chép, kiểm và
dựng lại đều dùng nó.

## Vào nhóm `codex_vang` khi đủ cả

1. Khóa thuộc `codex/` (không gồm `codex-luu-tru/`), chưa xác nhận tay đúng băm.
2. Vẫn thấy ít nhất một phiên `codex/` khác. Mất hay rỗng cả thư mục gốc thì không coi là tự dọn.
3. Bản ghi nhận cuối (cỡ và SHA-256) có trong gói vừa kiểm toàn vẹn ở lượt này.
4. Bản đó không phải tệp nén cụt.

Mọi phép so dùng một khái niệm, **dấu đã thấy**: (số byte, SHA-256) của đoạn đầu dài nhất từng đọc ổn định, lưu ở bảng
`thay`. Dấu chỉ dài thêm, và chỉ khi nguồn còn chứa đúng dấu cũ. Phần đọc không ổn định (tệp đổi đúng lúc đọc) không
thành dấu, nên mất phần đó thì không biết được.

- Nguồn còn: phải chứa đúng dấu, không thì `nguon_lech`.
- Nguồn vắng: gói tốt phải có đúng dấu, không thì là mất.
- Khóa `codex/` vắng được coi là đã chuyển sang lưu trữ khi bản `codex-luu-tru/` cùng tên nằm trong gói tốt và chứa đúng
  dấu, chứng minh bằng byte đọc từ chính gói. Tệp trên máy không làm chứng.
- Xác nhận mất chuyển đúng dấu ấy sang nhật ký. Nguồn còn thì nội dung đang có thành dấu mới trong cùng giao dịch; đọc
  không ổn định thì từ chối. Chỉ xóa dấu khi chứng minh được nguồn vắng; khóa hiện lại thì bắt đầu dấu mới.
- Băm cả tệp và băm đoạn đầu lấy từ cùng một lần đọc.
- Chờ chép nốt: đo bằng số byte đã giữ chắc (gói tốt hay bản hoãn); quá hai lượt không tiến thì báo.

Thiếu một điều thì vào `nguon_vang`, mã 1 như trước. Gói thiếu, hỏng, lệch băm, thiếu đuôi đã biết, lỗi duyệt
nguồn cũng vẫn mã 1 theo báo động riêng.

Phép xét chỉ đọc và tính lại từ đầu mỗi lượt từ danh mục, gói và nguồn. Không thêm bảng, không ghi dấu quan sát,
nên `--kiem` và `--chep` cho cùng trạng thái trên cùng dữ liệu và không có dấu cũ để lệch. Khôi phục một phiên
trong nhóm này trả mã 4 vì không chắc đó là bản cuối.

Xác nhận tay (`--xac-nhan-vang`) giữ nguyên, dùng được cho cả hai nhóm, mỗi lần một khóa. Sau đó phiên ấy không
còn bị tính; xác nhận gắn với băm của bản đã lưu.

Danh mục từng chạy bản thử có thể còn bảng `quan_sat` và dòng xác nhận `tu_vang`: mã không đọc, không xóa.

## Không có ngưỡng số phiên vắng mới

Muốn biết «mới vắng trong lượt này» phải nhớ số của lượt trước. Danh mục không có, còn `trang-thai.json` chỉ lượt
chép ghi, nên so với nó thì `--kiem` ngay sau `--chep` ra kết luận khác, và báo động tự tắt ở lượt kế. Tính theo
tổng cộng dồn thì sớm muộn cũng vượt ngưỡng dù chỉ là dọn bình thường. Vì vậy bỏ ngưỡng. Hệ quả: nếu phần lớn
phiên Codex mất cùng lúc nhưng còn ít nhất một phiên, công cụ trả mã 0 với `du_tru_codex_vang`; dấu hiệu duy
nhất là số `codex_vang` tăng vọt trong `ket_luan`.

## Giới hạn

- Phần ghi sau bản lưu cuối rồi mất cùng tệp thì không lấy lại được; trạng thái thứ ba nói đúng điều đó.
- Xác nhận tay một phiên rồi phiên đó hiện lại với phần mới, chụp lỗi và mất tiếp: xác nhận cũ vẫn khớp băm của
  bản đã lưu, nên không báo lại. Có từ trước, giữ nguyên lệnh theo quyết định của chủ máy.
