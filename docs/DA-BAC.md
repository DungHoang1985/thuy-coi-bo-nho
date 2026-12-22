# Các cách đã bác và vì sao

Việc 1 (giữ hội thoại lên Drive) đi qua bốn thiết kế trước khi chốt hướng C (mỗi lượt một gói `.tar.zst` bất
biến + manifest, `docs/THIET-KE-HUONG-C.md`). Ghi lại để không quay lại đường cũ. Tệp do các thiết kế cũ lỡ
ghi lên Drive (`hoi-thoai/`, `chi-muc/`, các bản `.v-`, `.cu-`, `.n-`) KHÔNG xóa; công cụ chỉ liệt kê, chỉ mục
vẫn đọc bản đầy đủ, bỏ qua `.n-`.

## 1. Chép từng tệp, giữ bản cũ bằng `.cu-` / `.v-<băm>` (lần 1–2, commit `4a21128`, `df6ca27`, `43fc9fa`)

- Ý: chép mỗi tệp `.jsonl` sang thư mục Drive cùng tên; tệp đổi thì thay thẳng nếu bản cũ là tiền tố, không
  thì giữ bản cũ dưới tên `.cu-<băm>`, sau đổi thành `.v-<băm>` (chỉ thêm).
- Vì sao bỏ:
  - Bản đầu ghi đè tệp trên Drive (`os.replace`): ngắt giữa chừng hay Drive đồng bộ xen vào là mất bản cũ.
    Kiểm mù chỉ ra đường mất dữ liệu; phải đổi sang «chỉ tạo tệp mới».
  - Khi đã chỉ thêm, mỗi lần một phiên đang chạy lớn lên là một bản đầy đủ mới: phiên dài vài chục MiB sinh
    hàng chục bản, dung lượng nhân lên.
  - Hàng nghìn tệp nhỏ trên Drive: đối chiếu chậm, mỗi tệp một đường lỗi riêng (tệp tạm, đổi tên, sổ chép).
  - Bản đầu còn ghi `~/.claude/settings.json` để nâng `cleanupPeriodDays`: rủi ro hỏng cấu hình. Đã bỏ, công
    cụ chỉ đọc.

## 2. Đoạn nối `.n-<vị trí>-<băm>` (lần 3, commit `cec3b3f`)

- Ý: tệp ghi nối thì chỉ lưu phần mới thêm thành một đoạn, kèm vị trí và băm phần đầu; ghép chuỗi đoạn để dựng
  lại bản đầy đủ.
- Vì sao bỏ:
  - Một đoạn không tự đứng được: mất hay hỏng một đoạn trước là cả chuỗi sau vô dụng.
  - Ghép chuỗi, kiểm băm từng mắt xích, nhớ mọi phần trong sổ: nhiều trạng thái, nhiều đường lỗi; kiểm mù vẫn
    tìm ra ca mất dữ liệu sau ba lượt sửa.
  - Khôi phục cần chính công cụ để ghép, không mở thẳng được.

## 3. Chỉ chép tệp đã ngừng ghi ít nhất 60 phút (lần 4, commit `676fa36`)

- Ý: bỏ đoạn nối; chỉ chép tệp không đổi ít nhất 60 phút, mỗi bản trên Drive là một tệp đầy đủ.
- Vì sao bỏ:
  - Phiên chạy liên tục nhiều giờ (worker dài, phiên điều phối) không bao giờ yên đủ 60 phút: phần đó không
    được giữ, khoảng có thể mất không có trần.
  - Vẫn là chép từng tệp, giữ nguyên các nhược điểm của cách 1.
  - Dừng giữa chừng khi chủ máy chọn hướng C (20/12/2026); phần dùng chung (quét nguồn, lọc, chỉ mục, phép
    thử) được giữ lại.

## 4. Dùng công cụ sao lưu có sẵn: restic hoặc kopia, đẩy qua rclone (đề xuất bên ngoài, không làm)

- Ý: giao chống trùng, nén, snapshot bất biến, kiểm toàn vẹn cho restic/kopia; đẩy lên Drive qua rclone (API),
  bỏ thư mục Google Drive for desktop.
- Vì sao không chọn:
  - Thêm chương trình ngoài phải cài và cập nhật; chủ máy muốn Python thuần, không cài thêm.
  - rclone cần OAuth hay dự án Google Cloud; token nằm trong `rclone.conf` dạng chữ thường nếu không mã hóa,
    khó kiểm soát việc che bí mật. Bật mã hóa kho thì phải giữ thêm mật khẩu.
  - Lấy lại một tệp phải dùng lệnh restic/kopia hay gắn ổ, không mở thẳng trên Drive.
  - Lưu qua thư mục Drive for desktop không cần token, mất mạng vẫn ghi, có mạng tự đồng bộ.
- Hướng C lấy ý «gói bất biến theo lô + manifest» từ chính các đề xuất này, nhưng làm bằng thư viện chuẩn
  Python 3.14 (`tarfile` + `compression.zstd`).

## 5. Tự xác nhận phiên Codex vắng bằng dấu quan sát (PR #18, commit `269aabe`, `8763749`)

- Ý: ghi bảng `quan_sat` mỗi lần thấy tệp; hai lượt thấy cùng cỡ và băm, yên 24 giờ, bản lưu còn trong gói thì
  tệp vắng được tự nhận là «đã lưu đủ». Có thêm nhánh so giờ ISO cho danh mục cũ và trần 120 tệp hay 25%.
- Vì sao bỏ:
  - Dấu quan sát chỉ nói về lúc nhìn thấy, không chứng minh được tệp không ghi thêm trước khi mất. Kết luận
    «đủ» luôn mạnh hơn bằng chứng.
  - Mỗi vòng soát lại lòi thêm đường mất dữ liệu mà báo đủ: lượt kiểm thấy phần mới nhưng không hủy dấu; dấu
    ghi trước lượt chụp thứ hai khi gói tạm vắng; lượt đóng gói khác chạy chồng bị ghi đè việc hủy; `--kiem`
    thấy phần mới nhưng chỉ đọc nên không hủy được.
  - Thêm bảng, thêm trạng thái phải hủy đúng lúc ở nhiều chỗ, và phép kiểm phải mở danh mục để ghi.
- Thay bằng trạng thái thứ ba, chỉ nói điều biết chắc: `docs/THIET-KE-NGUON-VANG.md`.

## Giới hạn còn lại của hướng C (không phải cách bác, ghi để khỏi tưởng đã giải)

- «Đọc lại khớp SHA-256» đọc bản trên ổ G: (bộ đệm cục bộ của Google Drive for desktop), CHƯA chứng minh tệp
  đã lên mây. Kiểm qua API Drive chưa làm (cần thư viện hay khóa).
