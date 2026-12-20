# Thiết kế việc 5 · Sổ bài học riêng, có đếm lặp

Bản 2 (21/12/2026), sau kiểm mù. Chưa viết mã. Phần chung ở `docs/THIET-KE-CHUNG-2-5.md`.

## Mục tiêu
Sổ có phần LÕI (`bai-hoc/loi.md`) và phần THEO MẢNG (`bai-hoc/<mang>.md`). Mỗi bài gồm:
- mã `BH-<số>` duy nhất toàn sổ, không tái dùng;
- nguyên tắc (một câu); dấu hiệu sắp mắc; áp cho loại việc nào; nhóm ưu tiên (`an-toan` hay `thuong`);
- bản ghi `gap` (lỗi đã lọt, có nguồn) và `bat` (cơ chế chặn đã chặn một lần thật, có nguồn);
- `chan` có cấu trúc, và trạng thái `theo-doi`, `da-chan`, `tat` hay `da-gop-vao BH-<y>`.

Nối với quy tắc chủ máy «lỗi lặp lại thì chặn hẳn»: từ `gap` thứ hai bắt buộc có `chan` hợp lệ.

## Nạp lõi
Claude Code và Orca chỉ tự nạp `MEMORY.md`. Mục lục (việc 3) có một dòng chỉ dẫn «đầu mỗi phiên đọc
`memory/bai-hoc/loi.md`». Phép thử dùng kiểm phiên mới có đọc được (xem dưới).

## Trường `chan` (có cấu trúc, `kiem` ngoại tuyến)
- `may`: một trong `phep-thu: <owner/repo>:<tệp>::<tên>`, `ci: <owner/repo>:<workflow>:<bước>`, `hook: <mã cụm>`,
  `script: <đường dẫn>`.
  - Kho có ánh xạ ra thư mục cục bộ thì `kiem` xác nhận tệp và tên tồn tại.
  - Kho chưa có ánh xạ thì chỉ kiểm khi có `--kiem-mang`.
- `mem`: `luat-nap: <tệp>:<mục>` (dòng trong tệp nạp mọi phiên).
- `chua`: `<lý do> (hạn xét: YYYY-MM-DD)`. Trạng thái phải là `theo-doi`; quá hạn thì `kiem` mã 1.
- `da-chan` chỉ hợp lệ với `may`.

## Ghi và đếm
- Ghi chỉ qua `bai_hoc.py`: `tao`, `gap`, `bat`, `chan`, `chuyen` (lõi ↔ mảng), `gop`, `tat`.
  - Ghi an toàn; bản kê dòng tính trên TOÀN SỔ (phần chung), nên chuyển bài giữa tệp không bị báo mất.
- Nguồn theo phần chung 3. Bản ghi `gap`/`bat` kèm trích ngắn đối chiếu được.
- Khóa chống trùng `(mã bài, loại, nguồn chuẩn hóa)`: ghi nhầm hai lần bị từ chối.
- Số lần lặp ĐẾM từ bản ghi `gap`, không có ô số gõ tay.
- `tao` cấp `max(mã) + 1` trong khóa, quét mọi tệp `bai-hoc/*.md`.

## Luật
- Hạn mức lõi: tối đa 15 bài hay 4 KB. Thêm bài lõi khi đầy:
  - chuyển một bài nhóm `thuong` sang mảng, hoặc hợp nhất cùng nhóm (`gop`);
  - bài nhóm `an-toan` (mất dữ liệu, riêng tư, ghi đè) không bị đẩy ra; cần thì xin chủ máy ngoại lệ có hạn.
- Luật 30 ngày chỉ áp cho bài có `chan` là `mem` hay `hook` (tốn ngữ cảnh hay gây nhiễu). Miễn cho `phep-thu` và
  `ci`: CI im lặng nghĩa là mã đang đúng.
  - Đề xuất tắt khi: 30 ngày không có `gap` lẫn `bat`, VÀ có bằng chứng cơ chế vẫn chạy (`hook-thong-ke` việc 4
    có ngày trong 7 ngày gần nhất).
  - Không có bằng chứng thì báo «cơ chế có thể hỏng», không đề xuất tắt. Người duyệt mới tắt.
- Gộp bài: bài cũ giữ nguyên các bản ghi, trạng thái `da-gop-vao BH-<y>` để liên kết từ hồ sơ không đứt.

## Bất biến
1. Mọi `gap` và `bat` có nguồn hợp lệ và trích đoạn khớp.
2. Không xóa bản ghi, không xóa bài; tắt hay gộp là đổi trạng thái.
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
  - ca sai: ghi trùng; xóa hay sửa một bản ghi;
  - chuyển bài lõi ↔ mảng KHÔNG được trượt (đối chứng);
  - hai phiên `tao` cùng lúc không trùng mã.
- `chan`: ca sai: rỗng; `chua` thiếu hạn; `da-chan` mà là `mem`; `may` trỏ tệp không có.
- Lõi: bài thứ 16; đẩy bài `an-toan` ra mảng.
- Luật 30 ngày:
  - không có `gap`/`bat` trong 30 ngày, có bằng chứng hook chạy: đề xuất;
  - đối chứng: 29 ngày; `phep-thu`; không có bằng chứng hook chạy;
  - không bao giờ tự tắt.
- Nạp lõi: phiên mới (tuần tự) trả lời đúng một câu về một bài lõi.

## Không làm
- Không dùng AI để đếm, hay tự rút bài học hàng loạt (chỉ đề xuất, có duyệt); không tự tắt bài.
- Không đưa sổ thật lên repo; không gộp sổ vào hồ sơ việc (hồ sơ chỉ trỏ).
