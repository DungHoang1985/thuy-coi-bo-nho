# Thiết kế việc 5 · Sổ bài học riêng, có đếm lặp

Phương án C, giai đoạn 1 (21/12/2026). Phần chung ở `docs/THIET-KE-CHUNG-2-5.md`.

## Mục tiêu
Sổ có phần LÕI (`bai-hoc/loi.md`) và phần THEO MẢNG (`bai-hoc/<mang>.md`). Mỗi bài gồm:
- mã `BH-<số>` duy nhất toàn sổ, không tái dùng;
- nguyên tắc (một câu); dấu hiệu sắp mắc; áp cho loại việc nào; nhóm ưu tiên (`an-toan` hay `thuong`);
- bản ghi `gap` (lỗi đã lọt, có nguồn) và `bat` (cơ chế chặn đã chặn một lần thật, có nguồn);
- `chan` có cấu trúc, và trạng thái `theo-doi`, `da-chan` hay `da-gop-vao BH-<y>`.

Nối với quy tắc chủ máy «lỗi lặp lại thì chặn hẳn»: từ `gap` thứ hai bắt buộc có `chan` hợp lệ.

## Nạp lõi
Claude Code và Orca chỉ tự nạp `MEMORY.md`. Mục lục (việc 3) có một dòng chỉ dẫn «đầu mỗi phiên đọc
`memory/bai-hoc/loi.md`». Phép thử dùng kiểm phiên mới có đọc được (xem dưới).

## Trường `chan` (có cấu trúc, `kiem` ngoại tuyến)
- `may`: một trong `phep-thu: <owner/repo>:<tệp>::<tên>`, `ci: <owner/repo>:<workflow>:<bước>`, `hook: <mã cụm>`,
  `script: <đường dẫn>`.
  - Ánh xạ `<owner/repo>` ra thư mục cục bộ đặt ở `<lam_viec>/anh-xa-kho.json` (ổ D, không vào repo).
  - Với `phep-thu`, phân tích cú pháp Python để loại hàm rỗng, chỉ có `pass` hoặc có dấu `skip`/`xfail`, kể cả `self.skipTest(...)`.
  - Kho có ánh xạ thì `kiem` xác nhận tệp và tên tồn tại. Kho chưa có ánh xạ thì chỉ kiểm khi có `--kiem-mang`.
  - `hook:` thì `kiem` xác nhận mã cụm có trong bảng phản xạ, khi bảng đã có.
- `mem`: `luat-nap: <tệp>:<mục>` (dòng trong tệp nạp mọi phiên). `kiem` xác nhận tệp và mục tồn tại.
- `chua`: `<lý do> (hạn xét: YYYY-MM-DD)`. Trạng thái phải là `theo-doi`; quá hạn thì `kiem` mã 1.
  Hạn tối đa 60 ngày từ `ngay-chua-dau`, kể cả khi đổi loại chặn rồi quay lại. Với sổ cũ còn `chua`,
  dùng `ngay-chan` làm mốc.
- `da-chan` chỉ hợp lệ với `may`.

## Ghi và đếm
- Ghi chỉ qua `bai_hoc.py`: `tao`, `gap`, `bat`, `chan`, `chuyen` (lõi ↔ mảng), `gop`, `ngoai-le`.
  - Ghi an toàn. Bản kê dòng tính trên TOÀN SỔ, cho phép chuyển bài giữa tệp (phần chung 2).
  - Bản kê chỉ băm dòng mã và nguyên tắc của bài cùng các dòng `gap` và `bat`. Không băm các trường vòng đời
    (`chan`, trạng thái, tệp chứa), nên `chan`, `gop`, `chuyen` không bị báo «sửa tại chỗ».
- Nguồn theo phần chung 3. Bản ghi `gap`/`bat` kèm trích ngắn đối chiếu được.
- Khóa chống trùng `(mã bài, loại, nguồn chuẩn hóa)`: ghi nhầm hai lần bị từ chối.
- Số lần lặp ĐẾM từ bản ghi `gap`, không có ô số gõ tay.
  - Số lặp của `BH-y` cộng cả `gap` của mọi bài `da-gop-vao BH-y`, nên gộp không giấu được lần lặp thứ hai.
  - Cấm vòng gộp (A vào B, rồi B vào A).
