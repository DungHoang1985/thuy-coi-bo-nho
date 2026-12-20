# Thiết kế việc 5 · Sổ bài học riêng, có đếm lặp

Bản 21/12/2026, chờ soát. Chưa viết mã. Hiện bài học nằm rải trong tệp nhớ chính và tệp hướng dẫn cấp máy,
không có sổ riêng, không đếm lặp.

## Mục tiêu
Một sổ bài học: phần LÕI (trỏ từ tệp nhớ chính, nên được nạp mọi phiên) và phần THEO MẢNG. Mỗi bài có:
- mã ổn định `BH-<số>` và nguyên tắc (một câu);
- dấu hiệu sắp mắc, và áp cho loại việc nào;
- các lần gặp (ngày · nguồn); chặn bằng gì (phép thử, hook, luật, hay «chưa chặn được vì …»);
- trạng thái: theo dõi, đã chặn bằng máy, hoặc đã tắt.

Nối với quy tắc chủ máy «lỗi lặp lại thì chặn hẳn»: tới lần gặp thứ hai thì bắt buộc điền «chặn bằng».

## Tệp đụng tới
- Ngoài repo: `~/.orca/bots/<bot>/memory/bai-hoc/loi.md`, `bai-hoc/<mang>.md` (bản sao lên Drive).
- Repo: `cong-cu/bai_hoc.py` (ghi lần gặp, kiểm, liệt kê bài đến hạn xét), `docs/mau-bai-hoc.md` (tự đặt).
- Chỉ đọc: chỉ mục việc 1 (kiểm nguồn), danh sách PR/commit qua `gh`.

## Đếm lặp và luật
- `bai_hoc.py ghi BH-x --nguon <mã phiên|PR>`: thêm một dòng lần gặp. Số lần lặp ĐẾM từ các dòng này, không
  có ô số để gõ tay.
- Thêm một bỏ một: phần lõi tối đa 15 bài hay 4 KB. Thêm bài lõi mới thì phải chuyển một bài sang mảng hay tắt.
- Luật 30 ngày: bài «đã chặn bằng hook/luật» mà 30 ngày không có lần bắt nào thì vào danh sách ĐỀ XUẤT tắt.
  Người duyệt mới tắt.

## Bất biến
1. Lần gặp phải có nguồn kiểm được: mã phiên có trong chỉ mục việc 1, hoặc PR/commit có thật.
2. Không xóa lần gặp, không xóa bài; tắt là đổi trạng thái, giữ lịch sử.
3. Từ lần gặp thứ 2, trường «chặn bằng» không được trống.
4. Lõi không vượt hạn mức; sổ không chép quy tắc cấp máy, chỉ trỏ tới.
5. Repo không chứa sổ thật.

## Chống làm đẹp chỉ số
- Lười mà số đẹp thì ra hành vi «không ghi lần gặp». Chống bằng cách để BÊN SOÁT (kiểm mù, phản biện) ghi lần
  gặp khi thấy lỗi đã có trong sổ, không chỉ bên mắc lỗi ghi.
- Rà soát tuần đối chiếu ngẫu nhiên vài báo cáo kiểm mù với sổ, và báo lần gặp bị bỏ sót.
- Tắt bài theo luật 30 ngày chỉ là đề xuất: số «0 lần bắt» có thể do hook hỏng, không phải do hết lỗi.

## Mô hình đe dọa
Trong phạm vi: ghi lần gặp bịa nguồn; sửa tay số đếm; lõi phình; trùng bài (gợi ý gộp khi nguyên tắc giống
nhau sau chuẩn hóa); hai phiên ghi chen (tệp tạm + đổi tên, kiểm mtime).

## Phép thử (ca cố ý sai phải trượt)
- Lần gặp không có nguồn, hay nguồn không có trong chỉ mục: `kiem` trượt.
- Lần gặp thứ 2 mà «chặn bằng» trống: trượt. Lõi 16 bài hay quá 4 KB: trượt.
- Xóa một dòng lần gặp so với bản trước: trượt. Đếm phải bằng số dòng lần gặp (ca sai: số gõ tay lệch).
- Luật 30 ngày: bài có lần bắt 31 ngày trước thì vào danh sách đề xuất; 29 ngày thì không. Không bao giờ tự tắt.

## Không làm
- Không dùng AI để đếm hay tự rút bài học hàng loạt từ hội thoại (chỉ đề xuất, có người duyệt).
- Không tự tắt bài; không đưa sổ thật lên repo công khai; không gộp sổ vào hồ sơ việc (hồ sơ chỉ trỏ).
