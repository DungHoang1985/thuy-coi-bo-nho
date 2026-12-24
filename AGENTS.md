# AGENTS.md · Quy tắc dự án thuy-coi-bo-nho

Bản gốc quy tắc dự án cho mọi tác tử (Claude Code, Codex, Antigravity/Gemini). `CLAUDE.md` và `GEMINI.md`
chỉ trỏ về tệp này. Quy tắc chung của chủ máy (cách làm việc, kiểm chứng, không chiếm màn hình…) nằm ở tệp
hướng dẫn cấp máy của từng tác tử; tệp này KHÔNG chép lại, chỉ ghi phần riêng của dự án.

## Mục tiêu và phạm vi

Dự án là việc nâng cấp bộ nhớ cho trợ lý điều phối (5 việc, chi tiết ở `docs/KE-HOACH.md`):

1. Giữ và lập chỉ mục hội thoại: đóng gói hội thoại gốc (`.jsonl`, `.jsonl.zst`) lên Google Drive, chỉ mục lời
   người dùng để tra theo từ khóa và ngày (hướng C, `docs/THIET-KE-HUONG-C.md`).
2. Đổi bàn giao theo ngày sang hồ sơ theo dự án/việc.
3. Gọt tệp nhớ chính thành mục lục dưới 25 KB.
4. Hook `UserPromptSubmit`: báo giờ và phản xạ cụm từ ra đường dẫn tệp.
5. Sổ bài học riêng, đếm lặp.

Xem tiến độ ở `TIEN-DO.md`. Mỗi việc mới phải có thiết kế ngắn trong `docs/`
được bên soát duyệt rồi mới viết mã.

## Mô hình đe dọa

Công cụ cá nhân, một người dùng trên máy riêng. Ngoài phạm vi: kẻ tấn công cục bộ cố tình đặt liên kết hay
chiếm thư mục làm việc. Trong phạm vi: máy tắt giữa chừng, ghi chen, Drive đồng bộ chậm, hai lượt chạy cùng
lúc, hết chỗ ổ. Chi tiết ở `README.md` mục «Mô hình đe dọa».

## Bất biến (không được phá)

- **Báo đủ.** `day_du=True` chỉ khi tập dữ liệu danh mục yêu cầu trừ tập đã xác minh trong gói là rỗng, danh
  mục đáng tin và không có lỗi. Không suy ra «đủ» từ cỡ tệp hay việc ghi đầu ra thành công. Chép, kiểm, khôi
  phục, dựng lại dùng chung một phép đối chiếu (`goi.Kho`). Còn phiên `codex/` vắng (không phải đã chuyển sang lưu trữ) chưa xác nhận tay thì không
  bao giờ `day_du=True`: trạng thái là `du_tru_codex_vang` (`docs/THIET-KE-NGUON-VANG.md`).
- **Drive chỉ thêm.** Chỉ TẠO tệp mới trên Drive. Không mở tệp đã có để ghi, không cắt, không thay, không đổi
  tên đè, không xóa. Ngoại lệ duy nhất: tệp tạm `.bo-nho-tam-<uuid>.tam` do chính công cụ tạo và ghi trong
  nhật ký. Phép thử `test_kho_drive.py::test_ma_khong_co_thao_tac_pha` quét mã để giữ luật này.
- **Không mất lời người dùng trong chỉ mục.** Lọc thừa lời tác tử còn hơn lọc mất lời người dùng (`loc.py`).
- **KHÔNG BAO GIỜ đưa lên repo:** dữ liệu hội thoại (kể cả trích đoạn thật làm mẫu thử), danh mục, chỉ mục,
  gói, bản chờ, nhật ký chạy, đường dẫn tuyệt đối cá nhân (thư mục nhà, tên tài khoản máy), email, mã phiên,
  khóa hay token. Mẫu thử phải là câu tự đặt. Repo này CÔNG KHAI: một mẫu thật lọt vào là lộ hội thoại.
  `.gitignore` chặn `*.db`, `*.jsonl`, `*.tar.*`, thư mục làm việc và cấu hình máy.
  Đọc `git diff --cached` trước mỗi commit và trước mỗi lần đẩy. Trước khi đẩy, đọc cả
  `git log -p <mốc đã công bố>..HEAD` để kiểm từng commit, kể cả nội dung đã xóa.
  Bắt buộc dùng hook `pre-push` và trình quét ngoài kho theo mục «Quét riêng tư trước khi đẩy»
  trong README. Dừng nếu thiếu hoặc lỗi, không bỏ qua hook.
- Lệnh đồng bộ chỉ đọc cleanupPeriodDays. Riêng cai_hook.py --cau-hinh-chung khi cài/gỡ có thể ghi ~/.claude/settings.json sau khi sao lưu và kiểm băm.

## Kiểm thử

