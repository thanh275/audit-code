# Tự điều phối công cụ

Dùng `doctor` xác minh gói Mac và `tools` kiểm tra đường dẫn. Xem `state/routes.json`, `09_CONG_CU.csv`, `10_LO.csv`, `11_TEP_CONG_CU.csv`. Tệp thực thi có mặt chỉ là phát hiện. RAN có bằng chứng theo tệp. SUBMITTED xác nhận đã gửi đầu vào và có phản hồi chung. BLOCKED, PARTIAL hay UNVERIFIED cần ghi giới hạn hoặc thử lại. Không đánh dấu PASS từ bắt tay MCP, phiên bản hoặc chỉ số tiến trình.

| Chế độ | Tự chạy theo loại đầu vào đã lọc | Giới hạn |
|---|---|---|
| 4A | Kiểm kê SQLite, Git cục bộ nếu có, đọc phân đoạn, AST Python, ký hiệu, luồng, quan hệ liên lô, trùng hash | Không gọi MCP. 2B/C vẫn có thể sử dụng bộ thử đã duyệt. |
| 4B | Thêm ast-grep, Codebase Memory MCP, Serena, ShellCheck, Lychee | Theo ngữ pháp và tệp phù hợp. Không chạy code đích trong bước này. |
| 4C | Thêm Context Mode, jscpd, deslop-please, dependency-cruiser, Syft | Chỉ số theo lô. Đối chiếu đồ thị liên lô và trình biên dịch. |
| 5B có ca web được phép | Chromium, Playwright, axe-core, Pixelmatch nếu có tham chiếu. 4B/C thêm Playwright MCP để lấy cây trợ năng ở trang đầu | Trang cục bộ qua nguồn giả, không có hồ sơ người dùng. |

- ast-grep dùng 29 ngữ pháp trong `scripts/languages.py`. Tìm gốc cây và nút ERROR. Đối chiếu trình biên dịch vì ký hiệu thiếu có thể được parser tự phục hồi.
- Codebase Memory MCP lập chỉ mục bản sao của mỗi lô và trả tổng nút, cạnh. Serena hỏi tổng quan ký hiệu từng tệp Python hoặc JavaScript/TypeScript tương thích, nhiều yêu cầu đọc trên cùng máy chủ. Không giả định lô chứa mọi đường gọi.
- ShellCheck chạy cho .sh và .bash. Lychee đối chiếu liên kết tương đối với bảng tệp nội bộ, không kiểm tra URL ngoài. Context Mode chỉ nhận thống kê phần mở rộng và truy vấn lại chỉ mục tổng hợp.
- jscpd đối chiếu từng đường dẫn với kết quả của lô. Đầu vào dưới 5 đơn vị cú pháp được đếm riêng trong lệnh đo độ phức tạp. RAN kèm token count only chỉ xác nhận đã đếm, chưa so đoạn trùng. Đầu vào không có bằng chứng đối chiếu giữ UNVERIFIED. Cặp trùng toàn tệp còn được nhóm theo SHA-256 xuyên lô. deslop-please chia lô theo tám bộ đọc, dựng tệp mô tả tối thiểu chỉ trong vùng tạm và xác nhận từng đường dẫn trong chỉ mục trước khi ghi RAN. Chỉ số bảo trì là tổng của lô. Quan hệ trong bố cục mô phỏng có thể khác dự án thật. Tệp bị bộ đọc bỏ qua nhận UNVERIFIED. dependency-cruiser kiểm tra mô-đun JS/TS. Syft thống kê gói từ manifest được chọn, không khẳng định đã thấy mọi thư viện.
- Xem `pending --kind host` cho việc còn lại. AI tự dùng lệnh đã xem xét từ môi trường phù hợp nếu có đủ quyền, ví dụ TypeScript, Pyright, Knip với cấu hình đã kiểm tra, SDK, build, test, Lighthouse, thiết bị và công cụ vệ sinh phòng vệ. Không tự tải. Nếu không có môi trường thì ghi BLOCKED và nguyên nhân, nếu không áp dụng thì N/A có căn cứ.
- Máy chủ tích hợp chạy trực tiếp qua stdio trong bản sao riêng, không cần sửa cấu hình Codex/Hermes. `~/.local/share/audit-code/3.0.0/mcp.toml` chỉ là mẫu tự chọn. Hạn chế Context Mode trong host ở ba công cụ chỉ mục, tìm kiếm và thống kê.
- Bảng trạng thái không thay thế phần AI đối chiếu. Đọc `modules/static.md` và `modules/runtime.md`. Khi công cụ thiếu, ghi bộ đọc dự phòng thực sự dùng và phần còn thiếu.
