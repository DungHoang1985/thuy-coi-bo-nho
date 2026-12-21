# Thiết kế việc 4 · Hook `UserPromptSubmit`: nhắc giờ (4a), phản xạ cụm từ → đường dẫn (4b)

Bản 3 (21/12/2026), sau xác nhận hẹp bản 2. Chưa viết mã, chưa sửa cấu hình nào. Phần chung ở
`docs/THIET-KE-CHUNG-2-5.md`. Cấu hình chung hiện có đúng một hook `UserPromptSubmit` (hook Orca, chạy nền).
Hook mới đứng cạnh, không thay hook đó. Bật làm hai bước: 4a trước, 4b sau khi đo xong.

## Mục tiêu
- 4a: mỗi lượt chèn một dòng giờ Việt Nam: thứ, ngày, giờ:phút, buổi, cách lượt trước CỦA CÙNG PHIÊN.
- 4b: thêm tối đa 3 ĐƯỜNG DẪN tệp ứng với cụm từ đã đăng ký; không chèn nội dung.

## Hợp đồng với Claude Code (kiểm lại bằng skill update-config trước khi viết mã)
- Vào: JSON trên `stdin` (`session_id`, `prompt`, `cwd`, `hook_event_name`), đọc tối đa 64 KiB.
- Một luật duy nhất cho mọi trường hợp không chắc: `stdin` rỗng, JSON hỏng, quá 64 KiB, `prompt` dài hơn 50 KiB,
  hay lỗi bất kỳ thì thoát mã 0 và KHÔNG in gì.
  - Lý do: chưa lọc được tin máy thì không được chèn.
  - Đổi lại: lời dán rất dài không có dòng giờ (chấp nhận).
- Ra: JSON trên `stdout`, mã 0. Không bao giờ thoát mã 2 (mã chặn lượt).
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
- Vì `prompt` đã bị giới hạn 50 KiB ở trên, `go_boc` và các luật chạy trên chuỗi có cỡ chặn trước.

## Trạng thái và thời gian
- Mốc lượt theo phiên: `<lam_viec>/hook-luot/<session_id>.txt` (ổ D). Chỉ nhận `session_id` dạng UUID, khác
  thì bỏ phần khoảng cách.
- Đồng hồ lùi (`bây giờ < mốc`): không in khoảng cách.
- Mỗi ngày tối đa một lần, dọn mốc cũ quá 30 ngày.
- Ghi an toàn theo phần chung (tệp tạm cùng thư mục, `finally`). Lỗi ghi thì bỏ qua.
- Giờ dùng `chung.VN` (UTC+7 cố định), không dùng `zoneinfo` (Windows có thể thiếu `tzdata`).

## Phản xạ (4b)
- Chỉ dò 8 KiB đầu của lời, sau khi bỏ khối mã và đoạn dán dài.
- Khớp:
  - cụm 2 từ phải khớp CÓ DẤU, NFC, trọn từ;
  - cụm từ 3 từ trở lên được khớp bỏ dấu;
  - cụm ngắn hơn 8 ký tự bị `--kiem-bang` từ chối.
- Chọn tất định: cụm dài hơn trước, hòa thì theo thứ tự bảng. Khử trùng đường dẫn; tối đa 3.
- Bảng ở ổ D. `--kiem-bang` từ chối đích trên `G:` hay đường dẫn mạng, đích không tồn tại, cụm trùng. Lúc chạy
  không `stat` đích nào.
- Thống kê cho luật 30 ngày của việc 5, ở `<lam_viec>/hook-thong-ke/`:
  - `_chay.txt`: nhịp tim, ghi tối đa một lần mỗi ngày khi hook chạy xong một lượt người thật, kể cả khi không
    cụm nào khớp;
  - `<mã cụm>.txt`: ngày cụm đó khớp gần nhất.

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
  - `stdin` rỗng, JSON hỏng, 3 MiB, hay `prompt` 60 KiB: mã 0 và `stdout` rỗng;
  - không bao giờ ra mã 2.
- Trạng thái và giờ:
  - hai `session_id` độc lập; đồng hồ lùi không in số âm;
  - giờ và buổi theo mốc;
  - `session_id` lạ không tạo tệp.
- Phản xạ: dấu; trọn từ; cụm 2 từ không khớp bỏ dấu; tối đa 3 đường dẫn, khử trùng; thứ tự tất định; lời 50 KiB
  dưới 300 ms; nhịp tim ghi khi 0 cụm khớp, và chỉ một lần mỗi ngày.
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

