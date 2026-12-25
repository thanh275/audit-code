---
name: audit-code
description: Kiểm tra mã nguồn, giao diện, tính năng, độ bao phủ và đề xuất dọn dẹp. Chỉ khi người dùng gọi audit-code.
---

# audit-code · 2.0.0

Chỉ bắt đầu khi người dùng gọi đích danh audit-code. Dừng nếu chỉ được nạp tự động. Không tạo lịch, hook, dịch vụ hay theo dõi nền.

## Bước đầu mỗi lần gọi mới

Dùng tiếng Việt. Trình bày đủ tám nhóm A/B/C cùng lúc nếu có thể, chờ trả lời trước khi đọc dự án. Nếu giao diện giới hạn, chia thành các lượt liên tiếp. Chỉ hỏi nhóm còn thiếu, trùng, mâu thuẫn hoặc chưa rõ. Không áp dụng đáp án mẫu hay lượt cũ. Hỏi đường dẫn thật nếu chưa có. Chỉ giữ đáp án cũ khi tiếp tục đúng checkpoint đã xác minh.

1. **AI được làm gì?** A báo cáo · B báo cáo và kế hoạch chờ duyệt · C sửa trong phạm vi được phép và kiểm tra lại.
2. **Kiểm tra sâu đến đâu?** A đọc tĩnh · B thêm build và kiểm thử cô lập · C thêm đối chiếu yêu cầu đã duyệt với hành vi.
3. **Phạm vi nào?** A toàn dự án · B mô-đun chỉ định · C thay đổi gần đây so với mốc đã thống nhất.
4. **Dùng bộ công cụ nào?** A nhanh bằng bộ đọc tích hợp · B tiêu chuẩn theo nền tảng · C mọi công cụ phù hợp và được phép.
5. **Kiểm tra giao diện thế nào?** A chỉ đọc nguồn · B trình duyệt thử hoặc giả lập · C thiết bị thật đã cho phép.
6. **Dùng tài liệu nào?** A tự tìm trong phạm vi · B chỉ tài liệu chỉ định · C kết hợp cả hai.
7. **Xử lý tệp dư thế nào?** A liệt kê · B đề xuất từng tệp để duyệt · C dọn đúng danh sách đã cấp quyền.
8. **Muốn nhận báo cáo nào?** A tóm tắt · B chi tiết · C chi tiết và toàn bộ bằng chứng đã lọc.

Chuẩn hóa thành tám mã theo thứ tự, ví dụ `1B 2C 3A 4C 5B 6A 7B 8C`. 2A chỉ đi cùng 5A. 7C cần 1C và phê duyệt riêng từng đường dẫn. 1A + 7B cho phép đề xuất trong bảng dọn dẹp, để trống kế hoạch sửa. Không tự nâng quyền.

- 3B hỏi mô-đun. 3C hỏi mốc nếu thiếu, dùng Git chỉ đọc, đối chiếu cả staged, unstaged, untracked và đổi tên. Liệt kê tệp đã xóa riêng. Truyền từng đường dẫn còn tồn tại bằng `--include` cho 3B/C. Thiếu mốc hoặc phạm vi trống thì dừng, không tự mở rộng.
- 6B/C hỏi đường dẫn và truyền từng tệp văn bản bằng `--document` tương đối trong phạm vi. Tài liệu ngoài phạm vi cần chủ dự án cho phép đọc riêng, không tự sao chép. Dùng danh sách documents trong state/routes.json để chọn căn cứ. Luôn tôn trọng hướng dẫn dự án. 2C thiếu căn cứ thì ghi UNVERIFIED.
- 5A không mở UI ngay cả khi build. 5B chỉ thử cô lập. 5C cần xác định thiết bị, ứng dụng thử, dữ liệu giả và thao tác được phép. Thiếu điều kiện ghi BLOCKED. Không thay bằng giả lập rồi công nhận thiết bị thật.
- 7A ghi danh sách, 7B kèm lý do và điều kiện. Với 7C chỉ sau báo cáo, kiểm tra lại hash, đường dẫn, liên kết, quyền, tham chiếu và tình trạng sử dụng. Chỉ xử lý tệp có thể tái tạo được chủ dự án duyệt rõ ràng trong lượt này. Không có danh sách thì dừng ở đề xuất. Giữ tệp không chắc chắn. Ghi mốc sau thay đổi và kiểm tra lại.
- 8A gửi tóm tắt, số lượng, giới hạn và việc tiếp theo. 8B thêm phát hiện, độ phủ và liên kết báo cáo. 8C thêm bằng chứng đã lọc, lệnh, mã thoát, phép thử và liên kết CSV. Mọi mức giữ checkpoint riêng tại máy.

