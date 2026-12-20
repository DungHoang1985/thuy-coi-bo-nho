# Thiết kế việc 2 · Hồ sơ theo dự án/việc thay bàn giao theo ngày

Bản 21/12/2026, chờ soát. Chưa viết mã. Số đo 21/12: thư mục nhớ của bot có 35 tệp, 22 tệp đặt tên theo ngày
(19 tệp bàn giao, 2 tệp quyết định).

## Mục tiêu
Phiên sau tìm được «đã chốt gì, đã bác gì và vì sao» theo VIỆC, không phải lần theo ngày. Mỗi hồ sơ một
dự án/việc, các mục: Từ khóa · Mục tiêu · Đã chốt · Đã bác và vì sao · Lỗi đã mắc · Đang chờ · Nguồn. Bàn giao
của phiên chính vẫn viết, nhưng chỉ trỏ vào hồ sơ thay vì chép lại quyết định.

## Tệp đụng tới
- Mới: `~/.orca/bots/<bot>/memory/ho-so/<du-an>--<viec>.md` (ngoài repo; bản sao lên Drive theo KE-HOACH).
- Repo: `docs/mau-ho-so.md` (mẫu rỗng, câu tự đặt), `cong-cu/ho_so.py` (kiểm cấu trúc, liệt kê, tạo nháp).
- Chỉ đọc: các tệp bàn giao theo ngày, chỉ mục lời người dùng của việc 1 (`tra.py`).

## Cấu trúc một dòng
- Đã chốt: `- [NGƯỜI DÙNG] «nguyên văn» — <ngày>, phiên <mã>`. Chỉ nhận lời người dùng có nguồn.
- Đã bác: `- <phương án> — bác bởi <ai> ngày <ngày> vì <lý do> — nguồn <mã phiên|PR>`.
- Mọi điều tác tử suy ra ghi `[SUY RA]` và chỉ được nằm ở Mục tiêu, Đang chờ hay Lỗi đã mắc.
- Lỗi đã mắc: một dòng trỏ tới bài trong sổ bài học (việc 5), không chép bài.

## Bất biến
1. «Đã chốt» chỉ có dòng `[NGƯỜI DÙNG]` kèm mã phiên; trích đoạn phải tìm thấy trong chỉ mục việc 1 (so bỏ dấu).
2. «Đã bác» chỉ thêm, không xóa, không sửa. Đổi ý thì thêm dòng «mở lại ngày …, vì …».
3. Công cụ không sửa hay xóa tệp bàn giao cũ. Chuyển sang hồ sơ là tạo tệp mới.
4. Ghi hồ sơ qua tệp tạm + đổi tên; lệch mtime so với lúc đọc thì dừng (hai phiên ghi chen).
5. Repo không chứa hồ sơ thật, chỉ mẫu tự đặt (`kiem_rieng_tu.py` giữ).

## Mô hình đe dọa
Trong phạm vi: tác tử bịa «đã chốt» không có nguồn hay diễn đạt lại làm lệch nghĩa; hai phiên ghi cùng hồ sơ;
hồ sơ phình (mỗi mục quá 30 dòng thì chuyển phần cũ sang `ho-so/luu-tru/`, để lại dòng trỏ); mã phiên sai.
Ngoài phạm vi: người dùng tự sửa tay hồ sơ (công cụ chỉ báo, không chặn).

## Phép thử (ca cố ý sai phải trượt)
- `ho_so.py --kiem`: đủ 7 mục; dòng Đã chốt có `[NGƯỜI DÙNG]`, mã phiên hợp lệ, trích đoạn có trong chỉ mục.
  Ca sai: thiếu nguồn; trích đoạn không có trong chỉ mục; `[SUY RA]` trong Đã chốt.
- So với bản trước: dòng Đã bác không mất. Ca sai: xóa một dòng Đã bác.
- Ghi chen: hai lần ghi cùng lúc, lần sau phải dừng. Ca sai: bỏ kiểm mtime.
- Thử dùng: dựng hồ sơ cho 3 dự án có nhiều bàn giao nhất. Bên soát đặt 10 câu «đã chốt gì về X, vì sao bỏ Y».
  Hỏi trên phiên mới, so với nguồn; đạt khi trả lời đúng ít nhất 9/10 và không câu nào dẫn quyết định sai.

## Không làm
- Không chuyển hàng loạt bằng AI rồi ghi đè; mỗi hồ sơ tạo nháp rồi có người duyệt.
- Không xóa, không đổi tên bàn giao cũ; dọn là việc của chủ máy sau khi hồ sơ đủ.
- Không gộp sổ bài học vào hồ sơ; không đưa hồ sơ thật lên repo công khai.
