# thuy-coi-bo-nho · Bộ nhớ hội thoại: lưu lên Google Drive và tra lời người dùng

Đóng gói hội thoại Claude Code và Codex (`.jsonl`, `.jsonl.zst`) thành gói bất biến trên thư mục Google Drive
for desktop, kiểm đủ, khôi phục từng phiên, và tra lại lời người dùng theo từ khóa hay ngày. Quy tắc dự án ở
`AGENTS.md`; kế hoạch và thiết kế ở `docs/`; tiến độ ở `TIEN-DO.md`.

## Dùng nhanh

| Muốn | Lệnh | Xong khi |
|---|---|---|
| Chép lên Drive + cập nhật chỉ mục | `python -I -X utf8 dong-bo.py` | mã 0 (xem `trang_thai` và `day_du` trong `trang-thai.json`) |
| Kiểm Drive có đủ chưa (chỉ đọc) | `python -I -X utf8 dong-bo.py --kiem` | mã 0; mã 1 là có báo động |
| Lấy lại một phiên | `python -I -X utf8 dong-bo.py --khoi-phuc <mã phiên> --ra <tệp mới>` | mã 0; mã 4 là có thể chưa mới nhất |
| Dựng lại chỉ mục chỉ từ Drive | `python -I -X utf8 dong-bo.py --dung-lai-chi-muc --ra <tệp .db mới>` | mã 0 |
| Tra lời người dùng | `python -I -X utf8 tra.py --tu 'từ khóa'` hoặc `--ngay hom-qua` | in danh sách phiên |
| Ghi, xem, kiểm hồ sơ theo việc (việc 2) | `python -I -X utf8 cong-cu/ho_so.py <lệnh> <du-an>--<viec> --bot <thư mục bot>` | mã 0 |
| Sao lưu thư mục nhớ của bot lên Drive | `python -I -X utf8 cong-cu/chep_nho.py --bot <thư mục bot>` | mã 0 |

Hướng dẫn từng bước cho tác tử: `.claude/skills/thuy-coi-bo-nho-chay-luot/` và `.claude/skills/thuy-coi-bo-nho-tra-hoi-thoai/`.


Cần Python 3.14 (đọc được `.jsonl.zst` của Codex). Không cần thư viện ngoài; `pytest` chỉ để thử.

## Mô hình đe dọa

Công cụ cá nhân, MỘT người dùng trên máy riêng. Không tính kẻ tấn công cục bộ cố tình đặt liên kết cứng hay
liên kết mềm, hay chiếm thư mục làm việc của chính công cụ (vẫn có kiểm rẻ: nhật ký tệp tạm, danh mục là liên
kết thì từ chối ghi). Trong phạm vi: máy tắt giữa chừng, ghi chen, Drive đồng bộ chậm, chạy hai lượt cùng lúc,
hết chỗ ổ. Mục tiêu an toàn:
- KHÔNG mất hay đè hội thoại trên Drive do lỗi lập trình, ngắt giữa chừng, chạy chồng, hay Drive đồng bộ xen vào;
- KHÔNG mất lời anh trong chỉ mục (lọc thừa lời tác tử còn hơn lọc mất lời anh).

## Lệnh

    python -I -X utf8 dong-bo.py               # đóng gói lên Drive + cập nhật chỉ mục
    python -I -X utf8 dong-bo.py --chep        # chỉ đóng gói lên Drive
    python -I -X utf8 dong-bo.py --chi-muc     # chỉ cập nhật chỉ mục (từ nguồn trên máy)
    python -I -X utf8 dong-bo.py --kiem        # đối chiếu danh mục với Drive và máy, chỉ đọc (mã ra 1 nếu báo động)
    python -I -X utf8 dong-bo.py --khoi-phuc <khóa hay mã phiên> --ra <tệp MỚI> [--goi <tên gói>]
    python -I -X utf8 dong-bo.py --dung-lai-chi-muc --ra D:/bo-nho-chi-muc/<tên mới>.db
    python -I -X utf8 dong-bo.py --kiem-giu-phien [3650]   # CHỈ ĐỌC cleanupPeriodDays (mã ra 1 nếu thiếu)

| Mã ra | Ý nghĩa |
|---|---|
| 0 | Lệnh thành công. Riêng chép được hoãn phần nối đã kiểm bền trên D trong ngưỡng. Khi đó `day_du=False`, xem `byte_cho` và `tuoi_cho_giay` trong `trang-thai.json`. Chép, kiểm và dựng lại cũng trả 0 khi `trang_thai` là `du_tru_codex_vang` (bảng dưới), lúc đó `day_du=False`. |
| 1 | Có lỗi hoặc chưa đủ. Kiểm và dựng báo cả dữ liệu đang chờ. Lỗi ghi tệp khôi phục dừng ngay. |
| 2 | Sai cấu hình, đối số hoặc Drive vắng. Lệnh chép vẫn ghi nhận nguồn trước khi báo Drive vắng. |
| 3 | Lượt khác giữ khóa đồng bộ. |
| 4 | Đã xuất tệp khôi phục, còn cảnh báo về tính đầy đủ hoặc thứ tự phiên bản. |

`trang_thai` do chép, kiểm và dựng lại in ra, kèm câu `ket_luan` cho người đọc:

| `trang_thai` | `day_du` | Ý nghĩa |
|---|---|---|
| `du` | true | Mọi thứ danh mục yêu cầu đều có trong gói đã kiểm. |
| `du_tru_codex_vang` | false | Đủ, trừ `codex_vang` phiên Codex không còn trên máy. Bản lưu gần nhất vẫn còn trong gói; phần ghi sau đó (nếu có) thì không biết. Không phải báo động. |
| `chua_du` | false | Còn báo động, lỗi hoặc phần chờ. Mã 1, trừ lượt chép chỉ còn phần lượt sau chép nốt (`cho_luot_sau`): hoãn trong ngưỡng, hoặc phiên đang chạy ghi thêm sau lúc chụp mà phần đầu vẫn đúng bản đã giữ. |

