# Xử lý kiểm mù thiết kế việc 2–5 (PR #2, soát tại `66d6800`)

Neon 20 điểm (10 NẶNG, 9 VỪA, 1 NHẸ), Helium 31 điểm (10 NẶNG, 16 VỪA, 5 NHẸ): 51 điểm, gộp trùng còn 29 nhóm.
Kết quả: sửa 50 điểm, bác 1 điểm và 1 ý con (nhóm 1), có dẫn chứng. Mọi hành vi hiện có được đối chiếu với mã
việc 1 trước khi xử lý (cột «Dẫn chứng»).

Thiết kế dài hơn một trang sau khi sửa: 63–88 dòng mỗi việc. Phần dùng chung tách sang
`docs/THIET-KE-CHUNG-2-5.md` để không chép lại.

| # | Điểm (nguồn, mức) | Xử lý | Chỗ sửa · Dẫn chứng |
|---|---|---|---|
| 1 | Đánh số việc 3/5 lệch (Neon NHẸ a, Helium NHẸ) | BÁC: số trong kho đúng `docs/KE-HOACH.md` (3 gọt tệp nhớ, 5 sổ bài học); lệch nằm ở đề giao soát. Thêm câu quy ước. | CHUNG đầu tệp · `KE-HOACH.md` mục «5 việc» |
| 2 | Hai công cụ viết trùng tra chỉ mục, ghi an toàn, kiểm chỉ thêm (Neon NHẸ b) | Sửa: module `nho_chung.py` dùng chung | CHUNG «Module» |
| 3 | `.bak` tích tụ trên ổ C (Neon NHẸ c; Helium ghi chú RAM/ổ C) | Sửa: nháp, bản kê, `.bak` ở ổ D | CHUNG «Ổ C và RAM»; V3 `lap`; V4 `cai_hook.py` |
| 4 | Sao lưu Drive chưa có công cụ; phụ thuộc chéo 2↔5↔3 (Neon VỪA; Helium VỪA chung) | Sửa: `chep_nho.py` đóng bản chụp có ngày và băm, tạo mới bằng `an_toan.tao_moi`. Không đưa vào nguồn gói việc 1 vì tệp nhớ bị sửa tại chỗ, sẽ báo «đổi phần đã thấy» mãi. Chốt thứ tự 2→5→3→4, dạng tạm cho «Lỗi đã mắc», liên kết chỉ tới tệp đã có. | CHUNG «Sao lưu», «Thứ tự» · `goi.py` phép `lech` |
| 5 | Thử phiên mới song song tràn RAM (Helium ghi chú, VỪA V3) | Sửa: chạy tuần tự qua `cho_may.py`; đọc SQLite theo con trỏ | CHUNG «Ổ C và RAM»; V3, V4 phép thử |
| 6 | «Đã bác» chỉ thêm mâu thuẫn chuyển `luu-tru/`; không rõ «bản trước»; sửa tại chỗ lọt (Neon NẶNG; Helium NẶNG, VỪA) | Sửa: Đã chốt/Đã bác không bao giờ lưu trữ; chỉ «Đang chờ» đã xong chuyển nguyên văn. Bản kê băm từng dòng ở `<lam_viec>/so-dong/` bắt cả xóa, sửa, chuyển. | V2 Bất biến 2–3; CHUNG mục 2 |
| 7 | Nguồn «Đã chốt»: không đúng phiên, trích quá ngắn, `AskUserQuestion` bị lọc, phiên đang chạy, kênh ngoài chỉ mục (Neon NẶNG; Helium NẶNG) | Sửa: tra theo ĐÚNG `khoa`, ít nhất 4 từ và 16 ký tự, khớp NFC. Nguồn `hoi:` đọc tệp phiên gốc. `[CHỜ CHỈ MỤC]` có hạn 2 ngày. Nguồn PR có kho. | CHUNG mục 3; V2 Bất biến 1 · `tra.py:52` (`tim` quét cả chỉ mục), `tra.py:109-112` (`ma_ngan` 13 ký tự), `README.md:192` (hộp hỏi bị lọc) |
| 8 | Không có lệnh ghi; chỉ so `mtime` (TOCTOU, NTFS); tệp tạm khác ổ (Neon NẶNG; Helium VỪA) | Sửa: lệnh ghi riêng (`them-chot`, …); khóa `khoa_mot_ban` và so SHA-256; tệp tạm cùng thư mục; `finally` | V2 «Ghi chỉ qua công cụ»; CHUNG mục 1 · `an_toan.khoa_mot_ban` có sẵn |
| 9 | `kiem_rieng_tu.py` chưa chặn tệp nhớ thật; thiếu ca sai; CI cần chỉ mục giả, `mode=ro` (Neon VỪA; Helium VỪA) | Sửa: mở rộng `TEP_CAM`, `MAU` (UUID), loại trừ `docs/mau-*`. Thêm ca sai (phiên khác, sửa Đã bác, không nhãn). `--chi-muc`, `--nguon-phien` giả. | CHUNG «Riêng tư»; V2 phép thử · `cong-cu/kiem_rieng_tu.py:12` |
| 10 | Đã chốt hết hiệu lực vẫn bị áp; so bỏ dấu đổi nghĩa (Helium VỪA) | Sửa: dòng mới `[THAY CHO C-n]`, `xem` chỉ hiện dòng còn hiệu lực. So nguyên văn NFC; bỏ dấu chỉ để tìm ứng viên. | V2 «Cấu trúc dòng»; CHUNG mục 3 |
| 11 | Tên tệp, mã thoát, thành phần 10 câu thử (Helium NHẸ) | Sửa: quy tắc tên, mã 0/1/2. Ít nhất 3 câu đã bác/mở lại, 2 câu ngoài hồ sơ. | CHUNG mục 4; V2 phép thử |
| 12 | Tách theo gạch đầu dòng sót dòng; dòng dài một mã; đếm phủ định không bắt đảo vế; gộp làm rơi điều kiện; thiếu bảng ánh xạ (Neon NẶNG; Helium NẶNG, VỪA ×2) | Sửa tận gốc: MỌI dòng không rỗng có mã và phải xuất hiện NGUYÊN VĂN đúng một lần (mục lục hay tệp chủ đề). Bỏ chế độ gộp. Bảng `anh-xa.json`. Không còn cần đếm từ phủ định. | V3 «Quy trình» 1–2, Bất biến 1 |
| 13 | Đơn vị «25 KB»; phình +5 KB/ngày; thay bản thật ghi đè dòng mới (Neon VỪA; Helium VỪA, NẶNG) | Sửa: `<= 25000` byte UTF-8 như lưu trên đĩa. Kiểm cỡ hằng ngày cùng lịch `dong-bo.py`, báo 22.000. Luật đầu vào. `lap` so băm với bản chụp, lệch thì dừng. | V3 Mục tiêu, «Chống phình lại», Quy trình 4, Bất biến 4 |
| 14 | Thử 20 câu lệch chuẩn (bản cũ có thể bị cắt); cô lập; chấm; tuần tự (Neon VỪA; Helium VỪA) | Sửa: đáp án từ toàn văn 32 KB. Nhóm câu bắt buộc: ít nhất 4 câu sau mốc 25.000, ít nhất 10 câu về ý đã chuyển. Thư mục thử cô lập, chấm đạt/trượt, tuần tự. | V3 phép thử |
| 15 | Cú pháp liên kết; nháp ↔ lắp; trùng tên; tệp chủ đề quá lớn; câu móc (Neon VỪA; Helium NẶNG) | Sửa: cú pháp cố định, `kiem --goc`, tên mới không trùng, tệp chủ đề tối đa 15.000 byte có tiêu đề. Câu móc kiểm bằng nhóm 10 câu. | V3 Quy trình 2–3, Bất biến 2–3 |
| 16 | `<lam_viec>` ngoài repo; ranh giới đợt (Helium NHẸ) | Sửa: `D:/bo-nho-chi-muc/goi-nho/`. Việc 3 chỉ tách và chuyển nguyên văn; hợp nhất là đề xuất sau. | V3 «Mục tiêu và phạm vi», «Tệp đụng tới» |
| 17 | Hợp đồng `stdin`/`stdout`, mã 2, đường dẫn tuyệt đối, `-I -X utf8`; `settings.local.json` của bot có thể không nạp (Neon NẶNG; Helium NẶNG) | Sửa: ghi hợp đồng; bước kiểm chứng cách Orca chạy phiên bot (chỉ đọc) trước khi chọn nơi cài; cấu hình chung cần cờ. | V4 «Hợp đồng», «Chọn nơi cài» · `bot.json` không có khóa `cwd` (đã đọc), nên chưa kết luận được tĩnh |
| 18 | `loc.py` không có giao diện cho chuỗi prompt; tin máy làm lệch mốc lượt (Neon NẶNG; Helium NẶNG) | Sửa: hàm công khai `loc.la_tin_may` (một nguồn luật), đo thời gian nạp, tách `loc_may.py` nếu chậm. Tin máy không chạm trạng thái. | V4 «Lọc tin máy» · `loc.py:212` (`go_boc`), `:247` (`_luat_may` nội bộ), `:249` (`[phien-cache]`) |
| 19 | Một tệp trạng thái chung cho mọi phiên; đồng hồ lùi; `os.replace` lỗi trên Windows (Neon NẶNG; Helium NẶNG) | Sửa: mốc theo `session_id` (kiểm dạng UUID) ở ổ D; đồng hồ lùi thì bỏ khoảng cách; dọn lười 30 ngày; `finally` | V4 «Trạng thái và thời gian» |
| 20 | `Asia/Ho_Chi_Minh` qua `zoneinfo` có thể thiếu `tzdata` (Neon VỪA; Helium VỪA) | Sửa: dùng `chung.VN` | V4 «Trạng thái và thời gian» · `chung.py:8` `VN = timezone(timedelta(hours=7))` |
| 21 | `cai_hook.py`: so băm byte trượt giả, lũy đẳng, tệp chưa có, `.bak` đè, BOM, cờ cấu hình chung; thiếu nhiều ca thử (Neon VỪA; Helium VỪA, NHẸ) | Sửa: phần tử nhóm riêng; lũy đẳng; tạo tệp; `.bak` mở `xb`; UTF-8 không BOM; cờ `--cau-hinh-chung`. Cài→gỡ so JSON đã phân tích, so byte chỉ khi khôi phục `.bak`. Đủ ca thử. | V4 «cai_hook.py», phép thử |
| 22 | RAM và độ trễ với lời dài; luật chọn khi trên 3 cụm; khử trùng; ổ `G:`; cụm 2 từ bỏ dấu dễ trùng; `--thu-lich-su` chưa đủ (Neon VỪA; Helium VỪA ×2, NHẸ) | Sửa: chỉ dò 8 KiB đầu, bỏ dò khi trên 50 KiB. Cụm dài trước; khử trùng. Cụm 2 từ khớp có dấu. Cấm đích `G:` và mạng ở `--kiem-bang`, không `stat` lúc chạy. Đo khởi động lạnh. `--thu-lich-su` theo con trỏ, ít nhất 200 lượt, in tỉ lệ. | V4 «Phản xạ», phép thử |
| 23 | Cách đơn giản hơn: tách bật giờ trước phản xạ (Helium NHẸ) | Sửa: 4a rồi 4b | V4 tiêu đề, mục tiêu |
| 24 | Luật 30 ngày không có dữ liệu «lần bắt», áp sai cho phép thử CI (Neon NẶNG; Helium NẶNG) | Sửa: hai loại bản ghi `gap` và `bat`. Luật chỉ áp cho `mem` và `hook`, miễn cho `phep-thu` và `ci`. Cần bằng chứng cơ chế còn chạy (`hook-thong-ke`). Không bao giờ tự tắt. | V5 «Luật»; V4 «Phản xạ» (thống kê) |
| 25 | Nguồn PR/commit không gắn kho; gọi `gh` mỗi lần kiểm, hỏng khi ngoại tuyến hay trong CI (Neon NẶNG; Helium NẶNG) | Sửa: `<owner>/<repo>#n`, `@sha`, `phien:`, `hoi:`. Kiểm mạng chỉ lúc ghi hay khi có cờ, có bộ đệm; `kiem` ngoại tuyến. | CHUNG mục 3; V5 |
| 26 | «Chặn bằng» điền đối phó; trạng thái không ràng buộc (Neon NẶNG; Helium VỪA) | Sửa: `chan` có cấu trúc `may|mem|chua`. `da-chan` chỉ với `may`. `chua` có hạn xét, quá hạn mã 1. `may` phải trỏ cơ chế có thật. | V5 «Trường chan», Bất biến 3 |
| 27 | Lõi không tự nạp; mã BH trùng; chuyển bài báo mất giả; gộp làm đứt liên kết; ghi trùng tăng giả (Neon VỪA; Helium VỪA, NHẸ) | Sửa: dòng chỉ dẫn trong mục lục và ca thử nạp. Cấp `max + 1` trong khóa, không tái dùng. Bản kê toàn sổ. `da-gop-vao`. Khóa chống trùng. | V5 «Nạp lõi», «Ghi và đếm», «Luật» |
| 28 | «Thêm một bỏ một» đẩy rơi bài an toàn (Helium VỪA) | Sửa: nhóm ưu tiên `an-toan` không bị đẩy; hợp nhất hay xin ngoại lệ có hạn | V5 «Luật» |
| 29 | Ghi chen chưa thành bất biến và chưa có phép thử; sổ thật chưa bị chặn khỏi repo (Helium VỪA) | Sửa: dùng chung `nho_chung.py`; phép thử hai phiên `tao` cùng lúc; `kiem_rieng_tu.py` chặn `bai-hoc/` | CHUNG mục 1, «Riêng tư»; V5 phép thử |

