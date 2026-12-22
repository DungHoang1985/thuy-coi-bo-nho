# Hướng C · Điều kiện báo đủ

Đề xuất trên `42f7b23`. Số trong bảng theo thứ tự phát hiện của báo cáo xác nhận hẹp.

**Một phép kiểm cho bốn lệnh.** Tại mốc đọc, lấy tập dữ liệu danh mục yêu cầu trừ tập đã xác minh trong gói. Chỉ đặt `day_du=True` khi hiệu rỗng, danh mục đáng tin và không có lỗi. Chép, kiểm, khôi phục và dựng lại không tự suy ra đủ từ cỡ tệp hay thành công ghi đầu ra.

| Điểm | Bất biến |
|---|---|
| 1, 2, 5, 8 | Giữ khóa. Trước khi cần Drive, ghi bền khóa phiên, độ dài, SHA-256 từng bản hoàn chỉnh đã thấy. Băm lại dù cỡ và mtime trùng. Giữ bản chụp chờ trên máy tới khi gói hoặc bản chờ mới đã ghi bền chứa đúng tiền tố cũ. Nguồn cụt, đổi tiền tố hoặc mất khi còn nợ thì giữ bằng chứng và báo động. Bản rỗng không cho hoãn dòng đầu. |
| 4, 6, 9 | Danh mục theo gốc Drive giữ cả gói vắng và quan sát chưa giải quyết từ bản cũ. Bỏ danh sách mọi gói trước trong gói mới. Mất danh mục thì nhận lại gói để cứu dữ liệu, vẫn báo thiếu lịch sử. |
| 7, 10, 13 | Drive chỉ thêm gói tự đứng. Bỏ kiểm nhanh. Đọc tuần tự, so SHA-256 gói với danh mục và từng mục với manifest trong. Đối chiếu hai chiều cả manifest lẻ, tên, cỡ, băm và nội dung bản ngoài. Chỉ gỡ lỗi sau khi kiểm lại đạt. |
| 11, 12 | Khôi phục và dựng lại tính cả phần chưa lên Drive. Chỉ tính lịch trong gói tốt hiện có. Đóng bù lịch thiếu dù nguồn đứng yên. |
| 3 | Đưa vào gói ngay dòng đầu hoặc ở lượt đạt 1 MiB tăng thêm hay 2 giờ. Sau 10 phút yên, chỉ tiếp tục hoãn phần nối đúng tiền tố và không quá 1% bản tốt. Trần cố định tránh hoãn hàng chục MiB ở phiên lớn. Đo chi phí 100 lượt. |

**Khoảng mất.** Nếu ổ làm việc còn nguyên, mất nguồn sau lượt thành công mất 0 byte hoàn chỉnh đã ghi bền. Trước khi ghi bền hoặc nếu mất cả ổ, không có trần tuyệt đối. Giữa hai lượt hoặc khi Drive lỗi có thể vượt cả hai mốc. Chỉ xác nhận bản Drive đọc tại máy.

**Mã thoát.** `0` đủ theo lệnh, hoặc đủ trừ phiên Codex không còn trên máy (`trang_thai=du_tru_codex_vang`, `day_du=False`, xem `THIET-KE-NGUON-VANG.md`). Riêng chép được phép hoãn trong ngưỡng khi bản chờ đã kiểm bền, phải in `day_du=False`, tuổi và số byte chờ. `1` lỗi hoặc kiểm/dựng chưa đủ. Lỗi ghi đích dừng ngay. `2` sai tham số, cấu hình hoặc Drive vắng sau khi ghi nhận nguồn. `3` bận khóa. `4` đã khôi phục nhưng chưa chứng minh đủ hoặc mới nhất.

**Kiểm chứng.** Mỗi bất biến có ca cố ý sai. Thử cắt, đổi, làm vắng nguồn hoặc gói cho cả chép và kiểm. So băm tệp Drive cũ trước và sau lượt thật, yêu cầu 0 đổi, 0 mất.
