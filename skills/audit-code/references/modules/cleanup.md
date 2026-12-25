# Phân loại file, chỉ đề xuất
Ghi mỗi file một dòng. Tính kích thước logic, thời điểm, nguồn tạo, nơi đang tham chiếu, bản tương ứng và lý do. So hash chính xác cho bản trùng được phép đọc. Kiểm tra script, launcher, manifest, đường dẫn tương đối, giao diện, cấu hình, liên kết động và chính sách lưu. Tách bốn nhóm.
- DỌN: có thể sinh lại, không cần cho phiên đang hoạt động và không phải bằng chứng duy nhất. Ví dụ metadata Finder và cache biên dịch có mã nguồn gốc. Nêu điều kiện còn phải kiểm tra khi dọn.
- LƯU TRỮ: báo cáo cũ có giá trị lịch sử. Chỉ đề xuất chuyển sau khi xác nhận không còn liên kết, có bản thay thế, không phá manifest hoặc biên nhận.
- GIỮ: tài liệu hiện hành, phụ thuộc đã biết, worktree, bản chuẩn, bản sao khôi phục, lịch sử có tranh chấp.
- XEM LẠI: chưa xác định quyền sở hữu, nguồn tạo, nhu cầu hay trạng thái sử dụng. Không đếm vào dung lượng có thể dọn.
Không gắn nhãn dọn chỉ dựa vào tuổi file, tên, không có tham chiếu tĩnh hoặc không được Git theo dõi. Tách kích thước logic khỏi dung lượng có thể thu hồi. Không tạo lệnh xóa tự động.

7C là bước riêng sau báo cáo theo điều kiện trong SKILL.md. Chỉ 1C và danh sách tệp được duyệt rõ ràng mới cho phép dọn.