`trang-thai.json` ghi `bao_dong` là danh sách đầy đủ `loại: khóa`, và `ma_luot` là chuỗi bên gọi truyền qua
`--ma-luot`. Bên gọi chỉ tin kết luận mang đúng mã lượt vừa chạy.

### Lượt hằng ngày

`cong-cu/kiem_hang_ngay.py --bot <thư mục bot> --gio HH:MM` (giờ lịch sao lưu chạy hằng ngày) chạy dong-bo, chep_nho, rồi `ho_so.py kiem`, `bai_hoc.py kiem`,
`goi_nho.py co`. Mã 10 là đạt, chỉ trả sau khi đã ghi dấu «dat» của đúng lượt đó vào `kiem-hang-ngay.json` ở thư mục
làm việc; 11 là hỏng; mã khác là script sập hay bị giết. Lượt sau thấy dấu «dang_chay» thì báo lượt trước đã chết.
Phiên chờ chép nốt mà số byte đã giữ chắc không tiến quá hai lượt liền cũng báo.
`--xem-nhip` trả 10 khi dấu nhịp là «dat», có mã lượt, đúng bot, đúng kỳ lịch gần nhất đã tới giờ, và giờ xong nằm
giữa giờ của kỳ và hiện tại.

Lịch Orca coi mã 0 của precheck là «gọi AI», mã khác hay hết giờ là «bỏ qua». Vì vậy đổi mã ngay ở dòng lệnh, ngoài
Python: đúng 10 thì thoát 1, mọi mã khác (kể cả thiếu Python, thiếu tệp, tệp chép dở) thì thoát 0. Trên Windows Orca
chạy precheck bằng `cmd.exe /d /s /c`. Precheck của lịch sao lưu, đặt hạn 600 giây:

    "<python>" -I -X utf8 "<cho_may.py>" --nhe --cho-phut 3 --toi-da-phut 6 --chay -- "<python>" -I -X utf8 "<kho>\cong-cu\kiem_hang_ngay.py" --bot "<bot>" --gio <giờ> > "<sao-luu.log>" 2>&1 & (if errorlevel 10 if not errorlevel 11 exit 1) & exit 0

Precheck của một lịch thứ hai, bắt ca lịch thứ nhất không chạy hay bị giết vì hết giờ. Hai dòng dùng cùng `<bot>` và
cùng `<giờ>` của lịch sao lưu; lịch thứ hai chạy sau đó chừng 3 giờ, trước kỳ kế:

    "<python>" -I -X utf8 "<kho>\cong-cu\kiem_hang_ngay.py" --bot "<bot>" --gio <giờ> --xem-nhip & (if errorlevel 10 if not errorlevel 11 exit 1) & exit 0

Chép sai dòng lệnh (sót `<...>`, lệch nháy) thì cmd thoát mã khác 0 và lịch im lặng. Cài xong phải chạy thử một lần trong
`cmd` với `<kho>` sai đường dẫn: `echo %errorlevel%` phải ra 0. Rồi mới trả lại đường đúng.

    python -I -X utf8 tra.py --tu 'từ khóa' [--so 10]   # xếp phiên theo số lần nhắc
    python -I -X utf8 tra.py --ngay hom-qua             # hom-nay | tuan-truoc | 2026-12-18 | 2026-12-15..2026-12-18
    python -I -X utf8 tra.py --mo 5a09b4d9 [--day]      # lời anh trong một phiên, theo thứ tự

Bỏ dấu khi so, khớp nguyên từ, giờ hiển thị là giờ Việt Nam. `tuan-truoc` = thứ Hai đến Chủ nhật tuần trước.

## Nơi đặt dữ liệu

| Gì | Ở đâu |
|---|---|
| Gói hội thoại (mỗi lượt một gói + manifest) | `G:/My Drive/THUY-COI-BO-NHO/goi/<YYYYMMDD-HHMMSS>-<băm12>.tar.zst` và `.manifest.json` |
| Bản của các thiết kế trước (không dùng, không xóa) | `G:/My Drive/THUY-COI-BO-NHO/hoi-thoai/`, `chi-muc/` |
| Chỉ mục, danh mục `danh-muc-2.db`, thư mục làm tạm `lam/`, nhật ký tệp tạm `tam-drive.txt`, khóa chạy, `trang-thai.json` | `D:/bo-nho-chi-muc/` |

Đổi bằng biến môi trường `BO_NHO_DRIVE`, `BO_NHO_LAM_VIEC`.

## Cách lưu: gói bất biến, Drive CHỈ THÊM

Trên Drive chỉ được TẠO tệp mới: không mở tệp đã có để ghi, không cắt, không thay, không đổi tên đè, không
xóa. Ngoại lệ duy nhất là xóa tệp tạm `.bo-nho-tam-<uuid>.tam` do chính công cụ tạo (tên có trong nhật ký
`tam-drive.txt`). Phép thử `test_kho_drive.py::test_ma_khong_co_thao_tac_pha` quét mã: thao tác ghi/xóa/đổi
tên ngoài danh sách hàm đã duyệt thì trượt. Chi tiết ở đầu `goi.py` và `an_toan.py`:

### Khi nào đủ?

