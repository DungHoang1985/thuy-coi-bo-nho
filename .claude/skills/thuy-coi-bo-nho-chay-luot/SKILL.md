---
name: thuy-coi-bo-nho-chay-luot
description: Chạy và đọc kết quả công cụ lưu hội thoại lên Google Drive của dự án thuy-coi-bo-nho (dong-bo.py) — chép gói mới, kiểm Drive có đủ không, khôi phục một phiên, dựng lại chỉ mục từ gói, kiểm cleanupPeriodDays; đọc mã thoát 0–4, trang-thai.json và xử lý báo động. Dùng ngay khi được bảo "chạy lượt chép", "đồng bộ bộ nhớ", "sao lưu hội thoại", "kiểm Drive bộ nhớ", "khôi phục phiên <mã>", "lấy lại hội thoại bị mất", "dựng lại chỉ mục", "dong-bo báo lỗi/mã 1/mã 4", hay khi lượt định kỳ báo động — kể cả khi không nhắc tên skill. KHÔNG dùng để tra nội dung lời người dùng đã nói (dùng thuy-coi-bo-nho-tra-hoi-thoai), để sửa mã hay luật lọc của công cụ (làm theo AGENTS.md, thiết kế trước), hay để dọn tệp trên Drive (công cụ và tác tử không bao giờ xóa trên Drive).
---

# Chạy lượt chép, kiểm, khôi phục

Mọi lệnh chạy từ gốc repo, bằng `python -I -X utf8 dong-bo.py …`. Đường dẫn mặc định: kho Drive
`G:/My Drive/THUY-COI-BO-NHO`, thư mục làm việc `D:/bo-nho-chi-muc` (đổi bằng `BO_NHO_DRIVE`, `BO_NHO_LAM_VIEC`).
Lượt chép và dựng lại đọc nhiều GB: trên máy chủ dự án, chạy NỀN qua hàng đợi máy, không chạy song song với việc nặng khác.

## Chọn lệnh

| Muốn | Lệnh |
|---|---|
| Lượt thường (chép + chỉ mục) | `dong-bo.py` |
| Chỉ chép lên Drive | `dong-bo.py --chep` |
| Kiểm Drive có đủ chưa, chỉ đọc | `dong-bo.py --kiem` |
| Lấy lại một phiên | `dong-bo.py --khoi-phuc <mã phiên hay khóa> --ra <tệp MỚI ngoài lam/> [--goi <tên gói>]` |
| Dựng chỉ mục mới chỉ từ gói | `dong-bo.py --dung-lai-chi-muc --ra <tệp .db MỚI>` |
| Kiểm máy có giữ phiên đủ lâu | `dong-bo.py --kiem-giu-phien 3650` |
| Chạy thật kèm so băm Drive trước/sau | `python -B -X utf8 cong-cu/kiem_tang_them.py --chay` (phải in `đổi 0 mất 0`) |

## Đọc mã thoát

| Mã | Nghĩa | Làm gì |
|---|---|---|
| 0 | Thành công | Xem `trang_thai` (chép: trong `trang-thai.json`; kiểm: dòng JSON in ra). `du`: đủ. `du_tru_codex_vang`: đủ trừ `codex_vang` phiên Codex không còn trên máy, `day_du=False`, không phải lỗi; báo nguyên câu `ket_luan`, KHÔNG nói «đã lưu đủ». `chua_du` mà mã 0 là còn phần lượt sau chép nốt (`cho_luot_sau`): phiên đang chạy ghi thêm sau lúc chụp, hoặc đang hoãn phần nối trong ngưỡng (đọc `byte_cho`, `tuoi_cho_giay`); bình thường, lượt sau đưa lên. |
| 1 | Lỗi hoặc chưa đủ | Đọc `loi` trong `trang-thai.json` hay dòng báo động của `--kiem`. Xem bảng báo động dưới. |
| 2 | Sai cấu hình, đối số, hay Drive vắng | Kiểm ổ G: đã gắn chưa (Google Drive for desktop đang chạy), biến môi trường, đối số. Chép vẫn đã ghi nhận nguồn. |
| 3 | Lượt khác đang giữ khóa | Chờ lượt kia xong. KHÔNG xóa tệp `.khoa` bằng tay khi chưa chắc không có tiến trình `dong-bo.py` nào chạy. |
| 4 | Đã xuất tệp khôi phục nhưng chưa chứng minh đủ hay mới nhất | Tệp vẫn dùng được; báo người dùng kèm cảnh báo in ra (gói mới hơn vắng, phải lùi gói, còn bản chờ…). |

## Xử lý báo động (`--kiem` mã 1)

Nguyên tắc: báo động là bằng chứng có thể mất dữ liệu. Không "sửa cho xanh" bằng cách xóa, đổi tên hay ghi đè
tệp trên Drive, trong `lam/`, hay danh mục `danh-muc-2.db`. Làm theo thứ tự:

1. Chạy lại `dong-bo.py --chep` một lần (nhiều báo động là phần mới chưa đóng gói, hay manifest ngoài thiếu
   — lượt chép tạo bù). Rồi `--kiem` lại.
2. Với `nguon_lech`, nguồn đã khác đoạn đầu từng thấy. Với `mat_chua_luu` hoặc `mat_duoi_dang_ghi`,
   nguồn vắng và chưa có gói tốt chứng minh đã lưu đủ phần từng thấy. Tìm lại nguồn, kiểm tra gói cũ
   và giữ nguyên bản chờ `lam/cho-*`. Nếu còn bản chờ, chạy `--chep` để đưa lên Drive.
   Khôi phục phần tìm được bằng `--khoi-phuc` ra tệp mới để người dùng xem.
3. Gói thiếu hay hỏng SHA-256: kiểm ứng dụng Google Drive đã đồng bộ xong chưa (gói có thể chưa tải về máy).
   Không tạo lại gói bằng tay.
   `nguon_vang` của khóa `codex/` nghĩa là mất cả thư mục gốc Codex, bản lưu không còn trong gói tốt, hoặc tệp
   nén cụt.
4. Danh mục trống hay mất khi Drive có gói: DỪNG, sao lưu thư mục làm việc, báo người dùng. Nhận lại gói cứu
   được dữ liệu nhưng không chứng minh đủ lịch sử.
5. Còn báo động sau bước 1: báo người dùng nguyên văn dòng báo động và mã thoát; đề xuất bước, không tự làm
   thao tác phá.

Không tự chạy `--xac-nhan-vang`, `--xac-nhan-mat` hoặc `--da-doi-chieu-lich-su`.
Chỉ chủ kho quyết định xác nhận nguồn vắng, chấp nhận mất dữ liệu hoặc xác nhận đã đối chiếu lịch sử.

## Giới hạn cần nói khi báo

"Đọc lại khớp SHA-256" đọc bản trên ổ G: (bộ đệm cục bộ), chưa chứng minh tệp đã lên mây. Khi báo "đã lưu đủ",
nói rõ giới hạn này nếu người dùng hỏi về an toàn dữ liệu.

## Báo kết quả

Một đoạn ngắn: lệnh đã chạy, mã thoát, `trang_thai` (kèm `codex_vang` nếu khác 0), số tệp vào gói / tên gói, `byte_cho` nếu có, báo động nếu có.
Không dán nguyên `trang-thai.json` hay log vào hội thoại; trích các khóa cần thiết bằng script.
