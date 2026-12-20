# Kế hoạch nâng cấp bộ nhớ: 5 việc

Lập ngày 20/12/2026 sau khi đối chiếu hệ thống nhớ của trợ lý điều phối với bài viết «nhớ lâu, nhớ sâu, nhớ
dai». Chủ máy duyệt làm cả 5 việc. Số đo dưới đây là ảnh chụp ngày 20/12: đo lại trước khi dùng.

## Số đo lúc đối chiếu (20/12/2026)

- Tệp nhớ chính (MEMORY.md) 66 dòng, khoảng 27 KB, quá mốc 25 KB; quy tắc viết thẳng trong dòng thay vì trỏ tệp.
- Thư mục nhớ có 18 tệp bàn giao theo NGÀY, 2 tệp quyết định theo ngày; vài tệp theo chủ đề.
- Hội thoại Claude Code: khoảng 2.684 phiên `.jsonl`, 6 GB, 288 phiên quá 30 ngày. `cleanupPeriodDays` chưa
  đặt (mặc định 30 ngày tự xóa). Không có bản sao, không có chỉ mục.
- `settings.json`: không có hook `UserPromptSubmit` riêng, không hook giờ, không hook phản xạ.
- Bài học rải trong tệp nhớ chính và tệp hướng dẫn cấp máy; không có sổ riêng, không đếm lặp.

## 5 việc (theo thứ tự)

1. **Giữ và lập chỉ mục hội thoại** (GẤP NHẤT vì phiên cũ có thể bị tự xóa). Giữ hội thoại ngoài ổ C (ổ C
   đầy); nâng `cleanupPeriodDays`. Chỉ mục chỉ lời người dùng: lọc tin hệ thống, lời giao việc của tác tử, tin
   tự động làm ấm cache. Bỏ dấu khi so; chỉ quét tệp mới hay đổi. Tra theo từ khóa (xếp theo số lần nhắc, trích
   đoạn, mã phiên) và theo ngày giờ Việt Nam (UTC+7). Script Python, không tốn token.
   → Đã làm theo hướng C: `docs/THIET-KE-HUONG-C.md`, các cách đã bỏ ở `docs/DA-BAC.md`.
2. **Đổi bàn giao theo ngày sang hồ sơ theo dự án/việc.** Mỗi hồ sơ: Từ khóa · Mục tiêu · Đã chốt (nguyên văn
   người dùng) · Đã bác và vì sao · Lỗi đã mắc · Đang chờ · Nguồn (mã phiên). Tách «người dùng nói» với «tác
   tử suy ra». Bàn giao của phiên chính vẫn giữ nhưng trỏ vào hồ sơ. → Thiết kế: `docs/THIET-KE-VIEC-2.md`.
3. **Gọt tệp nhớ chính thành mục lục dưới 25 KB** theo quy trình bảo trì đợt 2: giữ đủ ý, thử bằng khoảng 20
   câu hỏi trên phiên mới. → Thiết kế: `docs/THIET-KE-VIEC-3.md`.
4. **Hook `UserPromptSubmit`.** Báo giờ, thứ, buổi và khoảng cách từ lượt trước. Hook phản xạ: cụm từ →
   ĐƯỜNG DẪN tệp (không chèn nội dung; tối đa vài tệp; cụm dài, bỏ dấu, khớp cả từ; lỗi thì tự bỏ qua). Có phép
   thử và ca cố ý sai; chạy thử trên lịch sử lời người dùng để đếm khớp nhầm trước khi bật.
   → Thiết kế: `docs/THIET-KE-VIEC-4.md`.
5. **Sổ bài học riêng** (lõi + theo mảng). Mỗi bài: nguyên tắc · dấu hiệu sắp mắc · áp cho loại việc nào. Đếm
   lặp. Luật «thêm một bỏ một» với tệp nạp mọi phiên. Hook hay luật 30 ngày không bắt được lỗi nào thì tắt.
   Chống làm đẹp chỉ số (tự hỏi: lười mà số đẹp thì ra hành vi gì). → Thiết kế: `docs/THIET-KE-VIEC-5.md`.

## Không làm (đã nêu, chủ máy không phản đối)

- Tắt compact: tốn token; xoay phiên đã thay.
- Soát đêm hằng ngày: tốn; gộp vào rà soát tuần.
- OneDrive: KHÔNG dùng (chủ máy chốt dùng Google Drive).

## Lưu trên Google Drive (chủ máy chốt 20/12/2026)

- Máy có Google Drive for desktop (ổ `G:/My Drive`). Thư mục: `G:/My Drive/THUY-COI-BO-NHO/`.
- Lên Drive: TOÀN BỘ hội thoại gốc (khoảng 6 GB lúc đó), và về sau bản sao tệp nhớ, sổ bài học, hồ sơ theo việc.
  Không cần bản lọc. Hội thoại gốc có thể dính khóa hay token; chủ máy quyết vẫn đưa vì là tài khoản riêng.
  Không đưa thư mục bí mật của máy.
- Chép một chiều bằng script; không nối junction thư mục nhớ của Orca (tránh hỏng cơ chế nhớ của Orca).
- Bộ đệm Google Drive for desktop đặt ở ổ D, không ăn ổ C.

## Cách làm

- Mỗi việc một worker; bên viết và bên kiểm mù khác mô hình (xem `AGENTS.md` mục «Quy trình soát»).
- Việc 1 và 4 có đụng `~/.claude/settings.json`: sao lưu trước khi sửa. Công cụ việc 1 chỉ ĐỌC tệp này.
- Kỹ năng nên gọi: orchestration, update-config (hook, settings).
