# Quyền sửa
1B ghi kế hoạch theo phát hiện gồm nguyên nhân, tác động, file và hàm, cách sửa, phép thử, điều kiện quay lại rồi dừng. 1C áp dụng trong phạm vi có quyền và mục tiêu rõ ràng. Bảo toàn diff có sẵn. Không sửa dữ liệu vận hành hoặc mở rộng sang xóa file dọn dẹp. Chỉ một writer, lưu before, xác minh nguyên nhân, thay đổi nhỏ, soát diff, kiểm thử mục tiêu rồi hồi quy theo mức được chọn. Dùng after --run để giữ mốc và bảng thay đổi. Nếu 2A chỉ kiểm tra tĩnh và ghi runtime NOT_RUN. Không tự hoàn tác thay đổi của người khác. Nếu chưa đủ quyền, báo hạng mục bị chặn và tiếp tục phần độc lập.

7C là bước riêng sau báo cáo theo điều kiện trong SKILL.md. Chỉ 1C và danh sách tệp được duyệt rõ ràng mới cho phép dọn.
