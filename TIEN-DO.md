# TIẾN ĐỘ · thuy-coi-bo-nho

Viết lúc 10:25 ngày 22/12/2026 (giờ Việt Nam). Đây là ảnh chụp: phiên sau KIỂM LẠI trạng thái thật trước khi
làm tiếp — `git status`, `git log -3`, CI lần cuối trên `main` (`gh run list -L 3`), và
`python -I -X utf8 dong-bo.py --kiem` (mã thoát, báo động).

Kỹ năng nên gọi: update-config (việc 4), thuy-coi-bo-nho-chay-luot, thuy-coi-bo-nho-tra-hoi-thoai, orchestration (giao việc, kiểm mù),
orca-cli, skill-creator (sửa skill), lap-pdx-skill (đề xuất skill dùng chung), security-review (trước khi đẩy
thay đổi đụng đường dẫn, ghi tệp hay dữ liệu).

## Lớp báo động hằng ngày ngày 22/12/2026

Từ `f4cfcbd`, sửa theo kiểm toán: dong-bo sập mà lịch vẫn báo đạt, script sập thì im lặng, phiên đang ghi bị báo mất
dữ liệu, sổ bài học và cỡ MEMORY.md không ai kiểm hằng ngày. Xem README mục «Lượt hằng ngày». Sau khi gộp phải đặt
hai dòng precheck trong đó cho lịch sao lưu và một lịch thứ hai. Nợ:

- «Đủ» chỉ nói bản trên ổ Drive cục bộ, chưa nói đã lên mây. Hướng: đọc luồng phụ `user.drive.md5`, phải thử với tệp đang chờ tải.
- Nguồn bị cắt: khôi phục trả bản mới nhất là bản cụt mà không liệt kê bản dài hơn ở gói cũ; `nguon_lech` không có lệnh xác nhận.
- Chưa có lệnh khôi phục gói nhớ. `chep_nho` chưa báo khi cả `memory/` biến mất hay MEMORY.md rỗng.
- `mat_duoi_dang_ghi`, `mat_chua_luu` (nay gồm cả phần ghi thêm đã thấy rồi mất) không có lệnh xác nhận, nên báo mãi.
- Dấu nhịp có ghi số phiên Codex vắng (`codex_vang`) nhưng chưa báo khi số này tăng đột ngột.
- `--xem-nhip` sập mã 1 khi dấu nhịp thiếu giờ; dòng precheck vẫn đổi thành «gọi AI».
- Danh mục `danh-muc-2.db` chưa có bản sao ngoài ổ làm việc.

## Trích đoạn làm chứng (PR #19) ngày 22/12/2026

`ho_so.py kiem` từng báo «không có» cho trích đoạn có thật trong phiên Orca. Nay so trên chữ thô của tệp phiên gốc,
khớp thì luôn là «chưa rõ người gõ», xem phần chung 3 của `docs/THIET-KE-CHUNG-2-5.md`. Bản đầu của PR thử tách lời người
khỏi lời máy trong cùng một tin: đã bỏ vì kiểm mù vẫn tìm ra câu ghép được nhận. Kèm hai nợ nhẹ của `--kiem`:
nhắc khi phiên Codex chưa lưu phần mới, không sập vì tên tệp không hợp lệ UTF-8.

## Xử lý lượt dở sau PR #15 ngày 22/12/2026

Từ `a5df58f`, bổ sung chép khác ổ và khôi phục khi dừng giữa hai tên tệp. Xem README mục
`bo-do` để xử lý mã 1. Khi còn chủ đề chưa dời, giữ mốc để có thể chạy lại. Lệnh `lap` kiểm
thư mục memory trước khi ghi. Bộ thử dùng dữ liệu giả, gồm cả trường hợp ghi chen trước khi gỡ nguồn.
Chỉ cho phép thêm đúng `chu_de.unlink()` trong `bo_do`. Kiểm lại CI hai hệ với ngưỡng 706 ca
cố ý sai và kết luận kiểm mù đúng SHA trước khi gộp.

## Bốn điểm nhẹ sau PR #14 ngày 22/12/2026

Từ `40e4ca0`, tái hiện trên dữ liệu giả rồi thêm 9 cặp ca thường và cố ý sai ở `test_no_pr14.py`.
`bo-do` dời chủ đề khớp chứng từ và không được nhắc trong MEMORY.md vào sao-luu, giữ tệp khác
và hướng dẫn đối chiếu. Nếu khác ổ đĩa, cần sao lưu thủ công vì đổi tên không đè có thể thất bại.
Đóng gói báo lỗi tên ngoài UTF-8 và vẫn xử lý tệp tốt. Hook quét thông điệp commit và thẻ lồng nhau.
Khi đẩy nhánh mới tới URL hoặc remote chưa có nhánh theo dõi, dùng mốc origin/main đã fetch
để loại lịch sử công khai. Thiếu cả mốc này thì quét toàn bộ. Quét tĩnh Drive vẫn nhận diện
phương thức như update và execute theo tên. Kiểm lại CI hai hệ và kết luận kiểm mù trên SHA mới.

## Trả nợ nhẹ PR #12 và PR #13 ngày 22/12/2026

Đối chiếu mã thật toàn bộ 11 điểm NHẸ Duet nêu sau PR #12 (7 điểm) và PR #13 (4 điểm) trên nhánh riêng từ `9757265`:

- **PR #12 NHẸ 1** (`cong-cu/kiem_rieng_tu.py`): đã sửa — `truoc_day` kiểm `git cat-file -t <moi>^{}`, chỉ nhận `commit` (kể cả tag trỏ tới commit), chặn `blob`/`tree` và báo loại đối tượng.
- **PR #12 NHẸ 2** (`cong-cu/kiem_rieng_tu.py`): đã sửa — bắt `CalledProcessError` ở `cat-file`/`rev-list` (force-push khi máy thiếu commit cũ của remote), in hướng dẫn `git fetch <remote>` và trả mã 1, không traceback.
- **PR #12 NHẸ 3** (`test_kho_drive.py`): đã sửa phần gán lại `_HAM`/`open`/`getattr` và bí danh mô-đun theo tầm vực (`Name(Store)`, `arg`, `ExceptHandler`, gồm tuple, `for`, tham số mặc định, `with...as`, `AnnAssign`); xóa `remove`/`replace` thừa khỏi `_PHUONG_THUC`; duyệt tường minh các callback/hàm cục bộ hợp lệ trong `CHO_PHEP`. Giới hạn AST không biết kiểu lúc chạy của `_PHUONG_THUC` là đặc tính quét tĩnh (đã có lớp chặn lúc chạy).
- **PR #12 NHẸ 4** (`goi.py`, `dong-bo.py`): đã sửa — đưa `nguon_vang` và `danh_muc_trong` vào `XU_LY_TAY` kèm gợi ý `--xac-nhan-vang` / `--da-doi-chieu-lich-su`, nên `--kiem` in hướng dẫn và `dung_lai_chi_muc` xếp vào `can_xu_ly_tay`.
- **PR #12 NHẸ 5** (`dong-bo.py`, `test_kho_drive.py`): đã sửa — thêm ca thử kiểm đối số dòng lệnh và gọi `--da-doi-chieu-lich-su` qua `dong-bo.py`.
- **PR #12 NHẸ 6** (`.github/workflows/kiem-thu.yml`): PR #13 đã thay chú thích cũ của PR #11; PR này tiếp tục cập nhật chú thích và mốc `TOI_THIEU` lên 678 (Windows) / 679 (Linux) khớp 11 ca cố ý sai mới.
- **PR #12 NHẸ 7** (`cong-cu/kiem_tang_them.py`): đã xác minh trên Windows Python 3.14 rằng `Path("\\\\?\\...").resolve()` không khớp đường dẫn ngắn; đã sửa bằng `_bo_tien_to`/`_chuan_duong` cho nhật ký tệp tạm và đích Drive.
- **PR #13 NHẸ 1** (`loc.py`): giữ nguyên thiết kế luật 12, không sửa mã — chỉ mục thật hiện còn ở luật 11 (0 tin khớp `_TIEU_DE_WORKER`), bản ghi `cli`/`codex` từ `orca terminal send` không có trường cấu trúc chỉ nguồn gửi Orca, lọc không điều kiện sẽ vi phạm bất biến «lọc thừa tác tử còn hơn mất lời người dùng» và đảo ngược VỪA 2 của PR #13; tin `cli`/`codex` vốn đã không làm được chứng từ `phien:`. Theo dõi: đếm lại trên chỉ mục thật sau lượt `--chi-muc` đầu tiên chạy luật 12.
- **PR #13 NHẸ 2** (`cong-cu/goi_nho.py`, `README.md`): đã sửa — thêm lệnh `bo-do --that ... [--lam-viec ...]`, chỉ xóa `.cho` khi `MEMORY.md` còn nguyên đúng bản sao lưu (khác thì từ chối, buộc đối chiếu tay), ghi chú nếu còn chủ đề đã tạo trước khi dừng; cập nhật `README.md` và `CHO_PHEP`.
- **PR #13 NHẸ 3** (`chi_muc.py`): đã sửa — phát hiện tên tệp chứa surrogate không phải UTF-8 trong `cap_nhat`, đưa vào `loi_doc` với tên đã làm sạch để không hỏng cả lượt và các tệp hợp lệ vẫn vào chỉ mục; làm sạch `_ma`.
- **PR #13 NHẸ 4** (`.github/workflows/kiem-thu.yml`): đã thêm `--durations=20` vào bước `pytest` trên CI (Windows + Ubuntu) để ghi nhận chính xác các ca chậm nhất trên Windows.

