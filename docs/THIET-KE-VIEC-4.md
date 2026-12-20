# Thiết kế việc 4 · Hook `UserPromptSubmit`: nhắc giờ và phản xạ cụm từ → đường dẫn

Bản 21/12/2026, chờ soát. Chưa viết mã, chưa sửa cấu hình nào. Số đo 21/12: cấu hình chung đã có đúng một hook
`UserPromptSubmit` (hook của Orca, chạy nền). Hook mới phải đứng cạnh, không thay hook đó.

## Mục tiêu
Mỗi lượt người dùng gửi, chèn ngắn vào ngữ cảnh:
- (a) một dòng giờ Việt Nam: thứ, ngày, giờ:phút, buổi, và cách lượt trước bao lâu;
- (b) nếu lời có cụm từ đã đăng ký thì thêm tối đa 3 ĐƯỜNG DẪN tệp, không chèn nội dung.

## Tệp đụng tới
- Repo: `cong-cu/hook_nhac.py`, `cong-cu/cai_hook.py` (cài/gỡ), `docs/mau-phan-xa.json` (cụm tự đặt).
- Ngoài repo: bảng phản xạ thật ở thư mục nhớ của bot; trạng thái lượt trước `<lam_viec>/hook-luot.json`.
- Cấu hình, ưu tiên phạm vi hẹp: `<bot>/.claude/settings.local.json` (chỉ phiên của bot). Cấu hình chung
  `~/.claude/settings.json` chỉ khi chủ máy chọn cho mọi phiên.

## Sao lưu và gỡ (bắt buộc trước khi sửa cấu hình)
1. Chép tệp cấu hình sang `<tên>.bak-<YYYYMMDD-HHMMSS>` cùng thư mục: tạo mới, không đè; đọc lại so băm.
2. `cai_hook.py --cai` đọc JSON và thêm đúng một mục có dấu nhận (lệnh chứa `hook_nhac.py`). Ghi tệp tạm rồi
   thay nguyên khối; đọc lại kiểm JSON hợp lệ, hook Orca còn nguyên, các khóa khác không đổi.
3. Gỡ: `cai_hook.py --go` xóa đúng mục có dấu nhận, rồi kiểm như bước 2. Cách tay: mở tệp, xóa mục chứa
   `hook_nhac.py`, hoặc chép lại bản `.bak` nếu băm phần còn lại trùng bản sao lưu.
4. Làm theo skill update-config. Công cụ lưu hội thoại (việc 1) vẫn không bao giờ ghi cấu hình.

## Bất biến
1. Không bao giờ chặn lượt: mọi lỗi thì thoát 0 và không in gì. Đặt timeout 2 giây; mục tiêu dưới 300 ms.
2. Chỉ in đường dẫn, tối đa 3; không đọc nội dung tệp đích, không gọi mạng hay AI.
3. Khớp cụm dài (ít nhất 2 từ hay 8 ký tự), bỏ dấu, khớp trọn từ.
4. Không chèn khi lời là tin tự động: `[phien-cache]`, lời giao việc tác tử (dùng luật của `loc.py`).
5. Chỉ ghi tệp trạng thái của chính nó, qua tệp tạm + thay; lỗi ghi thì bỏ qua.
6. Giờ lấy theo múi Asia/Ho_Chi_Minh (`chung.py`), không theo múi máy.

## Mô hình đe dọa
Trong phạm vi: khớp nhầm gây nhiễu; hook chậm hay treo; cấu hình JSON hỏng sau khi sửa; hai phiên ghi tệp
trạng thái cùng lúc; bảng phản xạ hỏng; đồng hồ máy đổi múi. Ngoài phạm vi: người dùng tự sửa tay cấu hình.

## Phép thử (ca cố ý sai phải trượt)
- Giờ: định dạng, buổi theo mốc (sáng, trưa, chiều, tối, khuya), khoảng cách lượt.
- Khớp: bỏ dấu; trọn từ (một cụm không được khớp vào giữa một từ khác); tối đa 3.
- Lỗi: bảng hỏng, tệp trạng thái khóa hay cấu hình lạ thì mã 0 và không in gì. Tin tự động thì không chèn.
- `cai_hook.py`: cài rồi gỡ ra đúng tệp ban đầu (so băm). Hook Orca còn nguyên. Tệp `.bak` không bị đè.
- Mỗi phép kiểm có ca cố ý sai và vào bước đột biến CI.
- Đo trước khi bật: `hook_nhac.py --thu-lich-su` chạy trên lời người dùng thật (chỉ mục việc 1, ngoài repo).
  Đếm lượt có chèn và đọc mẫu khớp nhầm. Chỉ bật khi khớp nhầm không quá 5% số lượt có chèn và chủ máy duyệt.

## Không làm
- Không chèn nội dung tệp; không thêm hook sự kiện khác; không sửa hay thay hook Orca.
- Không cài khi chưa có số đo khớp nhầm và chưa được duyệt; không ghi cấu hình mà không có bản `.bak`.