Danh mục `danh-muc-2.db` gắn với từng gốc Drive, giữ tên và SHA-256 gói cần có, các băm đã thấy,
trạng thái nguồn, lịch và bản chờ. Chép, kiểm, khôi phục và dựng lại dùng chung phép đối chiếu trong
`goi.Kho`. Mỗi lượt đọc tuần tự, so SHA-256 toàn gói, từng mục và nội dung nguồn, kể cả khi cỡ và
mtime trùng. Manifest trong gói xác định nội dung. Bản ngoài phải trùng cả tên, cỡ, băm và danh sách mục.
Thiếu bản ngoài thì lượt chép tạo bù từ gói tốt. Bản ngoài sai được giữ nguyên và báo lỗi.

- Lượt chép giữ khóa, ghi nhận nguồn trước khi cần Drive. Phiên vừa đổi trong 10 phút hoặc đang nối chỉ
  chụp JSONL tới cuối dòng hoàn chỉnh. Mọi phần đuôi chưa bảo vệ đều phải kiểm lại.
- Giữ bản chờ `D:/bo-nho-chi-muc/lam/cho-*` và danh mục cùng nhau. Không dọn tay. Bản chờ không còn
  hàng nào trong danh mục chỉ được tự thu hồi khi CẢ tệp đã có trong gói tốt trên Drive, là tiền tố byte
  phần đã ghi nhận của một bản chờ còn trong danh mục, hoặc rỗng; không thì giữ và `--kiem` báo `cho_mo_coi` (đối chiếu với gói
  trên Drive trước khi xóa tay). `tep_la`, `nen_cut`, `cho_mo_coi` cần xử lý tay: thử lại không gỡ được.
  Tên lạ trong `goi/` (bản sao xung đột của Drive kiểu «… (1).tar.zst») báo `tep_la`. Chỉ thay bản chờ
  bằng bản đã ghi xuống đĩa, đọc lại, khớp tiền tố và ghi nhận trong giao dịch SQLite. Khi nguồn mất,
  chạy lại `--chep` để đưa bản chờ lên Drive rồi khôi phục. Phiên cụt, đổi tiền tố hoặc vắng vẫn báo
  động dù phiên bản trước đã có trong gói. Riêng phiên `codex/` vắng mà bản lưu gần nhất còn trong gói tốt
  thì vào nhóm `codex_vang`, không báo động nhưng cũng không tính là đủ.
- Mỗi lượt tạo tối đa một gói tự đứng. Lưu ngay dòng đầu. Phiên nối đúng tiền tố được hoãn khi
  thêm dưới 1 MiB và gói gần nhất chưa đủ 2 giờ, nếu còn đang ghi hoặc phần nối chỉ bằng tối đa 1%
  bản trong gói. Khi tệp yên 10 phút và phần nối lớn hơn 1%, chép ngay ở lượt kế. Khoảng mất: phần
  nối không quá 1% của phiên đã nghỉ có thể chỉ nằm ở bản chờ trên máy tới 2 giờ; trong lúc đó `--kiem`
  báo chưa đủ (`chua_luu`, `cho`). Tệp zstd thay đổi trong lúc đọc hoặc chưa đủ khung mà còn đang ghi
  phải chờ lượt sau, có báo lỗi. Tệp zstd cụt đã đứng yên 10 phút được lưu nguyên byte (nguồn bị dọn
  cũng không mất; nguồn bị dọn khi Drive vắng thì bản chờ vẫn lên ở lượt Drive về) và `--kiem` báo `nen_cut`
  chừng nào nguồn còn đúng bản cụt đó. Cần Python 3.14 (`compression.zstd`): thiếu thì tệp .zst bị từ chối
  và báo rõ, không đoán là cụt. Tệp JSONL đổi mà không
  dài ra trong lúc đọc được so lại nội dung: khác bản chụp là bị ghi đè, không lưu, chờ lượt sau.
  Lịch chưa có trong các gói tốt được đóng bù kể cả khi các tệp hội thoại đứng yên.
- Tệp tạm trên Drive được tạo độc quyền, kiểm băm rồi đổi tên không đè và đọc lại. Gói chưa kịp ghi
  danh mục được xác minh trước khi nhận lại. Giữ dự phòng 5 GB cộng hai lần cỡ tệp trên ổ làm việc
  và 1 GB trên Drive. Lỗi công bố giữ bản chờ cho lượt sau.
- Danh mục cũ `danh-muc.db` được mở chỉ đọc để nhập cả gói vắng. `ton_cu` đánh dấu quan sát chưa có
  bằng chứng lưu đủ. Hãy đối chiếu nguồn và bản sao lưu cũ. Nếu mất danh mục tại kho có sẵn, sao lưu
  dữ liệu còn lại và tìm lại danh mục gốc. Nhận lại gói đang hiện không chứng minh đã có đủ lịch sử.
  Gói mới bỏ danh sách mọi gói trước, vẫn đọc danh sách này từ gói đời cũ.
- `--kiem` báo từng nhóm thiếu. `--khoi-phuc` ưu tiên khóa đúng, đọc bản mới nhất trước, cứu mục
  còn nguyên trong gói hỏng nếu được. Từ chối ghi đè hoặc ghi vào `lam/`. Nếu còn bản chờ hoặc thiếu
  lịch sử, đầu ra có thể cũ hơn dữ liệu đã thấy, mã 4.

### Khoảng có thể mất và chi phí

Sau lượt chép thành công, nếu chỉ mất nguồn và các ổ lưu vẫn nguyên, có thể cứu đủ byte hoàn chỉnh tại
mốc chụp bằng gói hoặc bản chờ. Nếu mất cả ổ D thì phần chưa công bố có thể mất. Giữa hai lượt, sau
lỗi hoặc trước khi ghi bền, **không có mức tối đa bảo đảm**. Ngưỡng 1 MiB và 2 giờ chỉ được xét khi chạy.
Một lượt có thể vượt ngưỡng ngay sau khi đọc. Thời gian chờ tính từ lúc tạo gói tốt làm mốc.

