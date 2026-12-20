# TIẾN ĐỘ · thuy-coi-bo-nho

Viết lúc 21:50 ngày 20/12/2026 (giờ Việt Nam). Đây là ảnh chụp: phiên sau KIỂM LẠI trạng thái thật trước khi
làm tiếp — `git status`, `git log -3`, CI lần cuối trên `main` (`gh run list -L 3`), và
`python -I -X utf8 dong-bo.py --kiem` (mã thoát, báo động).

Kỹ năng nên gọi: thuy-coi-bo-nho-chay-luot, thuy-coi-bo-nho-tra-hoi-thoai, orchestration (giao việc, kiểm mù),
orca-cli, skill-creator (sửa skill), lap-pdx-skill (đề xuất skill dùng chung), security-review (trước khi đẩy
thay đổi đụng đường dẫn, ghi tệp hay dữ liệu).

## Trạng thái

| Việc (docs/KE-HOACH.md) | Trạng thái |
|---|---|
| 1. Giữ + chỉ mục hội thoại | Đã làm, hướng C (commit `0218cab` trước khi tách dự án). Kiểm mù Duet trên `0218cab` đang chờ kết quả lúc tách. |
| 2. Hồ sơ theo việc | Chưa làm |
| 3. Gọt tệp nhớ chính < 25 KB | Chưa làm |
| 4. Hook UserPromptSubmit | Chưa làm |
| 5. Sổ bài học | Chưa làm |

## Đã làm khi tách dự án (20/12/2026)

- Kho chuyển từ thư mục con của kho khác sang dự án riêng bằng `git clone` (giữ lịch sử), nhánh chính `main`.
- Thêm `AGENTS.md` (bản gốc quy tắc), `CLAUDE.md` và `GEMINI.md` trỏ về; `docs/KE-HOACH.md`, `docs/DA-BAC.md`;
  hai skill dự án; `.gitignore` chặn dữ liệu; `cong-cu/kiem_rieng_tu.py` + `test_rieng_tu.py` chặn dữ liệu
  riêng lọt vào repo; CI đếm ca cố ý sai (không được giảm dưới mốc trong workflow).
- Chạy thật một lượt chép từ vị trí mới: Drive thêm 2 tệp (một gói + manifest), đổi 0, mất 0. Mã chép 1 vì
  còn khoảng 1,5 MB phần nối của phiên đang chạy ở bản chờ trên ổ làm việc (`day_du=False`): đúng thiết kế
  báo đủ, lượt sau đưa lên.

## Repo công khai (20/12/2026)

- https://github.com/DungHoang1985/thuy-coi-bo-nho — công khai từ một commit gốc duy nhất; CI `kiem-thu` xanh.
- Nhánh `lich-su-rieng` trên máy giữ lịch sử phát triển cũ (có email cá nhân, mã phiên trong lời commit):
  KHÔNG BAO GIỜ đẩy lên. Chỉ đẩy `main`. Sau mỗi lần đẩy kiểm `git ls-remote origin` chỉ có `main`.
- Commit trên repo này dùng email ẩn của GitHub (đặt trong cấu hình git cục bộ của kho), không thêm dòng mã phiên.

## Đang chờ / việc kế

- Kết quả kiểm mù `0218cab` (nếu có điểm phải sửa: sửa ở repo này, không ở kho cũ).
- Đề xuất skill dùng chung «tra hội thoại cũ» đã lập phiếu PĐX, chờ chủ máy duyệt.
- Kho cũ giữ nguyên tới khi chủ máy cho dọn.
- Việc 2–5: mỗi việc thiết kế ngắn trong `docs/` được duyệt trước khi viết mã.
