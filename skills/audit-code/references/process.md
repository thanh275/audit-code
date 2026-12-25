# Vòng đời
Đặt SKILL là thư mục chứa SKILL.md. ROOT là đường dẫn tuyệt đối do người dùng chỉ định. RUN do lệnh start in ra trong ~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/<tên>-<mã>/<UTC>-<id>.

1. Xem danh sách tầng đầu. Xác định phạm vi, nguồn và loại trừ. --include giới hạn theo đường dẫn tương đối, --exclude bỏ qua cả cây, --metadata chỉ thống kê tên, loại, cỡ và mốc sửa. Chúng không cấp quyền mới. Mọi giới hạn phải được ghi vào báo cáo.
2. start yêu cầu đủ tám lựa chọn, dựng bản đồ, kiểm kê, lưu trạng thái và review.json ngoài dự án. tools chỉ kiểm tra khả năng tìm thấy. Kiểm tra bản đồ và chỗ bị bỏ qua. Đối chiếu với hệ thống build thực, phân biệt mã sinh, mã phụ thuộc, fixture và mã tự viết.
3. Xử lý lần lượt các mục AUD. Với mỗi mục lưu bằng chứng đã lọc theo acceptance.md. Chốt từng nhóm bằng cách lưu review.json rồi chạy `python3 -I -B "$SKILL/scripts/audit.py" render --run "$RUN"`. Để tiếp tục, dùng `resume --run "$RUN"` để so sánh trạng thái file hiện tại với mốc đọc gần nhất. Xem thay đổi và vô hiệu kết luận chịu ảnh hưởng. Không tái sử dụng PASS cũ khi đầu vào liên quan thay đổi.
4. Tổng hợp bằng render, kiểm tra bằng validate. Không gắn nhãn đã hoàn tất kiểm thử chỉ vì render thành công. Nếu thay đổi source đã duyệt, dùng after và xem diff trước khi render lại. Để đổi phạm vi, tạo lượt mới, không ghi đè lượt trước.