Bổ sung 11 ca cố ý sai và 12 đột biến mới (`dot_bien.py`, tổng 346 đột biến). Chưa áp thật, không đụng thư mục bot.

## Kiểm toán lõi từ f745cb0 ngày 22/12/2026

Đối chiếu mã xác nhận cả sáu phát hiện. Nhánh tra-no-kiem-toan-loi xử lý các điểm sau.

- VỪA 3 thay nửa UTF-16 lẻ bằng U+FFFD khi đọc JSON, giữ nguyên tệp gốc.
- VỪA 2 chỉ lọc tiêu đề soát trong phiên worker. Luật 12 sẽ quét lại khi đủ bản.
- VỪA 4 nguồn phien phải có dấu người dùng theo bộ lọc và không phải đoạn dán, cả ở SQLite
  lẫn tệp gốc. Tin CLI, Orca, Codex thiếu dấu này vẫn tra được nhưng không đủ chứng minh quyết định.
- VỪA 5 thêm mốc chờ, lap --tiep, kiểm chủ đề mồ côi và thử lại khi tệp cuối bận.
- Nợ đích đối chiếu tên và ID bot.json với danh sách Orca, chặn tên nhập nhằng.
- VỪA 6 chặn ghi trong toàn gốc Drive ở cả ghi chung và chép nhớ.
- Phần riêng tư của loc.py thay tên máy viết cứng bằng thư mục nhà lúc chạy. Máy quét nhận
  thêm đường dẫn dùng lớp ký tự và dấu chấm thoát trong biểu thức chính quy. Không đổi lịch sử Git.

Đã cập nhật theo main f1133ed và bổ sung đột biến cho chi_muc.py, loc.py.
Đã thử hẹp trên dữ liệu giả. Chờ CI và Duet kiểm mù đúng SHA. Chưa áp thật. Nợ định dạng
hậu tố nguồn và thử --fact= trên Orca thật vẫn còn. Các điểm kiểm toán khác thuộc phần riêng.

## Kiểm toán tại f745cb0 · nhánh tra-no-kiem-toan-thu

Đã đối chiếu và sửa VỪA 7–13. Có lệnh xác nhận kèm nhật ký, danh sách lời gọi được duyệt,
ca thử chốt an toàn và cấu hình chung, hook riêng tư tùy chọn, kiểm chứng từ tệp tạm và mốc
trước đột biến. PR #12 đã gộp vào main. Chưa cài hook, chưa chạy trên dữ liệu thật.
Lịch sử Git giữ nguyên, chờ chủ kho quyết định về email cũ.

## Trả nợ nhẹ trên nhánh tra-no-nhe ngày 22/12/2026

- Đã cập nhật theo main `08b3e4b` và xử lý một VỪA, ba NHẸ của Duet trên PR #10. Thử dòng
  thừa cuối tệp sau lần forget đầu, lần cuối và khi hậu kiểm. Kiểm nháp từ chối hậu tố nguồn
  mới. README giải thích vì sao bản cuối dùng nguyên nháp đã duyệt. Chạy riêng đột biến bỏ
  so số dòng cho từng đường gọi và đột biến cho phép hậu tố mới trong nháp. Ngưỡng ca cố ý
  sai là 624 trên Windows và 625 trên Linux.
- Sau soát Muse trên `5e869b3`, đã xử lý cả năm điểm VỪA. Khi gỡ theo băm, chỉ nhận
  tên Python theo mẫu (python, python3, python3.14 và các biến thể có đuôi .exe hoặc
  hậu tố t sau số phiên bản). Vẫn cần kiểm tra đường dẫn hiển thị vì tên không xác minh
  nội dung tệp thực thi. Đã thử đường dẫn tương đối, tên gần giống, đổi đích và hai nhóm.
- Quét tên riêng không phân biệt hoa thường, chặn cả tên trần của liên kết và gitlink.
  Thử quét nội dung tệp tên có dấu và tên chứa LF (chỉ Linux). Nhật ký nhóm trùng phải
  giữ đủ mã dòng và đếm theo lệnh. Thêm 11 đột biến và 13 ca cố ý sai chung, Linux thêm một ca.
- Ba điểm NHẸ của lượt soát thêm còn để sau. Bổ sung báo lỗi ghi nhật ký kèm số lượt và
  thử tệp đã tồn tại, dịch lỗi thiếu Orca và thử thêm thông báo, thử liên kết thư mục
  cùng đích con trong Drive. Không chạy trên bot thật trong lượt này.

- PR #8 và mục 3 trước khi áp của PR #6. Tên gần khớp chỉ hiện hướng dẫn chép đúng tên.
  Dòng mở đầu bằng dấu gạch dùng `--fact=<nguyên dòng>`. Đã thử Orca tới bước báo tên bot
  không tồn tại và đối chiếu các dòng còn lại bằng bot giả. Còn thử trọn lệnh trên bot thử
  tách biệt trước khi áp thật. Lượt này không ghi vào bot nào.
- Mục 4 trước khi áp và mục 6 còn lại của PR #6. Trong `sao-luu/`, mỗi lệnh có tệp
  `MEMORY-*.forget-<i>.json` ghi mã dòng của bản sao và tổng số lượt. `xong=false` nghĩa là
  chưa rõ kết quả, `true` chỉ xác nhận lệnh thành công. Khi dừng, xem lượt i/N, đối chiếu
  bản sao, chủ đề và tệp hiện tại trước khi tiếp tục. Không tự chạy lại. Lỗi chỉ hiện mô tả
  từ danh sách cho phép, mã thoát nếu có hoặc thời gian chờ.
- Mục 3 và 5 còn lại của PR #6. Đã chặn khao-sat/ và memory/ kể cả đường dẫn có dấu,
  thêm ca và đột biến cho thư mục lồng, Drive, liên kết tệp chính và mất lõi trước khi ghi.
- Nhẹ 2 của hook. Khi đổi đường dẫn, chạy `--go`, kiểm các nhóm in ra rồi thêm
  `--bam-go <băm>` nếu đúng. Băm gắn với đích và toàn bộ cấu hình. Nhóm lạ, trùng vẫn dừng.
