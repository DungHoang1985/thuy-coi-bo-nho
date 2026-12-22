# Thiết kế việc 2 · Hồ sơ theo dự án/việc thay bàn giao theo ngày

Bản 3 (21/12/2026), sau xác nhận hẹp bản 2. Chưa viết mã. Phần chung (ghi an toàn, sổ dòng chỉ thêm, nguồn, riêng tư, sao
lưu Drive) ở `docs/THIET-KE-CHUNG-2-5.md`. Số đo 21/12: 35 tệp nhớ, 22 tệp đặt tên theo ngày.

## Mục tiêu
Phiên sau tìm được «đã chốt gì, đã bác gì và vì sao» theo VIỆC, không lần theo ngày, và không đề xuất lại cách
đã bác. Mỗi hồ sơ một dự án/việc, 7 mục: Từ khóa · Mục tiêu · Đã chốt · Đã bác và vì sao · Lỗi đã mắc ·
Đang chờ · Nguồn. Bàn giao phiên chính vẫn viết, nhưng trỏ vào hồ sơ thay vì chép quyết định.

## Tệp đụng tới
- Ngoài repo: `~/.orca/bots/<bot>/memory/ho-so/<du-an>--<viec>.md`. Tên theo quy tắc chung; đúng một `--`
  ngăn dự án và việc.
- Repo: `cong-cu/ho_so.py`, `docs/mau-ho-so.md` (câu tự đặt), phần mở rộng `kiem_rieng_tu.py`.
- Chỉ đọc: bàn giao theo ngày; chỉ mục việc 1 (`mode=ro`); tệp phiên gốc (nguồn `hoi:`).

## Ghi chỉ qua công cụ
- Lệnh ghi: `tao`, `them-chot`, `them-bac`, `them-cho`, `xong-cho`, `them-loi`. Mỗi lệnh ghi an toàn và cập
  nhật bản kê dòng (phần chung 1–2).
- Tác tử không sửa tay; sửa tay bị `kiem` phát hiện.

## Cấu trúc dòng (mỗi dòng có mã `C-<n>`, `B-<n>`, …)
- Đã chốt: `- C-<n> [NGƯỜI DÙNG] «nguyên văn» — <ngày> — <nguồn>`. Nguồn theo phần chung 3.
  Trích đoạn chỉ khớp trong phiên Orca thì nhãn là `[PHIÊN ORCA, CHƯA RÕ NGƯỜI GÕ]` thay cho `[NGƯỜI DÙNG]`.
- Đổi ý: thêm dòng mới `C-<m> … [THAY CHO C-<n>]`, không sửa dòng cũ. `ho_so.py xem` chỉ hiện dòng còn hiệu
  lực, và ghi rõ dòng nào bị thay.
- Đã bác: `- B-<n> <phương án> — bác bởi <ai> <ngày> vì <lý do> — <nguồn>`. Mở lại thì thêm `B-<m> [MỞ LẠI B-<n>] …`.
- `[SUY RA]` chỉ được ở Mục tiêu, Đang chờ, Lỗi đã mắc.
- Lỗi đã mắc: trước việc 5 dùng dạng tạm (phần chung, mục phụ thuộc), sau đó là `BH-<số>`.

## Bất biến
1. Đã chốt chỉ nhận dòng `[NGƯỜI DÙNG]` hay `[PHIÊN ORCA, CHƯA RÕ NGƯỜI GÕ]` có nguồn kiểm được theo phần chung 3. Nguồn `phien:` có trích đoạn nằm trong
   ĐÚNG phiên ghi trên dòng, đủ 4 từ và 16 ký tự, khớp nguyên văn NFC.
2. Đã chốt và Đã bác chỉ thêm. Không xóa, không sửa, không chuyển lưu trữ (`cho_phep_chuyen=False`). Đã bác luôn
   nằm trọn trong tệp chính.
3. Chỉ «Đang chờ» đã xong được chuyển NGUYÊN VĂN sang `ho-so/luu-tru/<tên>.md` (băm dòng phải có ở tệp đích).
   Hồ sơ quá 400 dòng thì báo để tách việc, không tự cắt.
4. Công cụ không sửa, không xóa tệp bàn giao cũ.
5. Repo không có hồ sơ thật (`kiem_rieng_tu.py` chặn, có ca thử).

## Mô hình đe dọa
- Trong phạm vi:
  - tác tử bịa «đã chốt», trích câu ngắn kiểu «ok», hay gắn nhầm mã phiên;
  - quyết định đi qua hộp hỏi hay bình luận PR (ngoài chỉ mục);
  - phiên đang chạy chưa vào chỉ mục;
  - hai phiên ghi chen; sửa tay; quyết định cũ hết hiệu lực mà vẫn bị áp; lệch dấu đổi nghĩa (`bỏ`/`bộ`).
- Ngoài phạm vi: chủ máy cố ý sửa tay (vẫn bị báo, không chặn).

## Phép thử (mỗi phép có ca cố ý sai phải trượt, đưa vào bước đột biến CI)
- Nguồn:
  - Ca sai: thiếu nguồn; trích đoạn có ở phiên KHÁC; trích dưới 4 từ; lệch dấu; `[SUY RA]` trong Đã chốt; dòng
    Đã chốt không nhãn.
  - Ca đúng: `hoi:` với bản ghi hộp hỏi giả, phương án 2 từ.
  - Phiên chưa vào chỉ mục: dòng ghi 1 ngày trước thì mã 0 kèm cảnh báo; 3 ngày trước thì mã 1; ngày tương lai
    thì mã 1.
  - Nguồn PR: trích đoạn khác băm đã lưu thì trượt ngoại tuyến.
  - CI dùng chỉ mục và tệp phiên giả qua `--chi-muc <tệp>` và `--nguon-phien <thư mục>`.
- Chỉ thêm. Ca sai: xóa, hay sửa tại chỗ, một dòng Đã chốt hoặc Đã bác; chuyển NGUYÊN VĂN dòng Đã chốt hay Đã bác
  sang `luu-tru/`. Đối chứng: chuyển Đang chờ đã xong thì đạt. Bản kê thiếu hay hỏng thì mã 1.
- Ghi chen. Ca sai: tắt kiểm băm, phiên thứ hai ghi đè.
- Thay thế. Ca sai: `xem` vẫn hiện dòng đã bị `THAY CHO`.
- Thử dùng: dựng hồ sơ 3 dự án có nhiều bàn giao nhất, từng hồ sơ có người duyệt. Bên soát đặt 10 câu:
  - ít nhất 3 câu về đã bác hay mở lại;
  - 2 câu ngoài hồ sơ (phải đáp «chưa có trong hồ sơ»).
  Hỏi tuần tự trên phiên mới. Đạt khi đúng ít nhất 9/10 và không bịa quyết định nào.

## Không làm
- Không chuyển hàng loạt bằng AI rồi ghi đè; không xóa hay đổi tên bàn giao cũ.
- Không lưu trữ dòng Đã chốt hay Đã bác; không gộp sổ bài học vào hồ sơ; không đưa hồ sơ thật lên repo.
