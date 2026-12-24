# Điều phối theo nhu cầu
Chạy tools để kiểm kê. Trên Mac đã cài offline, chạy `"$CLI" tools`. Dùng lệnh trong thư mục bin của bộ cài. Cấu hình mẫu MCP nằm ở `~/.local/share/audit-code/1.1.0/mcp.toml`. Serena đi kèm Pyright và TypeScript Language Server. Với ngôn ngữ khác ưu tiên đồ thị và AST khi chưa có máy chủ ngôn ngữ. Kiểm tra phiên bản, đường dẫn và kết quả chạy riêng. Đọc registry Harness tại máy nếu có. Ưu tiên lệnh chuẩn trong repo đã xác minh và không thay đổi trust. Tách phát hiện binary, chạy được, đọc được dự án và xác minh chức năng.

- Codebase Memory MCP cho đồ thị, Serena cho symbol gốc, nơi gọi và tham chiếu. Chỉ kích hoạt trên nguồn đã cho phép, trên bản sao khi công cụ sinh cấu hình. Nếu không có, dùng AST, ast-grep, rg và đối chiếu thủ công. deslop-please cho gợi ý bảo trì. Không chạy chế độ sửa tự động.
- Thư mục nguồn sạch đã chọn, ngoài thư mục thật, không có config tự chạy. jscpd cho trùng lặp, Knip và Dependency Cruiser cho JS/TS. Xem entry động trước khi kết luận. MegaLinter chỉ dùng khi đã có môi trường tương thích, tắt fix và kết nối ra ngoài. Lychee chỉ kiểm tra nội bộ với --offline. Syft xuất SBOM trên bản sao sạch, tắt cập nhật. Không ghi nguyên path máy vào báo cáo chia sẻ.
- Kiểm tra phòng vệ trên dữ liệu được phép bằng ClamAV khi có cơ sở chữ ký còn dùng được, hoặc malcontent nếu phù hợp. Ghi phạm vi, ngày dữ liệu và giới hạn. Khi được phép kiểm tra vệ sinh dữ liệu, chỉ dùng bản đã lọc với Gitleaks ở chế độ che toàn bộ giá trị. Không tìm hay sử dụng bí mật thật. Thiếu điều kiện thì ghi NOT_RUN hoặc BLOCKED.
- Web dùng Playwright Test, axe-core và Lighthouse. Kiểm thử mobile dùng Maestro hoặc test native sẵn có. Swift Snapshot Testing và Pact chỉ khi dự án đã tích hợp. Đọc tài liệu từng nền tảng để giới hạn kết luận. Không tải phụ thuộc trong chế độ tĩnh.

### MCP trong bản Mac offline

- `audit_graph` và `audit_symbols` dùng Codebase Memory và Serena cho dự án được phép. Cô lập bản sao khi sinh cấu hình hoặc cache.
- `audit_context` dùng Context Mode để lập chỉ mục và tìm lại tài liệu đã lọc bằng ctx_index và ctx_search. Chỉ dùng dữ liệu giả hoặc nội dung được duyệt. Không chạy lệnh qua Context Mode, không cài hook.
- `audit_browser` dùng Playwright MCP và Chromium với hồ sơ tách biệt khi có quyền kiểm thử giao diện 2B/C. Chỉ mở địa chỉ thử cho phép. Dùng Playwright Test hoặc kiểm thử của dự án để kiểm chứng hành vi. Không bật trình duyệt trong 2A.
- Tên trên là cấu hình mẫu. Nếu host đã có MCP tương đương, xác minh khả năng trước khi dùng, không đăng ký bản trùng. Bộ nguồn kèm theo không tự cấp quyền cài đặt hoặc chạy tích hợp khác.