- Bộ đủ (`pytest` toàn bộ, gồm các ca cố ý sai) chạy trên GitHub Actions (`.github/workflows/kiem-thu.yml`,
  windows-latest và ubuntu-latest, Python 3.14). Trên máy chỉ chạy phép thử nhanh cho đúng phần vừa sửa.
- Mỗi bất biến hay phép kiểm mới có ít nhất một ca cố ý sai, và ca đó phải trượt khi bỏ phần mã bảo vệ.
- Xong việc = CI xanh đúng SHA vừa đẩy (`gh pr checks` hoặc lần chạy trên `main`).

## Quy trình soát

1. Thiết kế ngắn (`docs/THIET-KE-*.md`) được bên soát duyệt TRƯỚC khi viết mã.
2. Kiểm mù khác hãng bên viết theo bảng vai của Thủy Còi. Khi Codex viết, Claude phiên sạch
   hoặc Duet soát. Khi Claude viết, Codex soát.
   Bên soát chỉ nhận repo, SHA, phạm vi diff; không nhận lập luận của bên viết.
3. Sửa theo kiểm mù, rồi xác nhận hẹp trên SHA mới. GitHub yêu cầu PR vào `main`, kể cả với quản trị viên.
   Chỉ Thủy Còi gộp bằng `gop_pr.py` khi có kết luận DUYỆT và CI xanh đúng SHA hiện tại,
   đủ phê duyệt bắt buộc. Sửa lỗi NẶNG trước khi gộp, ghi nợ lỗi VỪA theo luật chung.
4. Lỗi gặp lần hai thì chặn bằng phép thử hay kiểm trong mã, không chỉ ghi lưu ý.

## Tiêu chí xong (cho một việc)

- Thiết kế đã duyệt; mã và phép thử có ca cố ý sai; CI xanh đúng SHA; kiểm mù DUYỆT.
- Chạy thật một lượt trên máy (qua hàng đợi máy của chủ máy): với việc 1, so băm mọi tệp Drive trước và sau,
  yêu cầu 0 đổi, 0 mất (`cong-cu/kiem_tang_them.py --chay`).
- `TIEN-DO.md` cập nhật.

## Bàn giao

`TIEN-DO.md` là tệp bàn giao: mở đầu bằng ngày giờ viết, dặn phiên sau kiểm lại trạng thái thật (git, CI,
`dong-bo.py --kiem`) trước khi làm tiếp, có dòng «Kỹ năng nên gọi». Quyết định của chủ máy ghi ở dạng
tóm tắt, không chép nguyên văn hội thoại.

## Skill của dự án

Đọc tệp `SKILL.md` tương ứng trước khi làm việc thuộc phạm vi đó (mọi tác tử, kể cả Codex và Antigravity):

| Skill | Khi nào dùng |
|---|---|
| `.claude/skills/thuy-coi-bo-nho-chay-luot/SKILL.md` | Chạy lượt chép, kiểm, khôi phục; đọc mã thoát; xử lý báo động |
| `.claude/skills/thuy-coi-bo-nho-tra-hoi-thoai/SKILL.md` | Tra lại hội thoại cũ theo từ khóa hoặc ngày, đọc bản gọn |

Dùng skill chung từ danh sách kỹ năng cấp máy của tác tử. KHÔNG chép vào repo,
KHÔNG sửa bản dùng chung qua thư mục kỹ năng của tác tử hoặc qua liên kết.

## Bố cục

| Tệp | Vai trò |
|---|---|
| `dong-bo.py` | Lệnh chính: chép, kiểm, khôi phục, dựng lại chỉ mục, kiểm giữ phiên |
| `goi.py` | Gói bất biến `.tar.zst` + manifest, danh mục, bản chờ, phép đối chiếu `Kho` |
| `an_toan.py` | Thao tác tệp an toàn trên Drive (tạo độc quyền, đổi tên không đè, nhật ký tệp tạm) |
| `chi_muc.py`, `loc.py`, `tra.py` | Chỉ mục SQLite FTS, luật lọc lời người dùng, lệnh tra |
| `chung.py` | Cấu hình đường dẫn (`CauHinh`), chuẩn hóa chữ, giờ Việt Nam |
| `cau_hinh_claude.py` | Chỉ đọc `cleanupPeriodDays` |
| `nho_chung.py` | Phần chung việc 2–5: ghi an toàn, sổ dòng chỉ thêm, nguồn kiểm được |
| `cong-cu/ho_so.py`, `cong-cu/chep_nho.py` | Hồ sơ theo việc (việc 2); sao lưu thư mục nhớ của bot lên Drive |
| `cong-cu/bai_hoc.py` | Sổ bài học có đếm lặp (việc 5) |
| `cong-cu/` | Đo dung lượng, chạy thật một lượt kẹp giữa hai lần băm Drive, kiểm riêng tư, đột biến |
| `test_*.py` | Phép thử và ca cố ý sai |
| `docs/` | Kế hoạch, thiết kế, các cách đã bác |
