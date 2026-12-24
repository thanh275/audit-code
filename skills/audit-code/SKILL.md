---
name: audit-code
description: Kiểm tra mã nguồn, giao diện, tính năng, độ bao phủ và đề xuất dọn dẹp. Chỉ khi người dùng gọi audit-code.
---

# audit-code · 1.1

Chỉ bắt đầu khi người dùng gọi đích danh audit-code. Dừng nếu chỉ được nạp tự động. Không tạo lịch, hook, dịch vụ hay theo dõi nền.

## Bước đầu mỗi lần gọi mới

Trước khi kiểm tra dự án, hỏi cùng lúc và chờ trả lời. Không dùng lại lựa chọn cũ cho lượt mới. Nếu người dùng đã ghi rõ cả hai lựa chọn ngay trong lệnh gọi thì nhắc lại và áp dụng. Hỏi riêng đường dẫn chỉ khi chưa xác định được.

1. **Bạn muốn AI làm gì với kết quả?** A chỉ báo cáo, B báo cáo và lập kế hoạch sửa để bạn duyệt, C sửa trong phạm vi được phép và kiểm tra lại.
2. **Bạn muốn kiểm tra sâu đến đâu?** A đọc mã nguồn, không chạy dự án. B thêm build và thử hành vi trong môi trường thử. C thêm đối chiếu yêu cầu đã duyệt với mã và hành vi thực tế.

Ví dụ trả lời `1B 2C`. Nếu thiếu một lựa chọn chỉ hỏi phần còn thiếu. Tiếp tục cùng lượt bằng checkpoint đã đối chiếu thì giữ hai lựa chọn, trừ khi chủ dự án đổi ý.

## Máy Mac đã cài bộ offline

Nếu có bản cài bằng install-mac.sh, đặt `CLI="$HOME/.local/share/audit-code/1.1.0/bin/audit-code"`. Dùng `"$CLI"` thay cho toàn bộ tiền tố `python3 -I -B "$SKILL/scripts/audit.py"` ở mọi bước bên dưới và trong tài liệu tham chiếu. Dùng các lệnh trong cùng thư mục bin. Không tải thêm gói, trình duyệt, SDK hay máy chủ ngôn ngữ. Nếu thiếu đầu vào, ghi BLOCKED hoặc NOT_RUN và tiếp tục phần độc lập. Chỉ dùng MCP khi ứng dụng khách đã được cấu hình và quyền của dự án cho phép.

## Thực hiện

- Đọc [phạm vi và quyền](references/permissions.md). Kiểm tra đường dẫn thật, hướng dẫn áp dụng, nguồn tài liệu, trạng thái thay đổi có sẵn và ranh giới dự án. Chọn phạm vi trước khi chạy công cụ. Công cụ đặt trong thư mục skill, gọi bằng đường dẫn tuyệt đối từ thư mục ngoài source.
- Đọc [quy trình](references/process.md) và [chọn công cụ](references/tools.md). Dùng Python 3.10+ với `-I -B`. Khởi tạo một lượt mới bằng `python3 -I -B "$SKILL/scripts/audit.py" start --root "$ROOT" --choice 1B 2C` với lựa chọn thực. Có thể lặp `--exclude đường/dẫn`, `--metadata đường/dẫn`, `--include đường/dẫn` tương đối. Xem `--help`. Không bỏ giới hạn để tăng độ bao phủ.
- Dùng thư mục kết quả trả về làm RUN. Mở state/audit.json. Ghi nhận mốc ban đầu, làm [kiểm tra tĩnh](references/modules/static.md), đối chứng phát hiện bằng file và dòng. Chỉ số tự động là gợi ý.
- Với 2B/C làm [kiểm thử](references/modules/runtime.md) và chọn đúng tài liệu dưới references/platforms. 2C đọc thêm [yêu cầu](references/modules/requirements.md). Nếu chỉ được phép đọc, thử trên bản sao cô lập khi có quyền chạy. Không đủ bằng chứng thì nêu rõ.
- Khi cần dọn dẹp, đọc [phân loại file](references/modules/cleanup.md). Không xóa dữ liệu trong khi audit. 1B lập kế hoạch và dừng sau báo cáo. 1C đọc [sửa và đối chiếu](references/repair.md) trước khi sửa.
- Thực hiện [nghiệm thu](references/acceptance.md). Cập nhật review.json bằng kết luận thực, xuất HTML độc lập, Markdown, CSV, kiểm tra file, rồi gửi liên kết và tóm tắt bằng tiếng Việt. Không gửi ra ngoài. Nếu thiếu công cụ thì tiếp tục phần độc lập, ghi rõ giới hạn.