## Bổ sung do Thủy Còi quyết ngày 21/12
- Riêng SessionStart chạy lệnh độc lập `python -I -X utf8 "<repo>/cong-cu/hook_dau_phien.py"`
  (đường dẫn tuyệt đối, đồng bộ, timeout 2 giây). Chỉ nhận cwd tuyệt đối đúng nhà bot thuy-coi-2
  dưới `~/.orca/bots`. Đọc `memory/viec-dang-do.md` và phần tiêu đề chứa «đọc trước tiên» của
  `memory/ban-giao-*.md` cuối theo tên ngày giờ. Chia đều 6.000 byte UTF-8, tính cả nhãn và chú thích cắt.
  Thiếu một nguồn, không rõ mục hoặc lỗi thì im lặng mã 0. Thủy Còi tự cài sau duyệt.
- Sau PR #7, Thủy Còi quyết gộp cài và gỡ hai nhóm cho riêng bot thuy-coi-2. Kiểm cả hai trước khi
  ghi, sao lưu một lần cho mỗi lần thay đổi. Chạy lại --cai trên bản cũ chỉ thêm nhóm còn thiếu,
  giữ thông tin khóa rỗng của bản cũ. Bot khác và cấu hình chung chỉ quản lý UserPromptSubmit.
- Nếu phải phục hồi thủ công, sao lưu tay trước khi sửa
  1. Dừng các lượt sửa cấu hình, kiểm đúng thư mục bot và tệp `.claude/settings.local.json`.
     Nếu tệp chưa có, ghi nhận trạng thái chưa có trong thư mục sao lưu.
  2. Với tệp đã có, đọc byte và tính SHA-256. Chép nguyên byte vào tệp mới tạo độc quyền
     `<lam_viec>/sao-luu/settings.local.json-<giờ>-<uuid>.bak` trên ổ D. Đọc lại so SHA-256.
     Dừng nếu sao lưu lỗi, băm lệch hoặc tệp gốc thay đổi trước khi ghi.
  3. Chỉ thêm hoặc gỡ nhóm riêng có lệnh hook_dau_phien.py trong hooks.SessionStart. Giữ các nhóm khác.
     Ghi qua tệp tạm cùng thư mục, đọc lại JSON và đối chiếu các khóa còn lại với bản sao.
     Nếu cần phục hồi, chỉ dùng bản sao khi phần ngoài nhóm đó chưa đổi. Nếu đã đổi, đối chiếu tay.
- Cả hai sự kiện dùng JSON hookSpecificOutput với hookEventName và additionalContext.
- Kiểm tra chỉ đọc ngày 21/12 thấy hai tiến trình Claude do Orca runtime mở trực tiếp đều ở thư mục bot,
  có --settings, không đặt CLAUDE_CONFIG_DIR. Chọn settings.local.json của từng bot, kiểm lại khi cài.

## Vận hành sau khi được duyệt
- Chạy `python -I -X utf8 cong-cu/cai_hook.py` kèm một thao tác bên dưới.
  Với `--bot thuy-coi-2`, --cai và --go quản lý cả SessionStart và UserPromptSubmit.
- `--cai --bot <tên>` cho 4a. `--go --bot <tên>` để gỡ. Chỉ khi đã xác minh cần cài chung
  mới thay --bot bằng --cau-hinh-chung. Nếu chưa có tệp, sao lưu đối tượng trống. Giữ tệp JSON bên cạnh
  bản sao để phân biệt khóa rỗng có sẵn khi gỡ. Cài từ bản mã ổn định, không dùng thư mục tạm của PR.
- Ví dụ cấu trúc `<lam_viec>/phan-xa.json` dùng dữ liệu tự đặt
  `{"cum":{"ban-ve":{"chu":"bản vẽ đẹp","tep":"D:/mau/ban-ve.md"}}}`.
  Tối đa 512 cụm và 256 KiB, đích tuyệt đối trên C hoặc D. Bỏ khối mã có hàng rào, dòng thụt bốn dấu cách,
  vùng pasted_content và dòng hơn 1.024 byte. Dò trong 8 KiB, xếp theo số ký tự cụm chuẩn hóa.
- Chạy `--kiem-bang`, `--do-lanh --phan-xa`, `--thu-lich-su --so 200 --mau 20`. Mẫu có lời riêng,
  chỉ chấm tại máy, không đưa lên kho. Có thể thêm `--bang <tệp thử>` khi đo. Sau duyệt,
  `--cai --bot <tên> --phan-xa` đổi 4a sang 4b. Bỏ --phan-xa khi cài lại để về 4a.

## Không làm
- UserPromptSubmit không chèn nội dung tệp. Không gọi mạng hay AI, không sửa hook Orca.
- Không cài khi chưa kiểm chứng nơi cài và chưa có `.bak`.