Thử thêm 10 dòng ngắn cách nhau 11 phút trên phiên giả 985 KiB, tổng phần nối 290 byte.
Bản trước tạo 11 gói (5.641.942 byte). Bản sửa tạo 1 gói trong 110 phút và đủ 2 gói sau lượt
chạy ở giây 7.201 (1.025.789 byte, gồm cả manifest ngoài là 1.026.855 byte). Số byte có thể
dao động nhẹ theo thời điểm đóng. Với nhiều phiên, ngưỡng tính riêng cho mỗi tệp.

Đo 100 lượt nối JSONL giả (khoảng 1/6 dữ liệu ngẫu nhiên), sau đó thêm một lượt khi yên.
Các cột dung lượng tính bằng byte trên kho giả, nén zstd mức 9.

| Nguồn cuối | Chờ lớn nhất sau lượt | Gồm manifest sau 100 lượt | Gói sau khi yên | Byte gói | Cả manifest |
|---:|---:|---:|---:|---:|---:|
| 6.553.600 | 983.040 | 3.774.624 | 8 | 4.869.866 | 4.874.120 |
| 31.457.280 | 943.719 | 64.382.266 | 26 | 69.622.854 | 69.636.741 |

Đo lại bằng `python -B -X utf8 cong-cu/do_dung_luong.py <thư mục tạm>` (trên máy chủ dự án: chạy qua hàng đợi máy, xem AGENTS.md).
Để **chạy thật một lượt chép** và so băm mọi tệp cũ trên Drive trước và sau (phải 0 đổi, 0 mất):
`python -B -X utf8 cong-cu/kiem_tang_them.py --chay`.

- GIỚI HẠN: «đọc lại khớp sha256» đọc bản trên G: (bộ đệm cục bộ của Google Drive for desktop), CHƯA chứng minh
  tệp đã lên mây. Drive hết hạn mức, mất mạng hay đồng bộ kẹt thì danh mục vẫn ghi đã lưu và lệnh kiểm vẫn
  xanh. Xem trạng thái đồng bộ trong ứng dụng Google Drive; kiểm qua API Drive chưa làm (cần thư viện/khóa).
- Nhật ký tệp tạm `tam-drive.txt`: mỗi tệp tạm ghi {tên, số byte, sha256} ngay sau khi tạo, «xong» ngay sau khi
  đổi tên hay tự dọn. Lượt sau đọc DẠNG BYTE, dòng hỏng bỏ qua; chỉ xóa tệp chưa «xong» khớp CẢ mẫu tên, số byte
  và băm. Trong `lam/` chỉ dọn tên tạm của công cụ. Chỉ thu hồi `cho-*` khớp mẫu khi có danh mục
  tin cậy và không gốc Drive nào còn tham chiếu tới tệp đó.
- Thư mục làm việc (`BO_NHO_LAM_VIEC`) nằm trong Drive hoặc ngược lại: từ chối chạy, mã ra 2.
- Chỉ lưu `.jsonl` / `.jsonl.zst`; các tệp phụ của phiên (`tool-results`, ảnh, `.meta.json`) không lưu.

Lệnh kiểm, khôi phục và dựng lại cùng giữ khóa với lượt chép. Trong một lượt chép, khi kiểm cuối
có thể dùng lại kết quả đọc gói đã xác minh trong chính lượt đó nếu tên, băm danh mục và dấu
nhận dạng tệp không đổi. Gói mới và gói đổi được đọc lại. Lệnh kiểm độc lập luôn đọc lại toàn kho.

## Chỉ mục

`--chi-muc` giữ thông tin chép trong `trang-thai.json` và ghi `loi_chi_muc`, `luc_chi_muc` riêng.
Dựng lại ghi vào cơ sở dữ liệu tạm, đóng rồi mới công bố tại đích mới (cùng ổ với thư mục làm việc).
Bị ngắt giữa chừng thì không để tệp dở ở đích. Kho thiếu gói, gói hỏng hay tệp đọc lỗi: vẫn xuất phần
đọc được, mã 1, `can_thu_lai` ghi rõ phần thiếu; thử lại thì dùng tên `--ra` mới. `--chi-muc` trả mã 1
khi bản lưu cũ trong `hoi-thoai/` vắng, hỏng hay cụt.

- Dựng từ nguồn trên máy như trước (cùng bản cũ trong `hoi-thoai/` nếu còn: bản đầy đủ, `.v-*`, `.cu-*`; không
  đọc `.n-*`). KHÔNG chép chỉ mục lên Drive nữa: `--dung-lai-chi-muc` dựng một chỉ mục MỚI chỉ từ các gói (đọc
  tuần tự từng gói, từ cũ tới mới; mục khớp manifest trong mới đưa vào; một khóa có sha256 mới thì buộc đọc lại
  kể cả khi cùng cỡ + mtime; chỉ mục chỉ thêm tin nên bản cũ hơn không làm mất tin) và thư mục `hoi-thoai/` cũ;
  lịch là hợp lịch của mọi gói. Khi kiểm chưa đủ hoặc lập chỉ mục lỗi, mã ra 1 và `can_thu_lai` ghi rõ. Cần chỗ trống D: cỡ bằng dữ liệu gốc.
- Khử trùng theo định danh bản ghi (uuid Claude, id tin Codex; thiếu thì phiên + thời điểm + vai + băm chữ).
  Chỉ mục chỉ THÊM tin; đổi luật lọc thì xét lại đúng các bản ghi còn đọc được. `nghi_lot`: số tin còn mang
  dấu của máy (phải là 0).
