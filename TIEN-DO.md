# TIẾN ĐỘ · thuy-coi-bo-nho

Viết lúc 23:30 ngày 20/12/2026 (giờ Việt Nam). Đây là ảnh chụp: phiên sau KIỂM LẠI trạng thái thật trước khi
làm tiếp — `git status`, `git log -3`, CI lần cuối trên `main` (`gh run list -L 3`), và
`python -I -X utf8 dong-bo.py --kiem` (mã thoát, báo động).

Kỹ năng nên gọi: thuy-coi-bo-nho-chay-luot, thuy-coi-bo-nho-tra-hoi-thoai, orchestration (giao việc, kiểm mù),
orca-cli, skill-creator (sửa skill), lap-pdx-skill (đề xuất skill dùng chung), security-review (trước khi đẩy
thay đổi đụng đường dẫn, ghi tệp hay dữ liệu).

## Trạng thái

| Việc (docs/KE-HOACH.md) | Trạng thái |
|---|---|
| 1. Giữ + chỉ mục hội thoại | Nhánh `sua-kiem-mu-antigravity` (PR nháp #1): đã sửa 11 điểm kiểm mù, rồi 4 điểm xác nhận hẹp trên `e1b9c4e` (1 nặng, 1 vừa, 2 nhẹ). Chờ CI xanh và xác nhận hẹp mới trước khi gộp. |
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
  KHÔNG BAO GIỜ đẩy lên. Lần sửa kiểm mù chỉ đẩy nhánh PR được giao từ `main` công khai. Kiểm tra các nhánh từ xa sau khi đẩy.
- Commit trên repo này dùng email ẩn của GitHub (đặt trong cấu hình git cục bộ của kho), không thêm dòng mã phiên.

## Xác nhận hẹp `e1b9c4e` (Antigravity: CHƯA DUYỆT, 20/12/2026) — đã sửa trên nhánh

- NẶNG: tệp bị cắt sau lượt chưa kịp băm (hết chỗ, khóa tệp) vẫn báo đủ. Nay so cỡ đã thấy trong danh mục cả
  khi chưa có băm (`_giu_nguon` và `Kho.doi_chieu`); danh mục giữ cỡ cũ, `nguon_lech`, mã khác 0.
- VỪA: `_don_lam` chạy đầu `_dong_goi`, trước khi đo chỗ trống và trước nhánh Drive vắng.
- NHẸ: `dung_lai_chi_muc` vẫn ghi phần đọc được khi có `loi_doc` (cờ `da_ghi_ra`, `day_du=False`);
  `trang-thai.json` đọc qua `duong_dai` và bỏ qua nội dung không phải đối tượng.
- Không đổi: lượt đầu ngay sau nâng cấp danh mục đời 1 vẫn chụp tạm tệp cũ một lần. Muốn tránh phải đọc gói
  trên Drive trước khi chụp nguồn, trái nguyên tắc «chụp trước khi đụng Drive»; chỉ tốn chỗ một lượt.
- 7 ca hồi quy mới trong `test_sua_kiem_mu.py`, mỗi ca có đối chứng cố ý sai; mốc CI lên 127.

## Đang chờ / việc kế

- Antigravity đã nêu 6 điểm vừa và 5 điểm nhẹ. Đã bổ sung `test_sua_kiem_mu.py` cùng 17 ca đảo kỳ vọng.
  Hai phiên bản cho ca nghỉ 11 phút tạo lần lượt 11 và 2 gói sau 2 giờ. Đo lại bằng `cong-cu/do_dung_luong.py`.
- Kiểm tra SHA nhánh PR, kết quả `gh pr checks`, báo cáo xác nhận hẹp và số liệu lượt chép trước khi gộp.
  Xem `day_du` trong trạng thái chép, kể cả khi mã thoát là 0.
- Đề xuất skill dùng chung «tra hội thoại cũ» đã lập phiếu PĐX, chờ chủ máy duyệt.
- Kho cũ giữ nguyên tới khi chủ máy cho dọn.
- Việc 2–5: mỗi việc thiết kế ngắn trong `docs/` được duyệt trước khi viết mã.
