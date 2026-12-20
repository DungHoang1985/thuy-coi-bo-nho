# Thiết kế việc 4 · Hook `UserPromptSubmit`: nhắc giờ (4a), phản xạ cụm từ → đường dẫn (4b)

Bản 2 (21/12/2026), sau kiểm mù. Chưa viết mã, chưa sửa cấu hình nào. Phần chung ở
`docs/THIET-KE-CHUNG-2-5.md`. Cấu hình chung hiện có đúng một hook `UserPromptSubmit` (hook Orca, chạy nền).
Hook mới đứng cạnh, không thay hook đó. Bật làm hai bước: 4a trước, 4b sau khi đo xong.

## Mục tiêu
- 4a: mỗi lượt chèn một dòng giờ Việt Nam: thứ, ngày, giờ:phút, buổi, cách lượt trước CỦA CÙNG PHIÊN.
- 4b: thêm tối đa 3 ĐƯỜNG DẪN tệp ứng với cụm từ đã đăng ký; không chèn nội dung.

## Hợp đồng với Claude Code (kiểm lại bằng skill update-config trước khi viết mã)
- Vào: JSON trên `stdin` (`session_id`, `prompt`, `cwd`, `hook_event_name`).
  - Đọc tối đa 2 MiB.
  - Quá cỡ, JSON hỏng hay rỗng: in mỗi dòng giờ, không có khoảng cách lượt, không đọc bảng phản xạ.
- Ra: văn bản thuần trên `stdout`, mã 0. Không bao giờ thoát mã 2 (mã chặn lượt). Lỗi bất kỳ: mã 0, không in.
- Lệnh trong cấu hình dùng đường dẫn TUYỆT ĐỐI: `"<python.exe>" -I -X utf8 "<repo>/cong-cu/hook_nhac.py"`,
  `timeout` 2 giây.

## Chọn nơi cài (bước kiểm chứng bắt buộc, chỉ đọc)
- Đọc cách Orca khởi chạy phiên bot: dòng lệnh, `cwd`, `--settings`, `CLAUDE_CONFIG_DIR` của tiến trình đang
  chạy.
- Nếu phiên bot chạy với `cwd` là thư mục bot thì cài ở `<bot>/.claude/settings.local.json`. Không thì dùng cấu
  hình chung, kèm cờ tường minh `--cau-hinh-chung`.
- Ghi kết quả kiểm chứng vào thiết kế trước khi cài.

## Lọc tin máy, trước mọi việc khác
- Thêm hàm công khai thuần `loc.la_tin_may(prompt)`: chạy `go_boc` rồi áp các luật máy hiện có (`[phien-cache]`,
  lời giao worker, thư tác tử). Một nguồn luật duy nhất, có ca thử.
- Đo thời gian nạp `loc.py`. Nếu quá 50 ms thì tách luật sang `loc_may.py` dùng chung cho cả `loc.py` lẫn hook.
- Tin máy: không in gì và KHÔNG đọc hay ghi tệp trạng thái (giữ ấm cache, không làm lệch mốc lượt).

## Trạng thái và thời gian
- Mốc lượt theo phiên: `<lam_viec>/hook-luot/<session_id>.txt` (ổ D). Chỉ nhận `session_id` dạng UUID, khác
  thì bỏ phần khoảng cách.
- Đồng hồ lùi (`bây giờ < mốc`): không in khoảng cách.
- Mỗi ngày tối đa một lần, dọn mốc cũ quá 30 ngày.
- Ghi an toàn theo phần chung (tệp tạm cùng thư mục, `finally`). Lỗi ghi thì bỏ qua.
- Giờ dùng `chung.VN` (UTC+7 cố định), không dùng `zoneinfo` (Windows có thể thiếu `tzdata`).

## Phản xạ (4b)
- Chỉ dò 8 KiB đầu của lời, sau khi bỏ khối mã và đoạn dán dài. Lời quá 50 KiB thì bỏ dò, vẫn in giờ.
- Khớp:
  - cụm 2 từ phải khớp CÓ DẤU, NFC, trọn từ;
  - cụm từ 3 từ trở lên được khớp bỏ dấu;
  - cụm ngắn hơn 8 ký tự bị `--kiem-bang` từ chối.
- Chọn tất định: cụm dài hơn trước, hòa thì theo thứ tự bảng. Khử trùng đường dẫn; tối đa 3.
- Bảng ở ổ D. `--kiem-bang` từ chối đích trên `G:` hay đường dẫn mạng, đích không tồn tại, cụm trùng. Lúc chạy
  không `stat` đích nào.
- Ghi ngày khớp gần nhất theo mã cụm vào `<lam_viec>/hook-thong-ke/` (cho việc 5 biết hook còn chạy).

## `cai_hook.py`: sao lưu, cài, gỡ
- Sao lưu tệp cấu hình vào `<lam_viec>/sao-luu/<tên>-<thời điểm>-<uuid>.bak` (mở `xb`, không đè, ổ D), đọc lại so
  băm.
- `--cai` thêm MỘT phần tử nhóm riêng vào mảng `hooks.UserPromptSubmit`, có dấu nhận `hook_nhac.py`:
  - lũy đẳng: đã có thì không thêm;
  - tệp chưa có thì tạo;
  - giữ UTF-8 không BOM và mọi khóa khác;
  - hook Orca giữ nguyên.
- `--go` xóa đúng phần tử có dấu nhận.
- Khôi phục tay: chép lại `.bak`, chỉ khi băm phần ngoài hook vẫn trùng.
- Bất biến cũ «công cụ việc 1 không ghi cấu hình» giữ nguyên. `cai_hook.py` là công cụ riêng, chạy tay một lần có
  người duyệt; câu đó trong `AGENTS.md` sẽ được ghi rõ phạm vi khi cài.

## Phép thử (ca cố ý sai phải trượt, đưa vào bước đột biến CI)
- Lọc và lỗi đầu vào:
  - tin `[phien-cache]` không in và không chạm trạng thái;
  - `stdin` rỗng, hỏng hay 3 MiB: mã 0;
  - không bao giờ ra mã 2.
- Trạng thái và giờ:
  - hai `session_id` độc lập; đồng hồ lùi không in số âm;
  - giờ và buổi theo mốc;
  - `session_id` lạ không tạo tệp.
- Phản xạ: dấu; trọn từ; cụm 2 từ không khớp bỏ dấu; tối đa 3 đường dẫn, khử trùng; thứ tự tất định; lời 200 KB
  dưới 300 ms.
- `cai_hook.py`:
  - cài hai lần chỉ một mục;
  - cài rồi gỡ: JSON đã phân tích bằng bản đầu;
  - `.bak` không bị đè; thiếu cờ thì không ghi cấu hình chung;
  - hook Orca còn nguyên.
- Đo trước khi bật, chạy tuần tự qua `cho_may.py`:
  - độ trễ khởi động lạnh thật trên máy (đạt khi dưới 300 ms);
  - `--thu-lich-su` đọc theo con trỏ trên ít nhất 200 lượt thật, in tổng lượt, % lượt có chèn, và mẫu để chấm
    tay.
  - 4b bật khi khớp nhầm không quá 5% trên mẫu chấm và chủ máy duyệt.

## Không làm
- Không chèn nội dung tệp; không gọi mạng hay AI; không thêm hook sự kiện khác; không sửa hook Orca.
- Không cài khi chưa kiểm chứng nơi cài và chưa có `.bak`.