- Codex: khử trùng theo id thật khi có. Tin dạng cũ (không id) chỉ được ghép với tin dạng mới khi CÙNG LƯỢT
  và cùng chữ. Lượt của một sự kiện: turn_id ghi ngay trên sự kiện nếu có, không thì mốc task_started đang
  mở; hai ID lượt khác nhau không bao giờ ghép; ghép thì định danh dự phòng của dạng cũ thành bí danh (bảng
  `bi_danh`). Không có mốc lượt thì không ghép (có thể thừa, không mất).
- Bảng `lich` (prompt lịch Orca đã nhớ): khi đổi cách đặt định danh, chỉ mục cũ được cất sang bên và lần mở
  nào cũng nhận lại lịch từ các chỉ mục đã cất; mỗi manifest cũng mang danh sách lịch.

## Giữ phiên Claude trên máy

Riêng lệnh cài hoặc gỡ của `cai_hook.py` với `--cau-hinh-chung` ghi `~/.claude/settings.json`
sau khi sao lưu vào `sao-luu/` và kiểm băm. `--kiem-giu-phien [N]` (mã ở `cau_hinh_claude.py`) chỉ đọc
`cleanupPeriodDays`: thiếu, không phải số nguyên (kể cả `true`) hay nhỏ hơn N thì in cảnh báo, mã ra 1.
Lượt đồng bộ thường cũng kiểm và ghi cảnh báo vào `trang-thai.json` (`canh_bao_giu_phien`). Sửa thì sửa tay.

## Hồ sơ theo việc (việc 2)

Thiết kế: `docs/THIET-KE-VIEC-2.md`, phần chung `docs/THIET-KE-CHUNG-2-5.md`; mẫu (câu tự đặt) `docs/mau-ho-so.md`.
Hồ sơ ở `<bot>/memory/ho-so/<du-an>--<viec>.md`, ghi CHỈ qua `cong-cu/ho_so.py` (lệnh `tao`, `them-chot`,
`them-bac`, `them-cho`, `xong-cho`, `them-loi`; đọc bằng `xem`, `kiem`). Đọc đầu tệp để biết đối số.

- Đã chốt chỉ nhận trích đoạn có nguồn kiểm được. Nguồn `phien:<khóa>`: trích ít nhất 4 từ và 16 ký tự, có NGUYÊN
  VĂN, LIỀN MẠCH (chỉ chuẩn hóa khoảng trắng và NFC) trong chữ thô của một tin vai người dùng ở ĐÚNG phiên đó, đọc
  thẳng tệp phiên gốc. Tin mà trường cấu trúc nói rõ là máy thì bỏ. Khớp thì dòng LUÔN mang nhãn
  `[CHƯA RÕ NGƯỜI GÕ]`: tệp phiên chỉ nói ai gửi tin, không nói ai viết câu đó (có thể là lời máy hay đoạn dán), nên
  cần chắc thì mở phiên. `kiem` vẫn đạt, kèm một câu cảnh báo gộp cho mỗi hồ sơ. `[NGƯỜI DÙNG]` chỉ còn cho nguồn
  `hoi:` và GitHub bên dưới.

  Dòng cũ có thể mang nhãn `[NGƯỜI DÙNG]` dù chỉ ở mức chưa rõ: `xem` hiện nhãn theo kết quả kiểm lúc xem, tệp giữ
  nguyên. Không còn tệp phiên gốc thì báo «không kiểm lại được»: cảnh báo 2 ngày kể từ ngày trên dòng, quá hạn thì
  lỗi. `bai_hoc.py` dùng cùng luật.
- Nguồn khác: `hoi:<khóa>:<uuid>` kèm `--cau` (câu trả lời hộp hỏi), `<owner>/<repo>#<số>` hay `@<sha>` (kiểm qua `gh`
  lúc ghi, `kiem` ngoại tuyến so băm đã lưu, `--kiem-mang` để kiểm lại trực tuyến).
- Đã chốt và Đã bác chỉ thêm, không chuyển. Đổi ý: `them-chot --thay-cho C-<n>` (`xem` chỉ hiện dòng còn hiệu
  lực); mở lại: `them-bac --mo-lai B-<n>`. Chỉ Đang chờ đã xong (`xong-cho`) chuyển nguyên văn sang `luu-tru/`.
- Bản kê băm từng dòng ở `<lam_viec>/so-dong/`: `kiem` bắt dòng mất, sửa tại chỗ, chuyển sai, dòng thêm tay.
  Bản kê thiếu hay hỏng là lỗi; chỉ khi đó mới dựng lại được, bằng `khoi-tao-lai --xac-nhan --tu-goi <nho-*.tar.zst>`:
  mọi dòng trong bản kê của gói sao lưu phải còn nguyên, dòng mới hơn bản sao được nhận và `kiem` báo mãi.
- Lúc ghi, phiên nguồn phải thấy được (chỉ mục hay tệp phiên gốc); ân hạn 2 ngày chỉ áp khi `kiem`. Cờ thử
  `--chi-muc`, `--nguon-phien`, `--hom-nay` ở lệnh ghi cần `BO_NHO_THU=1`. Đoạn văn PR/commit mang dấu tác tử
  (`Co-Authored-By`, «Generated with», `[DUET`…) không tính làm nguồn.