- `tao` cấp `max(mã) + 1` trong khóa, quét mọi tệp `bai-hoc/*.md`.

## Luật
- Hạn mức lõi: tối đa 15 bài đang hiệu lực, hay `len(bytes UTF-8 của loi.md) <= 4000`. Thêm bài lõi khi đầy:
  - chuyển một bài nhóm `thuong` sang mảng, hoặc hợp nhất cùng nhóm (`gop`);
  - bài nhóm `an-toan` (mất dữ liệu, riêng tư, ghi đè) không bị đẩy ra. Cần thì xin chủ máy ngoại lệ, ghi trên
    bài `ngoai-le-den: YYYY-MM-DD`; quá hạn thì `kiem` mã 1;
  - bài `da-gop-vao` chuyển khỏi lõi sang tệp mảng, giữ nguyên các dòng `gap` và `bat`.
- Luật 30 ngày chỉ áp cho bài có `chan` là `mem` hay `hook` (tốn ngữ cảnh hay gây nhiễu). Miễn cho `phep-thu` và
  `ci`: CI im lặng nghĩa là mã đang đúng.
  - `hook:<mã cụm>`: đề xuất tắt khi đủ ba điều kiện: 30 ngày không có `gap` lẫn `bat` trong sổ; `<mã cụm>.txt`
    cũ hơn 30 ngày hay chưa có (cụm không khớp lần nào); `_chay.txt` trong 7 ngày (hook vẫn chạy).
    `_chay.txt` cũ hơn 7 ngày thì báo «cơ chế có thể hỏng», không đề xuất.
  - `mem`: đề xuất tắt khi 30 ngày không có `gap` lẫn `bat`, và `<tệp>:<mục>` vẫn có trong tệp nạp (mục mất thì
    báo lệch, không đề xuất).
- Gộp bài: bài cũ giữ nguyên các bản ghi, trạng thái `da-gop-vao BH-<y>` để liên kết từ hồ sơ không đứt.

## Đề nghị tắt · Giai đoạn 1

- `tat BH-1 --bot <bot> [--ly-do "…"]` chỉ đọc. In bot, mã, nguyên tắc, lý do, số lần gặp cả nhóm,
  chặn và tác động tới lõi. Trả 1 vì chưa tắt. Vẫn nhận `--duyet` và `--mang` của lệnh cũ nhưng báo
  bỏ qua. Tên người, phiên, PR, chặn `may` hay `mem` đều không cấp quyền tắt. `chua` chỉ hoãn xét.
- Dòng `trang-thai: tat` là dấu sửa tay. Bài vẫn được theo dõi, tính hạn mức và giữ ràng buộc
  `an-toan` ở lõi. `kiem` trả 1 mỗi lượt. `xem` nêu mã, tệp và cảnh báo chờ xác nhận.
  Bản kê hay cờ kiểm cũ không hợp thức hóa trạng thái này. `khoi-tao-lai` từ chối dựng khi còn dấu tắt.
- Khi có dấu tắt tay, lệnh ghi khác giữ trạng thái trước đó của từng mã bài trong bản kê.
  Gỡ dấu bằng cách trả đúng trạng thái cũ (`theo-doi` hoặc `da-chan`) và bỏ các dòng `ngay-tat`,
  `duyet-tat` tự thêm. Các thay đổi `chan` hợp lệ trong lúc có dấu tắt vẫn được giữ.
- Riêng dấu tắt là lỗi quyết định, không khóa ghi. Vẫn kiểm thay đổi khác như sửa `chan`, cắt liên kết
  gộp, xóa lịch sử hoặc đưa bài an toàn khỏi lõi. `gap` mới hợp lệ đưa bài về `theo-doi`, dọn
  thông tin tắt cũ và đếm lại cả nhóm. `bat` không thay thế `gap`.
