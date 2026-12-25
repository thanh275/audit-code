# Điều phối theo nhu cầu
Chạy tools để kiểm kê. Trên Mac đã cài offline, chạy `"$CLI" tools`. Dùng lệnh trong thư mục bin của bộ cài. Cấu hình mẫu MCP nằm ở `~/.local/share/audit-code/2.0.0/mcp.toml`. Serena đi kèm Pyright và TypeScript Language Server. Với ngôn ngữ khác ưu tiên đồ thị và AST khi chưa có máy chủ ngôn ngữ. Kiểm tra phiên bản, đường dẫn và kết quả chạy riêng. Đọc registry Harness tại máy nếu có. Ưu tiên lệnh chuẩn trong repo đã xác minh và không thay đổi trust. Tách phát hiện binary, chạy được, đọc được dự án và xác minh chức năng.

- Codebase Memory MCP cho đồ thị, Serena cho symbol gốc, nơi gọi và tham chiếu. Chỉ kích hoạt trên nguồn đã cho phép, trên bản sao khi công cụ sinh cấu hình. Nếu không có, dùng AST, ast-grep, rg và đối chiếu thủ công. deslop-please cho gợi ý bảo trì. Không chạy chế độ sửa tự động.
- Thư mục nguồn sạch đã chọn, ngoài thư mục thật, không có config tự chạy. jscpd cho trùng lặp, Knip và Dependency Cruiser cho JS/TS. Xem entry động trước khi kết luận. MegaLinter chỉ dùng khi đã có môi trường tương thích, tắt fix và kết nối ra ngoài. Lychee chỉ kiểm tra nội bộ với --offline. Syft xuất SBOM trên bản sao sạch, tắt cập nhật. Không ghi nguyên path máy vào báo cáo chia sẻ.
- Kiểm tra phòng vệ trên dữ liệu được phép bằng ClamAV khi có cơ sở chữ ký còn dùng được, hoặc malcontent nếu phù hợp. Ghi phạm vi, ngày dữ liệu và giới hạn. Khi được phép kiểm tra vệ sinh dữ liệu, chỉ dùng bản đã lọc với Gitleaks ở chế độ che toàn bộ giá trị. Không tìm hay sử dụng bí mật thật. Thiếu điều kiện thì ghi NOT_RUN hoặc BLOCKED.
- Web dùng Playwright Test, axe-core và Lighthouse. Kiểm thử mobile dùng Maestro hoặc test native sẵn có. Swift Snapshot Testing và Pact chỉ khi dự án đã tích hợp. Đọc tài liệu từng nền tảng để giới hạn kết luận. Không tải phụ thuộc trong chế độ tĩnh.

### MCP trong bản Mac offline

- `audit_graph` và `audit_symbols` dùng Codebase Memory và Serena cho dự án được phép. Cô lập bản sao khi sinh cấu hình hoặc cache.
- `audit_context` dùng Context Mode để lập chỉ mục và tìm lại tài liệu đã lọc bằng ctx_index và ctx_search. Chỉ dùng dữ liệu giả hoặc nội dung được duyệt. Không chạy lệnh qua Context Mode, không cài hook.
- `audit_browser` dùng Playwright MCP và Chromium với hồ sơ tách biệt khi có quyền kiểm thử giao diện 2B/C. Chỉ mở địa chỉ thử cho phép. Dùng Playwright Test hoặc kiểm thử của dự án để kiểm chứng hành vi. Không bật trình duyệt trong 2A.
- Tên trên là cấu hình mẫu. Nếu host đã có MCP tương đương, xác minh khả năng trước khi dùng, không đăng ký bản trùng. Bộ nguồn kèm theo không tự cấp quyền cài đặt hoặc chạy tích hợp khác.

## Thực thi tự động V2

Ngay sau start, đọc state/routes.json. Với after đọc state/<snapshot>-routes.json. Đối chiếu automatic với tests trong review.json. RAN chỉ chứng minh đã có kết quả. Bộ đọc Python áp dụng cho mọi mức. 4B/C trên Mac chạy công cụ cố định trong sandbox không ra mạng trên bản sao tạm tối đa 500 tệp nguồn đã lọc. Codebase Memory lập chỉ mục, Serena lấy ký hiệu tệp đầu tiên phù hợp, ast-grep kiểm tra một ngôn ngữ, ShellCheck tối đa 50 tệp nếu có. 4C thêm jscpd. Nêu giới hạn mẫu và tiếp tục kiểm tra các phần chưa bao phủ. Không tự ghép kết quả mẫu thành PASS.

AI phải tự xử lý lần lượt mọi mục host phù hợp mà không chờ người dùng nhắc, trong quyền đã chọn. Đọc hướng dẫn nền tảng và chọn bổ sung theo manifest khi thiếu dấu hiệu từ đuôi tệp. Không tự chạy mã dự án trong 2A. Dùng bản sao sạch, công cụ tin cậy, cấu hình đã duyệt và dữ liệu giả. Thay từng dòng NOT_RUN tương ứng bằng phạm vi, lệnh, kết quả và bằng chứng thật hoặc BLOCKED kèm lý do. Nếu không áp dụng ghi N/A. Không gọi lại MCP trùng cho cùng bằng chứng.

- isolated-build-test dùng lệnh chuẩn đã kiểm tra trong bản sao. requirements lập ma trận yêu cầu, mã và kiểm thử. 4A vẫn thực hiện phần người dùng yêu cầu ở 2B/C.
- audit_context chỉ lập chỉ mục phần đã lọc cần tra cứu nhiều lần. audit_browser chỉ dùng trang thử và đúng thiết bị đã chọn. Nếu thiếu đăng ký, dùng MCP tương đương đã duyệt hoặc công cụ cục bộ tương ứng. Không tự đăng ký, đổi trust hoặc điều khiển phiên đang chạy.
- Đối chiếu tổng công cụ được chọn, đã chạy, bị chặn, không áp dụng, tên MCP và bằng chứng. Kiểm tra các mục còn NOT_RUN trước khi bàn giao. Báo phần chưa làm. Nếu chưa có kết luận thực thì gọi là bản nháp.