- Khóa ở `<lam_viec>/khoa/`; lượt ghi ghi ý định vào bản kê trước, tắt máy giữa chừng thì lệnh ghi kế hoàn tất.
- `cong-cu/chep_nho.py` đóng `MEMORY.md`, `memory/`, `so-dong/`, `phan-xa.json`, `nguon-da-xac-minh.json` thành
  `<drive>/nho/<bot>/nho-<giờ>-<băm12>.tar.zst`, chỉ tạo mới khi nội dung đổi. Chạy cùng lịch với `dong-bo.py`.
  Giữ khóa mọi hồ sơ của bot trong lúc chụp (một hồ sơ đang ghi thì mã 1, lượt sau chép); băm và đóng gói theo
  luồng; Drive vắng thì mã 1, không tự tạo thư mục gốc.

## Mục lục nhớ (việc 3)

`cong-cu/goi_nho.py` chỉ giữ hoặc chuyển nguyên dòng. Xem [thiết kế](docs/THIET-KE-VIEC-3.md).
Đầu mỗi phiên đọc `memory/bai-hoc/loi.md`. Điều mới ghi ở chủ đề, hồ sơ hoặc sổ bài học.
Trong `MEMORY.md` chỉ thêm một dòng trỏ tối đa 300 byte, nêu khi nào cần mở tệp và để làm gì.

Ví dụ dưới đây dùng thư mục **ngoài repo**, bản sao có sẵn `memory/bai-hoc/loi.md`.
Chọn thư mục làm việc mới cho mỗi lượt. Thay các giá trị trong dấu `< >` trước khi chạy.

```text
python -I -X utf8 cong-cu/goi_nho.py tach --that <ban-sao> --lam-viec <lam> --nhap <lam>/khao-sat
python -I -X utf8 cong-cu/goi_nho.py tach --that <ban-sao> --lam-viec <lam> --ke-hoach <lam>/ke-hoach.json
python -I -X utf8 cong-cu/goi_nho.py kiem --that <ban-sao> --lam-viec <lam> --nhap <lam>/goi-nho
python -I -X utf8 cong-cu/goi_nho.py lap --that <ban-sao> --lam-viec <lam> --mo-phong
python -I -X utf8 cong-cu/goi_nho.py kiem --that <ban-sao> --lam-viec <lam>
```

Sau lệnh đầu, đọc `MEMORY.goc.md` và `anh-xa.json` trong `khao-sat`. Lập `ke-hoach.json` theo mẫu tự đặt sau.
Sao đúng giá trị `sha256` của bản chụp. Mã tính theo số dòng vật lý từ 1, dòng trắng không có mã.
Giữ nguyên các mã ngoài kế hoạch. Chuyển cả nhóm dòng giống hệt nhau hoặc giữ toàn bộ nhóm.

```json
{
  "sha256": "<băm từ bản chụp hiện tại>",
  "nhom": [
    {"dich": "memory/san.md", "ten": "Sân", "moc": "Khi phơi áo, tra giờ có nắng.", "ma": ["D0005"]}
  ]
}
```

`tach` lần hai tạo nháp mặc định trong `<lam>/goi-nho`. Khi có `--nhap`, `kiem` kiểm các đầu ra nháp và giải
liên kết có sẵn ở bot. Sau khi áp, bỏ `--nhap` và giữ nguyên `--lam-viec`, `--that` kể cả khi dùng nháp tùy chọn.
`lap` lưu bảng ánh xạ theo băm gốc ở `<lam>/chung-tu`. Sau khi ghi xong, công cụ đọc lại bản sao và bảng
của lượt đang chạy để kiểm đầu ra. Chỉ khi đạt mới thay mốc lượt áp riêng của thư mục đích.
Nếu dừng giữa chừng, mốc cũ vẫn còn. Mốc đó không bảo đảm các tệp ở bot còn nguyên.
`kiem` đối chiếu băm bảng và bản sao trong `<lam>/sao-luu` với mốc đó. Thiếu hoặc lệch thì dừng.
Sau mỗi `forget` và khi hậu kiểm, công cụ cho phép một hậu tố ` · from: …` mới ở cuối dòng
trong `MEMORY.md`. Khi ghi bản cuối, `lap` chủ ý dùng nguyên bản nháp đã duyệt để giữ đúng
nội dung đã kiểm. Vì vậy, hậu tố Orca vừa thêm trong lượt `forget` sẽ bị bỏ. Phần nguồn có sẵn
trong bản gốc vẫn phải còn nguyên. Khi kiểm nháp, `kiem --nhap` từ chối cả hậu tố mới.
Giới hạn 300 byte của dòng trỏ tính cả hậu tố.