## Bản 3 · Xác nhận hẹp bản 2 (`e9aa6e7`)

Neon 9 điểm (3 NẶNG, 5 VỪA, 1 NHẸ), Helium 11 điểm (6 VỪA, 5 NHẸ): 20 điểm, gộp trùng còn 12 nhóm. Cả hai bên
chấp nhận điểm bác đánh số ở bản 2.

Kết quả: sửa cả 20, bác 0. Theo hướng ưu tiên đơn giản, hai nhóm (1, 2) được xử lý bằng THU HẸP:
- bỏ hẳn nhãn tạm `[CHỜ CHỈ MỤC]`;
- gộp mọi trường hợp đầu vào không chắc của hook về một luật im lặng.
Cả hai thay cho việc thêm ràng buộc mới.

| # | Điểm (nguồn, mức) | Xử lý | Chỗ sửa · Dẫn chứng |
|---|---|---|---|
| 1 | `[CHỜ CHỈ MỤC]` không gỡ được vì dòng chỉ thêm; ngày tương lai (Neon NẶNG; Helium VỪA) | THU HẸP: bỏ nhãn tạm. Dòng ghi `phien:<khóa>` bình thường; `kiem` cho ân hạn 2 ngày tính theo `<ngày>` trên dòng khi khóa chưa vào chỉ mục (cảnh báo, mã 0), quá hạn mã 1. Ngày sau hôm nay theo `chung.VN` thì mã 1. Không bao giờ phải sửa dòng. | CHUNG mục 3; V2 phép thử |
| 2 | Hợp đồng hook tự mâu thuẫn (in giờ hay im khi đầu vào hỏng); chuỗi dài làm chậm lọc (Neon NẶNG; Helium VỪA, NHẸ) | THU HẸP: một luật. `stdin` rỗng, hỏng, quá 64 KiB, hay `prompt` quá 50 KiB thì mã 0, không in. Lọc tin máy chỉ chạy trên chuỗi đã chặn cỡ. | V4 «Hợp đồng», «Lọc tin máy», phép thử (`stdout` rỗng) |
| 3 | Luật 30 ngày đọc `hook-thong-ke` tự mâu thuẫn; `mem` không có bằng chứng chạy (Neon NẶNG; Helium VỪA) | Sửa: `_chay.txt` (nhịp tim mỗi ngày, kể cả 0 khớp) tách khỏi `<mã cụm>.txt` (ngày khớp gần nhất). Điều kiện riêng cho `hook` và `mem`. Nhịp tim cũ thì báo hỏng, không đề xuất. | V4 «Phản xạ»; V5 «Luật», phép thử |
| 4 | `chep_nho.py` chưa chốt thư mục đích, cách băm, `NhatKyTam`; thiếu `so-dong/`, `phan-xa.json` (Neon VỪA; Helium NHẸ) | Sửa: `<drive>/nho/`; băm tất định từ danh sách `(đường, sha256)` đã sắp xếp; băm gần nhất ở `<lam_viec>/chep-nho.json`; `NhatKyTam`, kiểm chỗ trống, khóa; gói gồm cả `so-dong/`, `phan-xa.json`. | CHUNG «Sao lưu» · `goi.py:550-553` (`tep_la` chỉ quét `goi/`) |
| 5 | `kiem --goc` một gốc không giải được cả tệp nháp lẫn tệp đã có (Neon VỪA) | Sửa: `--that` và `--nhap`; tên mới không trùng tên trong `--that`; sau `lap` chỉ kiểm `--that`. | V3 Quy trình 3 |
| 6 | «Đúng một lần» trượt giả với dòng lặp hợp lệ; không kiểm dòng nằm đúng tệp `dich`; dòng cấu trúc mới; ngưỡng thử dùng tương đối có thể lọt (Neon VỪA; Helium VỪA) | Sửa: bảo toàn theo bội số; mã `chuyen` đúng tệp `dich`; danh sách mẫu dòng mới cho phép. Ngưỡng tuyệt đối: 18/20, lõi 100%, sau mốc 3/4, đã chuyển 9/10, cộng điều kiện không tệ hơn bản cũ. | V3 Bất biến 1, phép thử |
| 7 | Nguồn `hoi:` có phương án ngắn hơn ngưỡng 4 từ; PR không lưu trích đoạn để kiểm ngoại tuyến (Neon VỪA) | Sửa: `hoi:` khớp nguyên văn phương án kèm tiêu đề câu hỏi, không áp ngưỡng. PR/commit lưu `(nguồn, trích đoạn, sha256)` lúc ghi; `kiem` ngoại tuyến so băm. | CHUNG mục 3; V2 phép thử |
| 8 | Gộp giấu lần lặp; vòng gộp; chưa kiểm đích `mem`/`hook`; 4 KB mơ hồ; ngoại lệ chưa có định dạng; ánh xạ kho đặt đâu; bài `tat` chiếm chỗ lõi (Neon VỪA; Helium NHẸ) | Sửa: đếm lặp cộng các bài `da-gop-vao`; cấm vòng; kiểm tồn tại đích `mem` và `hook`. `<= 4000` byte UTF-8 và 15 bài ĐANG HIỆU LỰC. `ngoai-le-den: YYYY-MM-DD`. `<lam_viec>/anh-xa-kho.json`. Bài `tat`/`da-gop-vao` chuyển khỏi lõi. | V5 «Trường chan», «Ghi và đếm», «Luật», phép thử |
| 9 | `TEP_CAM` thiếu vài tệp ngoài repo; bản kê thiếu hay hỏng bị coi là rỗng; UUID giả trong phép thử bị bắt nhầm (Neon NHẸ; Helium NHẸ) | Sửa: thêm `hook-thong-ke/`, `sao-luu/`, `khoa/`, `nguon-da-xac-minh.json`, `anh-xa-kho.json`. Bản kê thiếu hay hỏng thì mã 1, dựng lại bằng `khoi-tao-lai --xac-nhan` sau khi khôi phục. UUID giả có tiền tố `00000000-0000-4000-8000-`, được loại trừ. | CHUNG mục 2, «Riêng tư» |
| 10 | Quy tắc chung cho chuyển dòng làm hở bất biến «không chuyển Đã chốt/Đã bác» (Helium VỪA) | Sửa: chính sách `cho_phep_chuyen` theo mục. Ca sai: chuyển nguyên văn Đã chốt/Đã bác. Đối chứng: Đang chờ đã xong. | CHUNG mục 2; V2 Bất biến 2, phép thử |
| 11 | Băm cả khối bài học làm `chan`/`tat`/`gop` bị báo sửa tại chỗ (Helium VỪA) | Sửa: bản kê của sổ chỉ băm dòng mã và nguyên tắc cùng các dòng `gap`/`bat`. Đối chứng: chạy `chan`, `tat`, `gop` rồi `kiem` vẫn mã 0. | V5 «Ghi và đếm», phép thử |
| 12 | `goi_nho.py co` mã 1 có thể chặn bước sao lưu nếu nối bằng điều kiện lỗi (Helium NHẸ) | Sửa: bước độc lập, chạy sau `dong-bo.py` và `chep_nho.py`, không nối bằng điều kiện lỗi | V3 «Chống phình lại» |