- Mục 4 còn lại của PR #6 thuộc PR #10 (chứng từ hậu kiểm khi dùng nháp riêng).
  PR đó đã gộp. Các mục VỪA của PR #6 không thuộc lượt này. 4b còn chờ mẫu độc lập.
  Các mục dưới ghi lịch sử tại thời điểm soát. Chờ CI và Duet trên SHA của nhánh.

## Sau kiểm mù PR #9 ngày 22/12/2026

- Duet duyệt mã ở `b72f5db`. Điểm vừa đã xử lý bằng cập nhật nhánh theo main `29587fd`.
  Mốc CI gồm 553 ca cố ý sai từ main, 9 ca của PR #9 và 3 ca mới, tổng 565. Có 265 đột biến.
- Nhẹ 1–3 đã xử lý ở cai_hook.py và test_hook.py. So đường dẫn đã resolve, in nhóm quản lý,
  cảnh báo thiếu mốc khi cài lại và gỡ. Không suy đoán khóa rỗng nào đã tồn tại nếu mất mốc.
  Thử quy tắc Windows trên cả hai hệ, chỉ chấp nhận khác hoa thường ở lệnh Python.
- Nợ nhẹ 4 trước khi bật 4b. Chấm trên mẫu độc lập, nhất là lời nói chung về việc dở,
  pháp lý bất động sản và nhật trạch. Cân nhắc yêu cầu từ chỉ dự án để tránh gợi ý hồ sơ khi
  chỉ hỏi kiến thức hoặc viết bài. Kết quả 0/12 trên mẫu chỉnh bảng chưa đủ để kết luận.
- Hai nợ nhẹ PR #8 trong goi_nho.py. Dòng 213–216 cần thông báo khi tên bot chỉ khác dạng
  Unicode (NFC/NFD hay khoảng trắng), hướng dẫn chép đúng tên và giữ nguyên chốt so khớp trước
  khi gọi forget. Dòng 224 còn phải thử `--fact=<nguyên dòng>` khi dòng bắt đầu bằng dấu gạch
  trên bot thử, xem thêm mục nợ việc 3. Chưa đổi cách truyền đối số.

## Việc 4 ngày 21/12/2026

- Duet duyệt `b3af3d6`, PR #7 đã gộp tại `13dab27`. Bản này chỉ quản lý UserPromptSubmit,
  nên cài thành công vẫn thiếu SessionStart. Nhánh `viec-4-cai-hai-hook` quản lý cả hai cho bot đích.
  Chạy lại lệnh cài từ đúng bản mã ổn định sau khi duyệt. Chưa cài bản sửa. Khi đổi hẳn đường dẫn
  Python hay kho vẫn dừng như nợ bên dưới, chỉ bỏ qua khác biệt hoa thường của lệnh Python trên Windows.
- Bổ sung thử nâng cấp, gỡ, mốc cấu hình hỏng, mốc giờ thiếu múi giờ và ghi chen vào mốc.
  Mốc CI 532 ca cố ý sai và 246 đột biến. Hai đột biến mốc giờ của Duet có ca riêng.
- Bảng thật ngoài kho gồm 29 cụm và 11 tệp. Đo 200 lượt gần nhất, chèn 13 (6,50%), chấm tay cả 13,
  nhầm 1 (7,69%). Chưa đề xuất bật 4b. Đo lạnh 50 KiB với bảng này 116,7 ms.
  Phiếu chấm và script đo ở thư mục giao việc riêng, không đưa dữ liệu thật vào kho.
- Đo lại 4b sau khi yêu cầu cụm chỉ rõ dự án thay cho tên sản phẩm đứng riêng. Giữ 29 cụm,
  11 tệp và mã thống kê. So hai bảng trên cùng 200 lượt, chỉ lượt bản tin hết chèn.
  Bản mới chèn 12/200 (6%), đối chiếu phiếu chấm cả 12, nhầm 0/12 (0%). Đo lạnh 110 ms.
  Mẫu đã dùng để chỉnh bảng, chưa có kiểm chứng độc lập. Chưa bật 4b. Thêm ca bản tin tự đặt
  kèm câu hỏi dự án và đột biến bỏ phần đầu cụm. Mốc CI 533 ca cố ý sai và 247 đột biến.

- Duet DUYỆT `0826d3c` (0 nặng, 1 vừa, 3 nhẹ). Vừa đã bổ sung trong test_hook.py và dot_bien.py
  cho băm bản sao, nhóm lạ và trùng, ghi chen cấu hình, NUL và mã phiên trống. Cùng sửa nhẹ 1,
  thêm tổng cộng 9 ca cố ý sai và 8 đột biến (mốc 524 và 239).
- Nhẹ 1 đã sửa trong nhac.py. Mốc hỏng được thay theo băm cũ, khóa bận hay lỗi ghi vẫn có giờ
  sau khi đầu vào đã qua lọc, không báo khoảng cách. Nhẹ 3 đã ghi các bước sao lưu và gỡ tay
  SessionStart trong docs/THIET-KE-VIEC-4.md.
- Nợ nhẹ 2 ở cai_hook.py. Khi đổi Python hoặc chuyển repo, --go dừng nếu nhóm khác mẫu lúc chạy.
  Giữ chốt từ chối nhóm lạ để tránh gỡ nhầm. Trước khi chuyển nên gỡ bằng bản cài cũ.
  Còn thiết kế bước hiển thị và xác nhận đúng nhóm theo băm khi đường dẫn cũ không còn.