**Áp thật cần duyệt riêng.** Áp sổ bài học trước, lập lại kế hoạch từ bản hiện hành, kiểm nháp và thử câu hỏi.
Chỉ sau khi duyệt, chạy `lap` với `--that` trỏ đúng thư mục bot, cùng `--lam-viec`, `--bot <slug thư mục>` và
`--xac-nhan`; nếu tên hiển thị trong Orca khác slug (chẳng hạn có dấu tiếng Việt hay khoảng trắng), truyền thêm
`--ten-orca "<tên hiển thị>"`. Tên phải duy nhất khi chuẩn hóa. Tên và ID trong danh sách Orca
phải khớp chính xác với `bot.json` của thư mục đích. Mỗi lượt ghi mốc chờ trước khi tạo chủ đề
và trước từng lệnh `forget`. Sau khi đối chiếu, chạy lại cùng lệnh `lap` kèm `--tiep`, dùng nguyên nháp
và thư mục làm việc. Công cụ xác minh bản sao, bảng ánh xạ, bot và phần còn lại trước khi tiếp tục.
Nếu đã ghi bản cuối thì chỉ hậu kiểm và chốt mốc. Kiểm tra từ chối tệp Markdown ngay dưới `memory/`
không có liên kết trong bộ đầu ra. Lượt cũ thiếu mốc chờ cần đối chiếu riêng.
Nếu lỗi giữa lượt, dừng và đối chiếu `<lam>/sao-luu`, các chủ đề đã tạo và phần còn lại ở bot trước khi
làm tiếp. Giữ bản sao lưu và chứng từ. Không xóa hay khôi phục thủ công dòng trong bộ nhớ bot.
Nếu muốn bỏ lượt dở để dùng nháp mới (hoặc sau khi `--mo-phong` dừng trước lúc đổi bộ nhớ), chạy
`python -I -X utf8 cong-cu/goi_nho.py bo-do --that <thư mục> --lam-viec <lam>` yêu cầu
`MEMORY.md` còn nguyên như bản sao lưu. Lệnh dời các chủ đề khớp băm nháp và chưa được nhắc trong
`MEMORY.md` vào `<lam>/sao-luu`. Khi khác ổ, lệnh chép rồi đọc lại, kiểm băm cả hai bản trước khi gỡ nguồn.
Nếu bị ngắt, chạy lại `bo-do` để tiếp tục. Lệnh chỉ bỏ mốc `.cho` khi đã dời hết. Mã 1 nghĩa là cần
đối chiếu theo thông báo. Nếu chủ đề đang được trỏ tới, giữ tệp và dùng `lap --tiep` với nháp cũ.
Nếu tệp chưa được trỏ tới và đã sửa, dời thủ công ra nơi an toàn rồi chạy lại `bo-do`.
Cả `lap` và `bo-do` đều từ chối thư mục `memory` là liên kết.

Sau khi triển khai, chạy `python -I -X utf8 cong-cu/goi_nho.py co --that <bot>` hằng ngày riêng sau
`dong-bo.py` và `chep_nho.py`, kể cả khi bước trước lỗi. Cảnh báo từ 22.000 byte, mã 1 từ 25.000 byte
hoặc quá 200 dòng. Riêng `kiem` chấp nhận đúng 25.000 byte và 200 dòng.

## Sổ bài học (việc 5)

Thiết kế: `docs/THIET-KE-VIEC-5.md`. Sổ ở `<bot>/memory/bai-hoc/` (lõi `loi.md`, mảng `<mang>.md`), ghi CHỈ qua
`cong-cu/bai_hoc.py` (`tao`, `gap`, `bat`, `chan`, `chuyen`, `gop`, `ngoai-le`; đọc bằng `xem`, `kiem`, `tat`).
- Mã `BH-<số>` cấp `max + 1` trên mọi tệp trong khóa, không tái dùng. Số lần lặp đếm từ dòng `gap` (cộng bài đã
  gộp vào); từ lần 2 phải có `chan` có cấu trúc trỏ cơ chế có thật (`may phep-thu|ci|hook|script`,
  `mem luat-nap`, `chua … (hạn xét: …)`). Ánh xạ kho ra thư mục cục bộ ở `<lam_viec>/anh-xa-kho.json`.
- Bản kê toàn sổ chỉ băm dòng bài và dòng `gap`/`bat`; bài chuyển được giữa các tệp. Lõi tối đa 15 bài đang hiệu
  lực và 4.000 byte; bài `an-toan` không bị đẩy ra; ngoại lệ có hạn.
- **Giai đoạn 1** · `tat BH-1 --bot <bot> [--ly-do "…"]` chỉ in đề nghị và trả mã 1, giữ nguyên sổ.
  `--duyet` và `--mang` của lệnh cũ bị bỏ qua. `chua` chỉ hoãn xét, tối đa 60 ngày từ lần đặt đầu.
  Giai đoạn 2 chưa có. Muốn tắt thật cần kênh độc lập mà tác tử không ghi được, ví dụ anh xác nhận
  đúng bài và phiên bản bằng tài khoản riêng trên dịch vụ khác.
- Nếu thấy `trang-thai: tat`, `kiem` báo lỗi mỗi lượt, `xem` chỉ rõ bài và tệp. Bài vẫn được tính
  như đang theo dõi, giữ ràng buộc lõi và không khóa ghi vì riêng dấu này. `gap` hợp lệ tiếp theo
  khôi phục `theo-doi`. Dựng lại bản kê không công nhận bài bị tắt tay.
- Luật 30 ngày chỉ ĐỀ XUẤT tắt bài có `chan` là `mem` hay `hook` (mốc tính từ ngày gap/bat cuối hay ngày gán chan),
  không bao giờ tự tắt; nhịp tim hook cũ thì báo cơ chế có thể hỏng.
- Nguồn như hồ sơ, nhưng nhận cả đoạn do tác tử viết (báo cáo kiểm mù trên PR) vì bản ghi lỗi thường do bên soát.

## Luật lọc

Ghi ở đầu `loc.py`, mỗi luật có phép thử trong `test_bo_nho.py`. Đổi luật thì tăng `PHIEN_BAN_LUAT`.
Đổi cách đặt định danh tin thì tăng `chi_muc.DINH_DANH`: chỉ mục cũ được cất sang `chi-muc.db.dinh-danh-cu-*`
và dựng lại từ đầu.

Ưu tiên KHÔNG mất lời anh: chỉ loại khi có dấu hiệu chắc chắn của lời tác tử (mẫu đầu tin cố định của
worker/Orca/Thủy Còi, vai và nguồn bản ghi, ngữ cảnh phiên worker); không dò từ khóa tự do («PR #», «kiểm mù»,
«SHA» ở giữa tin không làm tin bị loại).

Giới hạn đã biết:
- Lời tác tử gửi dạng tin thường (không có «──── From:» hay mẫu đầu tin cố định) vẫn lọt. Bản ghi Orca của
  anh và của Thủy Còi giống hệt nhau về cấu trúc, nên chỉ chặn được theo mẫu đầu tin (xem đầu `loc.py`).
