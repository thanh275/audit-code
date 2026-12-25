# Đối chiếu tĩnh

1. AUD-01 và 02 xác định ứng dụng, ngôn ngữ, nền tảng, thư viện, điểm build, mô-đun lớn và bộ sinh mã. Đối chiếu tệp đủ điều kiện với SHA-256, tệp metadata, dữ liệu nhị phân, lỗi và biên loại trừ. 9B lọc thư mục phụ thuộc theo tên, cần rà soát thêm thư mục tự đặt tên. 9C thêm phụ thuộc phù hợp. Kiểm tra cả phạm vi chưa theo dõi.
2. AUD-03 xem HEAD, mốc, nhánh cần thiết, trạng thái cây làm việc, phần bị xoá, Git lồng và mã chưa checkout. 3C áp dụng theo đường dẫn. So sánh blob thô nên bộ lọc Git hoặc chuẩn hóa dòng có thể gây khác biệt. Không tự theo kho ngoài, symlink, hardlink, worktree liên kết hoặc submodule chưa duyệt.
3. AUD-04 đến 07 dùng điểm vào, ký hiệu, khai báo thư viện, đường gọi, màn hình và thao tác để nối yêu cầu với luồng. `20_PHU_THUOC.csv` phân biệt đường dẫn cụ thể, ứng viên tên mô-đun và khớp tên duy nhất. Xác nhận bằng mã và công cụ ngữ nghĩa. Nhãn tự dò có thể trùng, thiếu hoặc là ví dụ.
4. AUD-08 và 09 đối chiếu điều kiện, thứ tự xử lý, chuyển trạng thái, hủy, thử lại, ý nghĩa khi dữ liệu rỗng và hành vi khi có lỗi. Ghi chính xác điều kiện, hàm và nơi gọi. Không kết luận đúng nghiệp vụ từ cú pháp.
5. AUD-10 và 11 rà nhánh không được dùng, tệp giống nhau và đoạn lặp. Phân biệt điểm vào framework, API công khai, mã đăng ký động, test và bản sinh. Không tự xóa theo số lần xuất hiện.
6. AUD-12 và 13 lần luồng đọc, chuyển đổi, cập nhật, hiển thị, lưu, phục hồi và liên kết. Đối chiếu nguồn phụ thuộc, manifest, chữ ký hoặc hash có sẵn. Chỉ ghi dấu hiệu bất thường đã xác minh, không mở hay phát tán dữ liệu riêng.

Đọc văn bản UTF-8 theo khối 256 KiB. Dòng dài được chia với phần giao. AST Python trong bộ đọc riêng dùng ngưỡng 4, 12, 24 MiB theo 14A/B/C để đổi sang phân tích dòng. Không dừng đọc nội dung do kích thước này. Xem từng phương pháp ở `03_KIEM_KE.csv`. Tệp không UTF-8 hoặc chứa byte NUL được ghi riêng, không coi là đã đọc. Tệp có dấu hiệu dữ liệu riêng bị hạn chế sao chép. Tên và mẫu chỉ là hàng rào hỗ trợ.