- Đối chiếu [Hooks reference](https://code.claude.com/docs/en/hooks#userpromptsubmit-input)
  ngày 21/12. «For command hooks, input arrives on stdin.» JSON gồm session_id, cwd, hook_event_name,
  prompt và có thể có trường khác. Giới hạn 64 KiB đầu vào và 50 KiB lời là lựa chọn của dự án.
- [Đầu ra](https://code.claude.com/docs/en/hooks#userpromptsubmit-decision-control) ghi
  «There are two ways to add context to the conversation on exit code 0». Văn bản thuần trong thiết kế
  vẫn đúng. Chọn JSON hookSpecificOutput.hookEventName theo sự kiện và hookSpecificOutput.additionalContext
  dạng chuỗi để kiểm được bằng máy. [SessionStart](https://code.claude.com/docs/en/hooks#sessionstart-decision-control)
  cũng hỗ trợ cách này. Bỏ decision, không trả mã 2 vì [mã 2 chặn lời](https://code.claude.com/docs/en/hooks#exit-code-2).
  [Timeout](https://code.claude.com/docs/en/hooks#timeouts) mặc định của UserPromptSubmit là 30 giây,
  ngoại lệ so với 600 giây của command thông thường. Đặt 2 giây, đồng bộ. Quá hạn thì Claude Code
  bỏ đầu ra. Dùng command và args tách rời để giữ đường dẫn.
- 4a mặc định chỉ nhắc giờ. 4b cần --phan-xa và bảng thật đã kiểm, chỉ ghi nhịp sau khi dò thành công.
  SessionStart độc lập theo quyết định bổ sung của Thủy Còi. Vị trí dự kiến và lệnh trong thiết kế.
  Chưa cài, chưa thử nạp trong bot. Sau kiểm mù Thủy Còi xin duyệt trước khi áp.
- Đo tuần tự qua cho_may.py, nạp loc 13,1 ms. Lệnh cai_hook.py --do-lanh với 50 KiB từ tiến trình mới
  mất 82,1 ms (4a), thêm --phan-xa --bang với bảng thử hai cụm mất 81,1 ms. --thu-lich-su --mau 0
  trên 200 lượt gần nhất có 0 lượt khớp với bảng thử đầu và 19 (9,5%) với bảng thử thứ hai.
  Chưa có bảng thật. Không suy tỷ lệ nhầm từ tỷ lệ chèn. Đo lại, chấm mẫu, chỉ bật 4b nếu nhầm ≤5% và được duyệt.
- CI thêm 44 ca cố ý sai và 28 đột biến. Kỹ năng đã dùng gồm orchestration và thuy-coi-bo-nho-tra-hoi-thoai.
- Bổ sung bốn tệp vào phép quét Drive. Đột biến bỏ giới hạn 64 KiB từng sống vì JSON bị cắt dở,
  nay dùng JSON hợp lệ đệm trắng tới 65.537 byte. Windows CI từng mất 311,7 ms gồm khởi động.
  Một lượt khác gồm ghi trạng thái mất 622 ms dù chưa tính khởi động. CI đo lọc và dò 50 KiB dưới
  300 ms, thử toàn lượt dưới 2 giây theo cấu hình. Lệnh --do-lanh vẫn kiểm cả khởi động dưới 300 ms
  trên máy cài (đo lại 4b với bảng thử thứ hai được 79,0 ms). Đổi mẫu đo sang 6.400 dòng để
  không bị loại cả đoạn dài, kết quả 4a 118,2 ms và 4b 125,9 ms.

## Trạng thái

| Việc (docs/KE-HOACH.md) | Trạng thái |
|---|---|
| 1. Giữ + chỉ mục hội thoại | SẴN SÀNG GỘP về mã: PR nháp #1, nhánh `sua-kiem-mu-antigravity`. Neon DUYỆT `9cfa319`, Helium DUYỆT `8173ad7` (xác nhận hẹp lần 2), CI xanh. Chạy thật 21/12 đạt: đổi 0, mất 0, lạ 0, mã 0, `day_du=True`. Gộp do chủ máy hoặc Thủy Còi quyết. |
| 2. Hồ sơ theo việc | Mã ĐÃ GỘP (PR #3, `edd6c31`; Neon + Helium DUYỆT `5335786`). Chạy thật 21/12: 2 hồ sơ thật, gói nhớ lên Drive đọc lại khớp, thử 10 câu 10/10 (tự đặt câu, chưa phải thử mù). CHƯA có lịch chạy: chờ Thủy Còi tạo automation (lệnh ở mục «Chạy thật việc 2»). |
| 3. Gọt tệp nhớ chính ≤ 25.000 byte | PR nháp #6, `viec-3-memory-gon`. Hai phiên thử độc lập đạt 20/20 cả hai bản. CI xanh tại `a3e5f04` (471 ca cố ý sai, bắt 203/203 đột biến). Xem Nợ giai đoạn trước khi áp. Bộ nhớ đã đổi sau khi chụp. Sau kiểm toán, áp sổ bài học trước, chụp lại và lập kế hoạch mới theo README, thử lại trước khi xin duyệt áp thật. Chưa đặt lịch `co`. |
| 4. Hook UserPromptSubmit và SessionStart | PR #7 đã gộp, đã cài 4a. Bản sửa cài hai nhóm đang chờ duyệt. Chưa bật 4b. |
| 5. Sổ bài học | Đã gộp PR #5 (`5ab09b6`). Giai đoạn 1, `tat` chỉ in đề nghị (mã 1), bài tắt tay vẫn tính như đang theo dõi. Giai đoạn 2 chờ kênh xác nhận độc lập. Chưa áp lên bot thật. |

## Nợ giai đoạn

### PR #12 và PR #13 · nợ NHẸ ngày 22/12/2026

- Đã đóng bằng mã + phép thử + đột biến: PR #12 NHẸ 1–7, PR #13 NHẸ 2–4 (kèm `--durations=20` trên CI).
- Còn theo dõi sau khi chạy thật: PR #13 NHẸ 1 (đếm tin khớp `_TIEU_DE_WORKER` trên chỉ mục thật sau lượt
  `--chi-muc` đầu tiên chạy luật 12; không mở rộng lọc nếu chưa có dấu cấu trúc chắc chắn).

### PR #10 · soát bổ sung tại `0ff4728` ngày 22/12/2026

- **VỪA · nguồn Orca.** Đã bảo vệ phần nguồn có sẵn trong dòng gốc. Hậu tố mới nối vẫn nhận mọi
  nguồn có chữ ngoài khoảng trắng. Xác minh định dạng, giới hạn và cách Orca ghi nguồn trước khi
  siết quy tắc để tránh bỏ qua nội dung giả dạng nguồn hoặc loại nhầm nguồn hợp lệ.
- **NHẸ · nhận diện đích.** Mốc dùng băm đường dẫn đã `resolve()`. Mô phỏng bị chặn trong cây bot.
  Nếu cần phân biệt các lần tái sử dụng cùng đường dẫn, xem xét lưu và kiểm thêm định danh bot,
  chế độ áp và cách chuyển đổi mốc cũ.

### PR #6

Việc 3, PR #6 tại `a3e5f04`. Duet DUYỆT, Neon CHƯA DUYỆT. Tổng cộng 0 NẶNG, 4 VỪA, 6 NHẸ.
Thủy Còi quyết định chỉ ghi nợ trong lượt này, kiểm lại diff và CI trên SHA mới trước khi quyết định gộp.
Các dòng dưới đây tham chiếu `cong-cu/goi_nho.py` tại SHA đã soát, trừ khi ghi tệp khác.

### PHẢI TRẢ TRƯỚC KHI ÁP LÊN BOT THẬT

1. **VỪA · Neon · dòng 119.** So `LUAT` theo chuỗi thô khiến dòng có sẵn khác khoảng trắng hoặc dạng NFD
   được thêm lần nữa rồi trượt kiểm bội số. Dùng `nc.chuan` khi xét có cần thêm luật, giữ nguyên văn dòng gốc.
2. **VỪA · Neon · dòng 224–226.** `kiem` có thể chấp nhận chuyển một phần nhóm dòng trùng.
   Đưa kiểm nhóm vào `dung` cho cả ba lệnh, xét cả chuỗi gốc và dạng chuẩn hóa khoảng trắng, NFC/NFD.
3. **NHẸ · Duet · dòng 192–194.** Orca có thể hiểu giá trị `--fact` mở đầu bằng `-` là cờ.
   Xác minh cách truyền `--fact=<nguyên dòng>` trên bot thử, kiểm lại các dòng còn lại.
   PR #8 (`2bdf475`, dòng 224) xác nhận nợ NHẸ này vẫn mở.
   **NHẸ mới · Duet · PR #8, dòng 213–216.** Khi tên chỉ khác NFC/NFD hoặc khoảng trắng Unicode,
   báo rõ khác dạng Unicode và yêu cầu chép đúng tên từ danh sách Orca. Giữ so khớp nguyên tên khi gọi.
4. **NHẸ · Duet · dòng 228–245.** Lỗi giữa lượt để lại chủ đề đã tạo và bộ nhớ thay đổi một phần.
   Ghi nhật ký riêng từng dòng đã `forget` thành công trong thư mục làm việc, báo tiến độ khi dừng để đối chiếu.

### Các điểm còn lại

1. **VỪA · Neon · dòng 165, 258.** Bổ sung ca đầu cuối cho `kiem` và `co` cùng đột biến bỏ từng lời gọi
   `kiem_co`. Thử mục lục 25.001 byte, 201 dòng, chủ đề 15.001 byte hoặc thiếu tiêu đề và `co` với 201 dòng ngắn.
2. **VỪA · Neon · dòng 175–179.** Tránh nhận ví dụ trong đoạn mã Markdown là liên kết thật, tách neo
   `#mục` trước khi kiểm đường dẫn có sẵn. Vẫn phải phát hiện liên kết hỏng trong văn bản.
3. **NHẸ · Duet · `.gitignore`, `cong-cu/kiem_rieng_tu.py`.** Chặn cả `khao-sat/` và chủ đề nháp
   `<nhap>/memory/*.md` nếu đặt nhầm trong kho, thêm ca cố ý sai.
4. **NHẸ · Neon · dòng 287–291.** Tách chế độ hậu kiểm khỏi đường dẫn chứng từ để `kiem` đọc được
   bản đã áp khi `lap` dùng `--nhap` tùy chọn. Trong lúc chờ, dùng `<lam-viec>/goi-nho`.
5. **NHẸ · Neon · dòng 219–220, 249, 293–297.** Thêm ca cố ý sai và đột biến cho thư mục lồng nhau,
   đích trong Drive, liên kết tệp nhớ và mất tệp lõi trước lần ghi cuối.
6. **NHẸ · Neon · dòng 192–194, 303–305.** Khi Orca lỗi hoặc quá giờ, báo loại lỗi, mã thoát, lượt
   `i/N` và phần thông báo đã lọc dữ liệu riêng để người vận hành biết bước dừng.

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

## Xác nhận hẹp `9cfa319` (Neon DUYỆT 2 nhẹ; Helium CHƯA DUYỆT 2 vừa 11 nhẹ) — đã xử lý trên nhánh

- VỪA 1: bản chờ .zst cụt đã ghi nhận ở bảng `nen_cut` được đưa lên kể cả khi nguồn bị dọn lúc Drive vắng;
  bản chờ .zst cụt của phiên bản cũ đưa lên khi đã đứng yên và nguồn đã mất (bản duy nhất còn lại).
- VỪA 2: bỏ hẳn phép so «tới hết dòng cuối» khi thu hồi bản mồ côi (phần đuôi có thể chưa từng được lưu,
  kể cả dòng JSON trọn thiếu «\n» hay khung zstd skippable). Chỉ còn: cả tệp trong gói tốt, tiền tố phần đã
  ghi nhận của bản chờ trong danh mục, hoặc tệp rỗng.
- Neon nhẹ 1 (bản mồ côi rỗng), nhẹ 2 (thu hồi thêm một lần trước khi đo chỗ): đã sửa, có ca thử.
- Helium nhẹ đã sửa: 3 (nhớ băm bản mồ côi trong lượt; khớp chéo khóa giữ nguyên vì so nội dung byte, khóa nào
  cũng là bản đã lưu), 4 (thiếu zstd: lỗi riêng `ThieuZstd`, không ghi nhận cụt), 5 (bản đã ghi nhận cụt không
  kiểm khung lại, hết báo lặp), 6 (hòa `luc_ns` chọn bản dài hơn), 10 (orca trả mã
  khác 0 thì cảnh báo), 11 (ghi vào trợ giúp `--kiem`: giữ khóa nên tạo thư mục và tệp khóa), 12 (bước đột
  biến có `timeout=300`, treo tính là SỐNG), 13 (`kiem_tang_them.py` báo tệp mới lạ và trả 1;
  `do_dung_luong.py` kiểm tham số).
- Helium nhẹ không đổi, có lý do: 8 nhánh xz giữ preset 6 vì `MUC_NEN` mặc định 9 mà xz 9 cần khoảng 674 MiB
  RAM khi nén, máy chủ máy thiếu RAM (nhánh này chỉ chạy khi Python thiếu zstd). 7 `tuoi_cho_giay` tính từ gói trước là cố ý, vì đó là khoảng thời gian dữ
  liệu chỉ nằm trên máy (đúng thứ cần cảnh báo). 9 hạ `dang_ghi=0` ở đường nhanh là đúng nghĩa (gói chứa trọn
  tệp hiện tại, đã so băm cả tệp) và chỉ ghi một lần, không phải mỗi lượt. 13 phần «đo dữ liệu khó nén» là việc
  đo tay của công cụ đo, không phải mã bảo vệ: để lượt bảo trì sau.
- Ca thử: 10 ca mới có đối chứng cố ý sai; bước đột biến 37 đột biến; mốc ca cố ý sai 168. Phản biện chỉ
  đọc trên 3c4d7f5: DUYỆT (2 nhẹ đã xử lý: giữ preset xz 6, thêm ca nguồn đổi sau khi ghi nhận cụt).

## Xác nhận hẹp lần 2 `8173ad7` (Helium DUYỆT, 2 nhẹ) và chạy thật (21/12/2026)

- Nhẹ 1 (thu hồi bản mồ côi so `da_luu` gộp mọi khóa): giữ nguyên, có lý do. Phép so là nội dung byte trọn tệp;
  trùng với mục của khóa nào thì byte đó cũng đã nằm trong gói tốt trên Drive.
- Nhẹ 2: `cong-cu/do_dung_luong.py` có thêm ca dữ liệu khó nén và đếm tổng byte chép vào bản chờ. Đo 5 MiB khó
  nén, nối 100 lượt: 264,8 MB chép vào `lam/cho-*` (chụp lại cả tệp mỗi lượt), 6 gói, 12,0 MB trên Drive
  (2,3 lần nguồn). Ghi để cân nhắc khi làm tối ưu; không phải lỗi mất dữ liệu.
- Chạy thật `kiem_tang_them.py --chay` qua `cho_may.py` (21/12, khoảng 02:00): CHƯA CHẠY ĐƯỢC. Lượt đứng đầu
  hàng đợi khoảng 30 phút vì RAM trống 0,9–2,4 GB (hàng đợi cần 2,5 GB), rồi Claude Code dừng tiến trình vì máy
  thiếu bộ nhớ. Lệnh chép chưa khởi động nên Drive không bị đụng.
- Chạy lại sau khi đóng bớt tác tử (RAM trống khoảng 2,5 GB): Drive trước 3.057 tệp, sau 3.059 (thêm một gói
  và manifest), đổi 0, mất 0, lạ 0, mã chép 0, `day_du=True`, 18 tệp vào gói, khoảng 4,8 MB, 47 giây.
- Bài học: đo hay thử trên ổ D thì dùng `tempfile.TemporaryDirectory(dir=<thư mục con của dự án hay
  D:/orca-migration>)`, không tạo hay xóa thư mục ngay dưới gốc `D:/` (Claude Code chặn `rmdir` ở đó).

## Thiết kế việc 2–5 (PR nháp #2, nhánh `thiet-ke-viec-2-5`, 21/12/2026)

- Bản 1 (`66d6800`): Neon và Helium cùng CHƯA DUYỆT (20 NẶNG, 25 VỪA, 6 NHẸ cộng lại).
- Bản 2 (`e9aa6e7`): gộp 51 điểm thành 29 nhóm, sửa 50, bác 1 (đánh số việc, có dẫn chứng). Xác nhận hẹp: cả
  hai CHƯA DUYỆT (Neon 3 NẶNG 5 VỪA 1 NHẸ; Helium 6 VỪA 5 NHẸ).
- Bản 3: 20 điểm gộp thành 12 nhóm, sửa cả 20. Thu hẹp phạm vi ở hai chỗ thay vì thêm ràng buộc: bỏ nhãn
  `[CHỜ CHỈ MỤC]`, và hook im lặng với mọi đầu vào không chắc. Bảng xử lý ở
  `docs/XU-LY-SOAT-THIET-KE-VIEC-2-5.md`. Phần dùng chung: `docs/THIET-KE-CHUNG-2-5.md`.
- Thứ tự làm mã đã chốt trong thiết kế: 2 → 5 → 3 → 4. Luật đầu vào chống phình tệp nhớ chính bật ngay khi được
  duyệt.
- Chưa viết mã, chưa sửa tệp nhớ hay cấu hình nào. Bước kế: Neon và Helium xác nhận hẹp bản 2; DUYỆT rồi mới viết
  mã, mỗi việc một phiên mới.
- Việc 4 có bước kiểm chứng bắt buộc (chỉ đọc) cách Orca chạy phiên bot trước khi chọn nơi cài hook.

## Mã việc 2 (nhánh `viec-2-ho-so`, 21/12/2026)

- `nho_chung.py` (phần chung việc 2–5): ghi an toàn (khóa, băm lại sát trước khi thay, tệp tạm cùng thư mục,
  `os.replace`, đọc lại so băm, tệp tạm xóa trong `finally`); sổ dòng chỉ thêm với chính sách chuyển theo mục;
  lượt ghi nhiều tệp ghi ý định vào bản kê trước (`dang_ghi`), lệnh ghi kế hoàn tất nếu máy tắt giữa chừng;
  nguồn `phien:`, `hoi:`, PR, commit; tên tệp; mã 0/1/2.
- `cong-cu/ho_so.py`: `tao`, `them-chot`, `them-bac`, `them-cho`, `xong-cho`, `them-loi`, `xem`, `kiem`,
  `khoi-tao-lai --xac-nhan`. Mỗi lệnh ghi kiểm bản kê và định dạng trước khi ghi; nguồn mới kiểm lúc ghi.
- `cong-cu/chep_nho.py`: gói `<drive>/nho/<bot>/nho-<giờ>-<băm12>.tar.zst` (thêm thư mục con theo bot so với
  thiết kế, để nhiều bot không chung băm gần nhất). Gồm cả `nguon-da-xac-minh.json` (Helium NHẸ 2).
- `kiem_rieng_tu.py`: `TEP_CAM` thêm thư mục và tệp nhớ (cả `lam-nho/`, `chep-nho.json`), `MAU` thêm UUID (trừ
  tiền tố giả `00000000-0000-4000-8000-`), loại trừ tên `docs/mau-*.md|json` (nội dung vẫn quét).
- Neon NHẸ 2 (phiên chạy dài: khóa đã có trong chỉ mục mà câu mới chưa vào): xử lý bằng đọc thẳng tệp phiên gốc
  (cùng bộ lọc `chi_muc.doc_claude`/`doc_codex`) khi chỉ mục chưa khớp, thay cho nới ân hạn. Không có tệp phiên
  mà khóa có trong chỉ mục thì lỗi ngay (không cho «trích ở phiên khác» lọt nhờ ân hạn).
- Nguồn `hoi:`: tệp phiên gốc bị dọn thì dựa vào bản xác minh lúc ghi (`nguon-da-xac-minh.json`).
- Định dạng dòng chốt trong mã (thiết kế chỉ ghi khung): Đang chờ `- D-<n> [SUY RA]? <việc> — <ngày>`; lưu trữ
  thêm dòng `- X-<n> xong D-<k> — <ngày>`; Đã bác mở lại ghi «mở bởi»; nguồn `hoi:` kèm `— câu «…»`. Mẫu:
  `docs/mau-ho-so.md` (có phép thử giữ mẫu khớp mã).
- Chặn lỗi lặp: ca thường có chữ «sai» trong tên bị `-k "not sai"` loại khỏi lượt đột biến, đột biến báo SỐNG
  giả (gặp 2 lần trong lượt này). `dot_bien.py` giờ dừng mã 2 nếu tệp phép thử có tên như vậy; có ca thử.
- Ca thử: `test_ho_so.py` (70 ca cố ý sai), `test_rieng_tu.py` thêm 17; bước đột biến thêm 37 (tổng 74);
  mốc ca cố ý sai 255.
- Phản biện chỉ đọc (Opus, trên `0d14bee`, CHƯA DUYỆT: 2 NẶNG, 6 VỪA, 11 NHẸ). Đã sửa:
  - NẶNG `khoi-tao-lai` rửa được dòng bị xóa: nay chỉ chạy khi bản kê thiếu hay hỏng, bắt buộc `--tu-goi`
    (gói `chep_nho`), mọi dòng của bản kê trong gói phải còn; số dòng mới ghi vào bản kê, `kiem` báo mãi.
  - NẶNG `kiem` không tên bỏ sót hồ sơ bị xóa cả tệp: liệt kê hợp tệp chính, lưu trữ và bản kê.
  - VỪA khóa phiên có `\`/`..` đọc tệp ngoài thư mục nguồn: chỉ `[A-Za-z0-9._-]`, cấm `..`, `subagents`,
    đường thật phải nằm dưới gốc nguồn. VỪA ghi dở trả sớm bỏ qua mọi phép kiểm: nay so tệp ở băm sau với
    bản kê mới, tệp ở băm trước với `dong_truoc`, kiểm hình dạng `dang_ghi`. VỪA trích có `[SUY RA]` làm kẹt
    hồ sơ: nội dung mới phải qua `kiem_dang` trước khi ghi. VỪA ân hạn lúc ghi và cờ thử ở lệnh ghi: lúc ghi
    phải thấy phiên (cả `hoi:` phải đọc tệp gốc), cờ thử cần `BO_NHO_THU=1`. VỪA UUID sau dấu «-» (mã Codex)
    lọt: bỏ «-» khỏi lookbehind, có ca thử. VỪA (thiết kế) nguồn PR/commit do tác tử viết: bỏ đoạn mang dấu
    tác tử.
  - NHẸ đã sửa: D chuyển tay thiếu dòng `X`; tệp tạm sót dọn dưới khóa, OSError thành mã 1; tách khỏi Drive;
    phép thử `[SUY RA]` bám thông điệp của chính phép kiểm; bỏ `MAU_TU_DAT` (mã chết); thêm đột biến còn thiếu;
    ngày sai trong Đã bác không làm rơi báo cáo; khóa `subagents`; `chep_nho` không gói bản kê của bot khác;
    khớp trích theo ranh giới từ.
  - Giữ nguyên, có lý do: trích bỏ chữ «không» ở đầu vẫn khớp nếu phần còn lại đúng nguyên văn và trọn từ
    (không phát hiện tổng quát được; bên soát cân nhắc ngưỡng); PR/commit tác tử viết mà không có dấu vẫn lọt
    (giới hạn của nguồn mạng, ghi để kiểm mù xét); `THAY CHO` không miễn kiểm nguồn dòng cũ (lúc ghi đã bắt
    phải thấy phiên nên dòng cũ sẽ vào chỉ mục); `nguon-da-xac-minh.json` dùng chung vẫn vào gói mỗi bot (nhỏ).
- Kiểm mù `716ad05` (Neon 2 NẶNG 4 VỪA 2 NHẸ; Helium 4 VỪA 5 NHẸ): 17 điểm gộp 11 nhóm, sửa 16 điểm và ý 5c,
  bác ý 5a, 5b (dẫn chứng trong bảng). Ba loại lỗi lặp được chặn bằng máy ở gốc: bản kê ghi ra phải qua đủ
  `kiem_day_du`; kiểm tách Drive ở cửa ghi `ghi_an_toan`/`giu_khoa`; mã dòng qua một hàm, có phép quét mã.
  Bảng: `docs/XU-LY-KIEM-MU-VIEC-2.md`. Ca cố ý sai việc 2: 91 trong `test_ho_so.py`, 17 trong
  `test_rieng_tu.py`; mốc CI 276; bước đột biến 88.
- Xác nhận hẹp `1c04748`: Neon, Helium DUYỆT (chấp nhận bác 5a, 5b), còn 4 NHẸ về `chep_nho` (đọc lại gói
  chưa so `MANIFEST.json` và trùng tên; tệp `.md` lạ trong `ho-so/` làm thoát mã 2; hồ sơ tạo trong lúc chụp;
  giữ khóa hồ sơ suốt lúc tải lên). Đã sửa cả bốn, có ca cố ý sai; mốc CI 284, bước đột biến 93.
- Còn lại của việc 2: đặt lịch `chep_nho.py` cùng `dong-bo.py` (lịch Orca, ngoài repo); thử dùng 10 câu trên 3 dự án nhiều bàn giao nhất (cần dựng hồ sơ thật trong
  `<bot>/memory/ho-so/`: chủ máy hay Thủy Còi cho phép ghi vào thư mục nhớ bot thật trước); chạy thật
  `chep_nho.py` (tạo tệp mới trên Drive) qua hàng đợi máy; lịch chạy cùng `dong-bo.py`.

## Điểm NHẸ từ xác nhận hẹp `7d67c9d` để lại cho lượt sau

- Việc 3 (Neon): `goi_nho.py kiem` chỉ kiểm bảo toàn bội số và dòng mới trên `MEMORY.nhap.md` cộng các tệp `dich`
  MỚI khai trong `anh-xa.json`; tệp có sẵn trong `--that` (`bai-hoc/loi.md`, `ho-so/*.md`) chỉ kiểm tồn tại liên kết.
- Việc 5 (Neon) — ĐÃ XỬ LÝ trong mã việc 5: (a) mốc 30 ngày tính từ `max(ngày gap/bat cuối, ngày gán chan)`, lưu ngày gán `chan`;
  (b) từ chối `gop` vào bài đang `da-gop-vao` (tránh chuỗi A → B → C làm rơi `gap` của A).
- Việc 4 (Helium): chỉ cập nhật `_chay.txt` ở pha 4b khi bảng phản xạ đã nạp và dò xong không lỗi; ca thử bảng
  phản xạ hỏng thì không cập nhật `_chay.txt`.
- Đã xử lý trong việc 2: Neon NHẸ 2 (phiên chạy dài), Helium NHẸ 2 (`nguon-da-xac-minh.json` vào gói `chep_nho`).

## Chạy thật việc 2 (21/12/2026, khoảng 02:40)

- Sao lưu trước khi ghi: `<lam_viec>/sao-luu/<bot>-20261221-023953/` (`MEMORY.md` + `memory/` của bot
  thuy-coi-2, 37 tệp, so băm khớp cả 37). Công cụ chỉ ghi vào bot này.
- Hồ sơ thật (2), tạo bằng `cong-cu/ho_so.py`, `kiem` đạt cả hai:
  - `orca-phien-cache--tab-key-api` (item 56): 5 Đã chốt (nguồn `phien:` từ 3 phiên đã chỉ mục), 3 Đã bác
    (2 do người dùng, nguồn `phien:`; 1 do Thủy Còi, nguồn PR orca-phien-cache#17), 1 Đang chờ.
  - `thuy-coi-bo-nho--nang-cap-bo-nho` (item 63): 5 Đã chốt (2 phiên), 4 Đã bác (2 người dùng, nguồn `phien:`;
    2 bên soát và Thủy Còi, nguồn PR thuy-coi-bo-nho#1), 1 Lỗi đã mắc, 2 Đang chờ.
  - Mọi «Đã chốt» lấy nguyên văn lời người dùng trong chỉ mục; công cụ đối chiếu lại lúc ghi. Ca đối chứng trên
    dữ liệu thật: thêm một câu bịa với nguồn có thật thì bị từ chối (mã 1), hồ sơ không đổi.
- Gói nhớ: `<drive>/nho/<bot>/nho-20261221-024157-be8ce1e74353.tar.zst`, 81.502 byte nén
  (42 mục, 223.611 byte nội dung, gồm cả 2 hồ sơ). Đọc lại: manifest khớp từng mục, nội dung khớp tệp nguồn.
  Chạy lần hai: «không đổi, không tạo gói mới».
- Lịch: `dong-bo.py` CHƯA có lịch nào (đã tra `orca automations list` và Task Scheduler của Windows: không có
  mục nào gọi `dong-bo.py` hay `chep_nho.py`; các lượt trước đều chạy tay). Bản `D:/thuy-coi-bo-nho` đang ở
  nhánh `thiet-ke-viec-2-5`, cần chuyển sang `main` (`git -C D:/thuy-coi-bo-nho switch main` rồi
  `git -C D:/thuy-coi-bo-nho pull --ff-only`) trước khi đặt lịch. Đề xuất Thủy Còi tạo một automation của bot
  (không tạo lịch Windows):

      orca automations create --bot "Thủy Còi" --name "Sao lưu bộ nhớ hằng ngày (dong-bo + chep_nho)" \
        --trigger daily --time 12:15 --timezone Asia/Ho_Chi_Minh --runs-in new --results-to chat \
        --agent claude --model claude-sonnet-5-5 --effort low \
        --prompt "Làm tuần tự, mỗi bước qua hàng đợi máy, không sửa tệp nào ngoài việc các lệnh tự làm. (1) git -C D:/thuy-coi-bo-nho status -sb: phải ở main và sạch, không thì báo anh và dừng. (2) python -I ~/AppData/Local/thuy-coi/cho_may.py --chay -- python -I -X utf8 D:/thuy-coi-bo-nho/dong-bo.py. (3) Dù bước 2 thế nào: python -I ~/AppData/Local/thuy-coi/cho_may.py --chay --nhe -- python -I -X utf8 D:/thuy-coi-bo-nho/cong-cu/chep_nho.py --bot ~/.orca/bots/thuy-coi-2. (4) python -I -X utf8 D:/thuy-coi-bo-nho/cong-cu/ho_so.py kiem --bot ~/.orca/bots/thuy-coi-2. Báo một dòng: mã thoát từng bước, day_du trong D:/bo-nho-chi-muc/trang-thai.json, tên gói nhớ mới nếu có. Mã khác 0 hay day_du=False thì báo anh kèm dòng lỗi."

- Thử dùng 10 câu (đặt câu và trả lời chỉ từ `ho_so.py xem`, đối chiếu nguồn): 10/10 đạt, không bịa quyết định.
  GIỚI HẠN: chính tác tử dựng hồ sơ đặt câu và trả lời trong cùng phiên, nên đây CHƯA phải thử mù theo thiết kế
  (bên soát đặt câu, phiên mới trả lời tuần tự). Đề xuất làm lại bằng một phiên mới khác mô hình.

  | # | Câu | Loại | Kết quả |
  |---|---|---|---|
  | 1 | câu 1 | đã bác (hồ sơ A) | Đạt |
  | 2 | câu 2 | đã chốt (A) | Đạt |
  | 3 | câu 3 | chốt + bác (A) | Đạt |
  | 4 | câu 4 | đã bác (A) | Đạt |
  | 5 | câu 5 | chốt + bác (hồ sơ B) | Đạt |
  | 6 | câu 6 | đã chốt (B) | Đạt |
  | 7 | câu 7 | đã bác (B) | Đạt |
  | 8 | câu 8 | đã bác (B) | Đạt |
  | 9 | câu 9 | ngoài hồ sơ (A) | Đạt |
  | 10 | câu 10 | ngoài hồ sơ (B) | Đạt |
  Câu hỏi và đáp án chi tiết giữ ngoài repo (repo công khai, không đưa nội dung quyết định thật).

## Mã việc 5 (nhánh `viec-5-so-bai-hoc`, 21/12/2026)

- `cong-cu/bai_hoc.py`: `tao`, `gap`, `bat`, `chan`, `chuyen`, `gop`, `tat`, `ngoai-le`, `xem`, `kiem`. Dùng lại
  `nho_chung` (ghi an toàn, bản kê, nhật ký ý định, nguồn) và `ho_so.Chung`/`kiem_nguon_chot` (một bộ kiểm nguồn).
- Định dạng bài cố định trong đầu tệp `bai_hoc.py`. Bản kê toàn sổ chỉ băm dòng bài (`## BH-n [nhóm] nguyên tắc`,
  nên nhóm `an-toan` không đổi lén được) và dòng `gap`/`bat` (mang mã bài: chuyển bản ghi sang bài khác bị bắt).
  Tiêu đề tệp không băm (định dạng buộc đúng tên tệp) để chuyển tay bài sang tệp mảng mới vẫn hợp lệ.
- Đổi phần chung: `nho_chung.kiem_so` nhận chính sách chuyển `"*"` (sang bất kỳ tệp nào của cùng bản kê);
  `kiem_mang` có cờ `bo_tac_tu` (hồ sơ giữ lọc dấu tác tử; sổ bài học tắt vì bản ghi lỗi thường do bên soát).
  `chep_nho` giữ thêm khóa sổ bài học khi chụp.
- NHẸ việc 5 của xác nhận 7d67c9d: (a) dòng `ngay-chan`, mốc 30 ngày = max(gap/bat cuối, ngày gán chan); (b) `gop`
  từ chối đích không còn hiệu lực (chặn chuỗi A → B → C); đếm lặp vẫn cộng bắc cầu, có chặn vòng.
- Trước lệnh ghi chỉ kiểm bản kê và định dạng; luật «từ gap 2 phải có chan» và hạn mức lõi không chặn lệnh ghi
  (chính `chan`, `chuyen`, `gop`, `tat` là cách sửa), `kiem` vẫn báo mã 1.
- Phép thử `test_bai_hoc.py`: 57 ca cố ý sai; 38 đột biến việc 5 (tổng 131); mốc CI 341.
- Phản biện chỉ đọc (Opus, `7afeb56`, CHƯA DUYỆT: 1 NẶNG, 7 VỪA, 9 NHẸ). Đã sửa: NẶNG `gop` đẩy bài an-toan khỏi lõi
  (chỉ gộp cùng nhóm, an-toan ở lõi chỉ gộp vào bài an-toan ở lõi); VỪA chuyển tay bài an-toan khỏi lõi (so tệp trong
  bản kê); VỪA lỗi lùi của việc 2: bộ đệm nguồn dùng chung không ghi chế độ, mục sổ (nhận đoạn tác tử) làm bằng
  chứng cho hồ sơ (nay mỗi mục có `nguoi_dung`, hồ sơ chỉ nhận mục lời người dùng); VỪA `chan` trỏ kho chưa ánh xạ
  không kiểm lúc ghi (nay kiểm qua `gh`); VỪA `ngoai-le` mở cho mọi bài, không hạn (nay chỉ bài an-toan ở lõi, tối
  đa 90 ngày); VỪA sửa tay dòng vòng đời không bị bắt (giá trị vòng đời ghi trong bản kê; `tat` cần `--duyet`, ghi
  ngày tắt, gap sau ngày tắt thì cảnh báo); VỪA `mem`/`script` đối phó (`luat-nap` chỉ trỏ MEMORY.md và phải trùng
  trọn một dòng ≥ 8 ký tự; script phải là đường tuyệt đối có đuôi script). NHẸ đã sửa: chuẩn hóa nguồn khi chống
  trùng; hai đường sập (ngày hỏng, ánh xạ không phải chuỗi); `chep_nho` bỏ bản kê sổ của bot khác; hạn xét `chua` tối
  đa 60 ngày, bước `ci` khớp dòng `name:`; ca nguồn mạng ngoại tuyến giả; chú thích sai chỗ; bảng 10 câu và đường
  dẫn trong TIEN-DO viết lại trung tính.
- Kiểm mù `15dc51d` (Neon 1 NẶNG 3 VỪA 2 NHẸ; Helium 4 VỪA 4 NHẸ; cả hai: không lùi việc 2): 14 điểm gộp 10 nhóm,
  sửa cả 14. Lỗi lặp «luật sống khóa chết lệnh ghi» (lần trước ở phản biện `7afeb56`) chặn gốc: `kiem_day_du` tách
  lỗi cấu trúc (chặn lệnh ghi) với luật sống (chỉ `kiem`, chỉ bài đang hiệu lực), có phép thử bất biến cho mọi loại
  luật sống. Thêm `khoi-tao-lai` cho sổ. Bảng: `docs/XU-LY-KIEM-MU-VIEC-5.md`. Ca cố ý sai việc 5: 76; mốc CI 360;
  bước đột biến 143.
- Xác nhận hẹp `92284b8`: Neon DUYỆT (1 NHẸ), Helium CHƯA DUYỆT (1 VỪA, 1 NHẸ), cùng một lỗ: `khoi-tao-lai` của sổ
  «rửa» được bài an-toan đã chuyển tay khỏi lõi (đối chiếu bản sao bỏ qua tệp), và chưa kiểm người duyệt của bài
  tat / ngoại lệ. Đã sửa (04:48 21/12): từ chối dựng lại khi bài an-toan đang hiệu lực ở lõi trong bản sao nay nằm ở
  mảng; kiểm cấu trúc đòi `duyet-tat` cho bài tat và `duyet-ngoai-le` khi có ngoại lệ. 3 ca cố ý sai mới, mốc CI 363.
  Phép thử nhanh trên máy xanh; đẩy lên PR #5 lúc máy sắp tắt, CI chạy trên GitHub.
- VIỆC TIẾP (phiên sau): kiểm `gh pr checks 5` xanh đúng SHA mới nhất của `viec-5-so-bai-hoc`, rồi giao Neon + Helium
  xác nhận hẹp SHA đó; DUYỆT thì gộp PR #5. Kỹ năng nên gọi: orchestration, thuy-coi-bo-nho-chay-luot.
- Giữ nguyên, có lý do: bất biến 4 «sổ không chép quy tắc cấp máy» chưa có định nghĩa kiểm được bằng máy (để bên
  soát đọc); «hai phiên tao cùng lúc» chặn bằng khóa không chờ (phiên sau mã 1), không xếp hàng.
- Chạy thử trên BẢN SAO bot (thư mục tạm, chỉ mục thật chỉ đọc): tạo bài, ghi `gap` có nguồn thật, ghi trùng bị
  từ chối, `kiem` đạt; bot thật không đổi. CHƯA áp lên bot thật (chờ kiểm mù và lệnh của Thủy Còi).
- Chưa làm: phép thử «phiên mới nạp lõi trả lời đúng một câu» cần dòng chỉ dẫn trong mục lục của việc 3.

## Trả 2 nợ nhẹ của PR #16 (22/12/2026, nhánh `no-nhe-pr16`)

- Thêm 2 ca thường kèm 2 ca cố ý sai trong `test_no_pr15.py`: `test_chan_sao_lien_ket_mem` (tên ở sao-luu là liên kết mềm trỏ về nguồn: bo-do trả 1, nguồn còn nguyên; nếu Windows không tạo được liên kết mềm thì giả `lstat` báo liên kết mềm, không bỏ qua) và `test_giu_chu_de_da_xac_nhan` (chủ đề đầu đã dời và xác nhận, vòng sau mốc đổi thì không dời ngược). 2 đột biến mới trong `cong-cu/dot_bien.py` gỡ đúng `kiem_lien_ket(sao)` và `vua_doi = None`; chạy lẻ trên máy cả hai đều bị bắt. `TOI_THIEU` 706 -> 708.
- Workflow `kiem-thu.yml`: bước đột biến tách thành job `dot-bien` riêng (cùng ma trận Windows/Ubuntu, chạy song song), job `pytest` giữ nguyên các bước còn lại. Không bỏ phép kiểm nào.
- Thời gian CI Windows trước: 20 phút 29 giây (một job). Sau (PR #17, SHA 874947e): pytest Windows 6 phút 16 giây, dot-bien Windows 12 phút 8 giây (chạy song song, tổng thời gian tường khoảng 12 phút); Ubuntu 1 phút 17 giây và 4 phút 29 giây. Cả 4 job xanh, 0 đột biến sống.
- Không đụng `cong-cu/goi_nho.py`.

## Đang chờ / việc kế

- Việc 1: đã đủ tiêu chí xong (thiết kế duyệt, kiểm mù DUYỆT, CI xanh, chạy thật đạt). Chờ chủ máy hoặc Thủy Còi
  gộp PR #1.
  Sau khi gộp: xem `day_du` trong `trang-thai.json` mỗi lượt, kể cả khi mã thoát 0.
- Việc 2–5 theo `docs/KE-HOACH.md`, theo thứ tự: 2 hồ sơ theo dự án/việc thay bàn giao theo ngày; 3 gọt tệp nhớ
  chính dưới 25 KB; 4 hook `UserPromptSubmit` (giờ, phản xạ cụm từ → tệp; sao lưu `settings.json` trước, dùng
  skill update-config); 5 sổ bài học riêng, đếm lặp. Mỗi việc: thiết kế ngắn `docs/THIET-KE-*.md` được bên soát
  duyệt TRƯỚC khi viết mã; bên viết và bên kiểm mù khác mô hình.
- Đề xuất skill dùng chung «tra hội thoại cũ» đã lập phiếu PĐX, chờ chủ máy duyệt.
- Kho cũ giữ nguyên tới khi chủ máy cho dọn.