- Câu anh trả lời hộp hỏi `AskUserQuestion` nằm trong kết quả công cụ nên bị lọc.
- Đoạn anh dán trong Orca không có thẻ đánh dấu nên được tính như lời gõ.

## Xác nhận sau khi kiểm kho

Chạy `python dong-bo.py --kiem` trước. Hai lệnh sau chạy riêng và ghi thời gian, gốc kho,
đối tượng và lý do vào bảng `xac_nhan` trong danh mục cục bộ. Nếu còn lỗi khác ngoài
hai loại dưới đây, xử lý lỗi trước. Mã trả về phản ánh lần kiểm lại sau xác nhận.

- Khi mất danh mục, ưu tiên khôi phục bản sao. Nếu phải tạo lại, chạy `--chep` để nhận
  gói rồi tự đối chiếu toàn bộ lịch sử với nguồn độc lập. Chỉ khi chắc chắn đủ mới chạy
  `python dong-bo.py --da-doi-chieu-lich-su --ly-do "căn cứ đối chiếu"`. Lệnh ghi nhận
  xác nhận của chủ kho và danh sách tên gói đã kiểm. Máy không thể phát hiện gói đã
  mất cả trên Drive lẫn trong danh mục mới nếu không còn dấu vết.
- Với `nguon_vang`, dùng `python dong-bo.py --xac-nhan-vang KHOA --ly-do "lý do lưu trữ"`
  cho từng khóa báo vắng sau khi kiểm tra. Chỉ áp dụng cho bản có cùng băm đã lưu.
  Mất gói, thiếu phần đuôi hay phiên bản mới vẫn báo. Lệnh này cũng dùng được cho khóa trong `codex_vang`;
  công cụ không bao giờ tự xác nhận thay. Chi tiết: `docs/THIET-KE-NGUON-VANG.md`.
- Mỗi khóa có một «dấu đã thấy»: cỡ và băm của đoạn đầu dài nhất từng đọc ổn định. Lượt sau nguồn không còn chứa đúng
  đoạn đầu ấy thì báo `nguon_lech`; nguồn vắng mà gói tốt chưa có đúng dấu ấy thì báo `mat_chua_luu` hay
  `mat_duoi_dang_ghi`. Tìm lại tệp và xem các gói cũ trước. Chấp nhận mất thì chạy
  `python dong-bo.py --xac-nhan-mat KHOA --nguoi "tên" --ly-do "lý do"`: mỗi lần đúng một khóa, viết nguyên khóa. Dấu
  được chuyển sang nhật ký `xac_nhan` cùng người, giờ, lý do. Nguồn còn thì nội dung đang có thành dấu
  mới ngay; khóa hiện lại cũng có dấu mới. Mất nữa là báo lại.
- Phiên Codex chuyển sang thư mục lưu trữ chỉ được miễn khi bản lưu trữ cùng tên nằm trọn trong gói tốt và chứa đúng dấu
  đã thấy. Bản đã nén `.zst` thì khác tên và khác byte nên không được miễn.

## Quét riêng tư trước khi đẩy

Mỗi bản sao phải dùng hook và trình quét đã duyệt đặt ngoài kho để việc đổi nhánh
không thay mã kiểm tra. Chỉ cài hoặc đổi hook sau khi chủ máy đồng ý.

1. Xem `git config --show-origin --get core.hooksPath` và kiểm tra các hook đang dùng
   (mặc định trong `git rev-parse --git-path hooks`). Giữ các hook hiện có. Nếu đã có
   `pre-push`, tích hợp để cả hai nhận cùng đối số và toàn bộ đầu vào của Git,
   chặn đẩy nếu một bên lỗi.
2. Chép mẫu `.githooks/pre-push` và `cong-cu/kiem_rieng_tu.py` từ bản đã duyệt
   vào thư mục riêng ngoài mọi cây làm việc. Trong bản `pre-push` ngoài kho, đặt
   `P` là đường dẫn tuyệt đối tới Python và `Q` tới bản `kiem_rieng_tu.py` vừa chép.
   Dùng dấu `/` trên Windows. Giữ xuống dòng LF và quyền thực thi cho hook.
3. Chạy `git config --local core.hooksPath "<thư mục hook tuyệt đối ngoài kho>"`
   rồi kiểm tra lại đường dẫn có hiệu lực, quyền chạy và hai tệp trước khi đẩy.
   Dừng nếu thiếu hook, Python hay trình quét. Git có thể bỏ qua hook bị thiếu.
   Khi trình quét đổi, cập nhật riêng bản ngoài kho sau khi được duyệt.

Hook duyệt từng commit mới trong khoảng Git sắp đẩy, kể cả tệp đã xóa ở commit sau.
Với nhánh mới, hook bỏ qua lịch sử đã biết qua các nhánh theo dõi của remote đó. Khi đẩy bằng URL
hoặc chưa có nhánh theo dõi, hook dùng `origin/main` đã fetch làm mốc. Thiếu cả mốc này thì quét toàn bộ.
Hook kiểm tên tệp, nội dung, thông điệp commit và thẻ chú thích kể cả thẻ lồng nhau.
Với nội dung tệp có byte 0, hook quét thêm bản bỏ byte 0 để tìm mẫu ASCII
trong UTF-16 và UTF-32, cả hai thứ tự byte, có hoặc không có BOM.
Thông tin tác giả nằm ngoài phạm vi quét. Vẫn tự đọc diff và dùng
email noreply trước khi commit. CI tiếp tục quét sau khi đẩy.