- **Chưa có giai đoạn 2.** Chỉ mở khả năng tắt khi có kênh xác nhận độc lập mà tác tử không ghi được,
  chẳng hạn anh trả lời bằng tài khoản riêng trên dịch vụ khác. Phải đối chiếu quyết định đúng bot,
  bài và phiên bản trước khi đổi trạng thái.

## Bất biến
1. Mọi `gap` và `bat` có nguồn hợp lệ và trích đoạn khớp.
2. Không xóa bản ghi, không xóa bài; chỉ đề nghị tắt, gộp giữ liên kết tới đích.
3. Từ `gap` thứ 2: `chan` hợp lệ theo cấu trúc trên. `da-chan` chỉ với `may`.
4. `BH-<số>` duy nhất toàn sổ. Lõi trong hạn mức. Sổ không chép quy tắc cấp máy, chỉ trỏ tới.
5. Repo không có sổ thật.

## Chống làm đẹp chỉ số
- Lười mà số đẹp thì ra hai hành vi: không ghi `gap`, và ghi `chan` đối phó.
  - Chống cái thứ nhất: bên soát (kiểm mù, phản biện) ghi `gap` khi thấy lỗi đã có trong sổ.
  - Chống cái thứ hai: `chan` phải có cấu trúc và trỏ cơ chế có thật.
- Rà soát tuần đối chiếu ngẫu nhiên vài báo cáo kiểm mù với sổ, báo `gap` bị bỏ sót.

## Mô hình đe dọa
- Trong phạm vi: nguồn bịa hay gắn bừa mã phiên thật; ghi trùng; sửa tay số; `chan` rỗng nghĩa; lõi phình hay
  đẩy rơi bài quan trọng; hai phiên ghi chen; hook hỏng bị đọc nhầm thành «hết lỗi».
- Ngoài phạm vi: chủ máy cố ý sửa tay (bị phát hiện qua bản kê).

## Phép thử (ca cố ý sai phải trượt, đưa vào bước đột biến CI)
- Nguồn:
  - ca sai: thiếu nguồn; trích không khớp phiên; `owner/repo` thiếu;
  - CI ngoại tuyến bằng nguồn giả.
- Ghi:
  - ca sai: ghi trùng; xóa hay sửa một bản ghi `gap`/`bat`; vòng gộp;
  - đối chứng không được trượt: chuyển bài lõi ↔ mảng; chạy `chan`, `gop` rồi `kiem` vẫn mã 0;
  - gộp `BH-a` (1 `gap`) vào `BH-b` (1 `gap`): `BH-b` đếm 2, nên phải có `chan`;
  - hai phiên `tao` cùng lúc không trùng mã.
- `chan`: ca sai: rỗng; `chua` thiếu hạn; `da-chan` mà là `mem`; `may` trỏ tệp không có; `mem` trỏ mục không
  có; `hook` trỏ cụm không có.
- Lõi: bài thứ 16 đang hiệu lực; `loi.md` 4.001 byte; đẩy bài `an-toan` ra mảng; ngoại lệ quá hạn.
- `tat` luôn trả 1, không đổi byte nào của sổ hay bản kê. Thử cả nguồn có thật và chặn đã kiểm.
  Sửa tay rồi kiểm nhiều lần, ghi bài khác, thử chuyển bài an toàn, dựng lại từ gói và ghi `gap` mới.
- Luật 30 ngày:
  - `hook`: 31 ngày không `gap`/`bat`, cụm không khớp 31 ngày, nhịp tim hôm qua thì đề xuất;
  - đối chứng: 29 ngày; cụm vừa khớp 3 ngày trước; nhịp tim 8 ngày trước (báo hỏng); `phep-thu`;
  - `mem` có mục, 31 ngày thì đề xuất; mục đã mất thì báo lệch;
  - không bao giờ tự tắt.
- Nạp lõi: phiên mới (tuần tự) trả lời đúng một câu về một bài lõi.

## Không làm
- Không dùng AI để đếm, hay tự rút bài học hàng loạt (chỉ đề xuất, có duyệt); không tự tắt bài.
- Không đưa sổ thật lên repo; không gộp sổ vào hồ sơ việc (hồ sơ chỉ trỏ).