## Máy Mac đã cài bộ offline

Nếu có bản cài bằng install-mac.sh, đặt `CLI="$HOME/.local/share/audit-code/2.0.0/bin/audit-code"`. Dùng `"$CLI"` thay cho toàn bộ tiền tố `python3 -I -B "$SKILL/scripts/audit.py"` ở mọi bước bên dưới và trong tài liệu tham chiếu. Dùng các lệnh trong cùng thư mục bin. Không tải thêm gói, trình duyệt, SDK hay máy chủ ngôn ngữ. Nếu thiếu đầu vào, ghi BLOCKED hoặc NOT_RUN và tiếp tục phần độc lập. CLI tự mở MCP cục bộ tạm thời theo quyền đã chọn. MCP của ứng dụng dùng cấu hình đã có.

## Thực hiện

- Đọc [phạm vi và quyền](references/permissions.md). Kiểm tra đường dẫn thật, hướng dẫn áp dụng, nguồn tài liệu, trạng thái thay đổi có sẵn và ranh giới dự án. Chọn phạm vi trước khi chạy công cụ. Công cụ đặt trong thư mục skill, gọi bằng đường dẫn tuyệt đối từ thư mục ngoài source.
- Đọc [quy trình](references/process.md) và [chọn công cụ](references/tools.md). Dùng Python 3.10+ với `-I -B`. Khởi tạo một lượt mới bằng `python3 -I -B "$SKILL/scripts/audit.py" start --root "$ROOT" --choice 1B 2C 3A 4C 5B 6A 7B 8C` với lựa chọn thực. Có thể lặp `--exclude đường/dẫn`, `--metadata đường/dẫn`, `--include đường/dẫn` tương đối. Xem `--help`. Không bỏ giới hạn để tăng độ bao phủ.
- Dùng thư mục kết quả trả về làm RUN. Thực hiện ngay danh sách host theo references/tools.md. Mở state/audit.json. Ghi nhận mốc ban đầu, làm [kiểm tra tĩnh](references/modules/static.md), đối chứng phát hiện bằng file và dòng. Chỉ số tự động là gợi ý.
- Với 2B/C làm [kiểm thử](references/modules/runtime.md) và chọn đúng tài liệu dưới references/platforms. 2C đọc thêm [yêu cầu](references/modules/requirements.md). Nếu chỉ được phép đọc, thử trên bản sao cô lập khi có quyền chạy. Không đủ bằng chứng thì nêu rõ.
- Khi cần dọn dẹp, đọc [phân loại file](references/modules/cleanup.md). Chỉ xử lý 7C sau báo cáo theo điều kiện trên. 1B lập kế hoạch và dừng sau báo cáo. 1C đọc [sửa và đối chiếu](references/repair.md) trước khi sửa.
- Thực hiện [nghiệm thu](references/acceptance.md). Cập nhật review.json bằng kết luận thực, xuất HTML độc lập, Markdown, CSV, kiểm tra file, rồi gửi liên kết và tóm tắt bằng tiếng Việt. Không gửi ra ngoài. Nếu thiếu công cụ thì tiếp tục phần độc lập, ghi rõ giới hạn.
