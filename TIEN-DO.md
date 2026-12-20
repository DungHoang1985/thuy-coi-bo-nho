# TIẾN ĐỘ · thuy-coi-bo-nho

Viết lúc 23:59 ngày 20/12/2026 (giờ Việt Nam). Đây là ảnh chụp: phiên sau KIỂM LẠI trạng thái thật trước khi
làm tiếp — `git status`, `git log -3`, CI lần cuối trên `main` (`gh run list -L 3`), và
`python -I -X utf8 dong-bo.py --kiem` (mã thoát, báo động).

Kỹ năng nên gọi: thuy-coi-bo-nho-chay-luot, thuy-coi-bo-nho-tra-hoi-thoai, orchestration (giao việc, kiểm mù),
orca-cli, skill-creator (sửa skill), lap-pdx-skill (đề xuất skill dùng chung), security-review (trước khi đẩy
thay đổi đụng đường dẫn, ghi tệp hay dữ liệu).

## Trạng thái

| Việc (docs/KE-HOACH.md) | Trạng thái |
|---|---|
| 1. Giữ + chỉ mục hội thoại | Nhánh `sua-kiem-mu-antigravity` (PR nháp #1): đã sửa 11 điểm kiểm mù, rồi điểm của Antigravity, Helium, Duet sau `e1b9c4e` (mục dưới). Chờ CI xanh và xác nhận hẹp mới trước khi gộp. |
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

## Lượt sửa sau `e1b9c4e` (20/12/2026): Antigravity xác nhận hẹp, Helium, Duet, phản biện

- Antigravity (CHƯA DUYỆT, 1 nặng 1 vừa 2 nhẹ): so cỡ đã thấy cả khi chưa băm (`_giu_nguon`,
  `Kho.doi_chieu`); `_don_lam` chạy đầu lượt, lỗi xóa từng tệp chỉ thành cảnh báo; dựng lại vẫn ghi phần đọc
  được; `trang-thai.json` đọc qua `duong_dai`, hỏng hay không phải đối tượng thì ghi lại.
- Helium (0218cab): đã có từ trước: 1 (hết chỗ đi tiếp), 4 (băm kho một lần), 16b (khóa dùng with).
  Sửa: 5 gói lệch băm tên không vào dựng lại hay khôi phục; 6 ghi đè cùng cỡ lúc đọc thì không lưu;
  7 tên lạ trong `goi/` báo `tep_la`; 8 `--chi-muc` mã 1 khi bản lưu cũ vắng/hỏng/cụt; 10 bool không là số;
  12 hai MANIFEST.json là gói lỗi; 16c lịch Orca lỗi có cảnh báo.
- Duet (PR #1) và phản biện 9ed1bc8: bản chờ mồ côi chỉ thu hồi khi chính nội dung đã có trong gói tốt trên
  Drive (so tới hết dòng cuối chỉ khi có ít nhất một dòng và không phải dữ liệu zstd) hoặc là tiền tố byte phần
  đã ghi nhận của một bản chờ còn trong danh mục (không so với nguồn sống), không thì giữ và báo `cho_mo_coi`;
  `.jsonl.zst` cụt đã đứng yên 10 phút được lưu nguyên byte, `--kiem` báo `nen_cut`; đích dựng lại khác ổ bị
  từ chối sớm; README ghi khoảng chờ 1%.
- Chặn lỗi lặp «phép thử xanh khi gỡ mã bảo vệ»: `cong-cu/dot_bien.py` (bước CI) gỡ 26 phần mã bảo vệ trên
  bản sao, ca thường tương ứng phải trượt (34 đột biến). Mốc ca cố ý sai lên 159.
- `nen_cut` đọc từ bảng `nen_cut` của danh mục (ghi lúc chép), không giải nén mọi .zst mỗi lượt. Ghi đè cùng cỡ
  được so lại nội dung trước khi báo (NTFS cập nhật mtime lúc đóng tệp). `tep_la`, `nen_cut`, `cho_mo_coi`
  vào nhóm «cần xử lý tay» (`can_xu_ly_tay`, `--kiem` in cách gỡ).
- Không đổi: lượt đầu sau nâng cấp danh mục đời 1 vẫn chụp tạm tệp cũ một lần (tránh phải đọc gói trước khi
  chụp nguồn). Helium 3, 9, 11, 13–15, 17–20 không nằm trong danh sách ưu tiên; 3, 11, 19 đã sửa ở lượt Neon.
- Sau khi mất danh mục, bản chờ cũ mà nội dung chưa có trên Drive và nguồn đã mất thành mồ côi: `--kiem` báo
  `cho_mo_coi` tới khi người dùng đối chiếu rồi xóa tay (cố ý: không tự xóa thứ chưa chứng minh đã lưu).

## Đang chờ / việc kế

- Antigravity đã nêu 6 điểm vừa và 5 điểm nhẹ. Đã bổ sung `test_sua_kiem_mu.py` cùng 17 ca đảo kỳ vọng.
  Hai phiên bản cho ca nghỉ 11 phút tạo lần lượt 11 và 2 gói sau 2 giờ. Đo lại bằng `cong-cu/do_dung_luong.py`.
- Kiểm tra SHA nhánh PR, kết quả `gh pr checks`, báo cáo xác nhận hẹp và số liệu lượt chép trước khi gộp.
  Xem `day_du` trong trạng thái chép, kể cả khi mã thoát là 0.
- Đề xuất skill dùng chung «tra hội thoại cũ» đã lập phiếu PĐX, chờ chủ máy duyệt.
- Kho cũ giữ nguyên tới khi chủ máy cho dọn.
- Việc 2–5: mỗi việc thiết kế ngắn trong `docs/` được duyệt trước khi viết mã.
