# English

[Tiếng Việt](#tiếng-việt) · [README](../README.md)

For the four prebuilt servers use [offline installation](OFFLINE.md). This guide covers rebuilding the original pair. These two optional MCP servers add a code graph and language-aware symbol navigation. Playwright Test, deslop-please, ast-grep, Gitleaks and other commands in [tool selection](../skills/audit-code/references/tools.md) are separate tools. They are not MCP dependencies of this skill. The original workstation paths are optional discovery locations. Put installed commands on PATH before starting Codex.

## Restore from this checkout

Use a trusted copy of the complete release. From the repository root on macOS or Linux, use a current Python 3.12–3.14 with LZMA, uv, Bash, GNU Make, Git, a C/C++ toolchain and zlib. Allow several GB of free space. Use a fast local disk, a path without spaces and a new output directory. The script checks every part and the complete compressed stream against [sources.json](../vendor/sources.json). Checksums detect damage. Confirm the origin of the manifest separately.

```sh
python3.12 -I -B restore.py
python3.12 -I -B restore.py --out mcp-src
(cd mcp-src/codebase-memory-mcp && scripts/build.sh --version v0.13.0)
(cd mcp-src/serena && uv sync --frozen --no-dev --python 3.12)
export PATH="$PWD/mcp-src/codebase-memory-mcp/build/c:$PWD/mcp-src/serena/.venv/bin:$PATH"
codebase-memory-mcp --version
serena start-mcp-server --help
python3.12 -I -B skills/audit-code/scripts/audit.py tools
```

For a single server add `--only serena` or `--only codebase-memory-mcp` to the restore command with a fresh output path. For damaged parts, get the whole release again. Do not mix versions or edit checksums. The native build uses bundled grammars, SQLite, vectors and other dependencies. Its optional Lens UI needs Node.js and npm packages if built with `--with-ui`. Serena uses its included uv.lock. A fresh machine needs a package index or a populated local cache. Add `--offline` to uv sync to check the cache. Install language servers for the target project separately.

## Connect

Replace /ABS with the absolute checkout path. Review the following entries before merging into your MCP client. Use unique names, keep existing settings and restart the client. Never run two installations on the same live cache. If another CBM build is active, create two new, private directories (mode 700) under a short path you own. Set CBM_RUNTIME_DIR and CBM_CACHE_DIR to those paths for this server only. Omit the env table for a standalone installation.

```toml
[mcp_servers.audit_graph]
command = "/ABS/mcp-src/codebase-memory-mcp/build/c/codebase-memory-mcp"

[mcp_servers.audit_graph.env]
CBM_RUNTIME_DIR = "/ABS/run"
CBM_CACHE_DIR = "/ABS/cache"

[mcp_servers.audit_symbols]
command = "/ABS/mcp-src/serena/.venv/bin/serena"
args = ["start-mcp-server", "--agent-interface", "tools", "--mode", "planning", "--enable-web-dashboard", "false", "--enable-gui-log-window", "false"]
```

Confirm both servers answer initialize and tools/list. Use a disposable sample to check graph indexing and symbol lookups before using approved projects. Tool discovery alone does not validate language support. Server modes are not a permission boundary. Keep write operations disabled in the client for report-only work. Do not activate projects with unreviewed configuration.

## Tiếng Việt

[English](#english) · [README](../README.md#tiếng-việt)

Dùng [bản offline](OFFLINE.md#tiếng-việt) để cài cả bốn MCP. Phần này chỉ hướng dẫn tự build hai MCP ban đầu. Python đủ để chạy CLI. Codebase Memory MCP bổ sung đồ thị mã, Serena hỗ trợ tra cứu ký hiệu theo ngôn ngữ. Playwright Test, deslop-please, ast-grep, Gitleaks và các lệnh trong [danh mục](../skills/audit-code/references/tools.md) là công cụ độc lập. Đường dẫn máy cũ chỉ hỗ trợ dò tìm. Thêm lệnh đã cài vào PATH trước khi mở Codex.

### Khôi phục từ repo này

Dùng bản phát hành đầy đủ đã xác minh nguồn gốc. Trên macOS hoặc Linux, chuẩn bị Python 3.12–3.14 có LZMA, uv, Bash, GNU Make, Git, trình biên dịch C/C++ và zlib. Dành vài GB dung lượng, dùng đường dẫn ngắn không có khoảng trắng. Chạy [khối lệnh khôi phục](#restore-from-this-checkout) từ gốc repo. Thư mục đích phải chưa tồn tại. Script so sánh SHA-256 từng phần và toàn gói với [danh sách](../vendor/sources.json). Nếu hỏng, tải lại đúng bản và giữ nguyên mã kiểm tra.

Chỉ cần một MCP thì thêm `--only serena` hoặc `--only codebase-memory-mcp` khi giải nén. Bản C/C++ có sẵn ngữ pháp, SQLite, vector và các thành phần build. Giao diện Lens tùy chọn cần Node.js và npm khi dùng `--with-ui`. Serena có uv.lock, cần kho gói Python hoặc cache đầy đủ. Thêm `--offline` vào uv sync để thử cache. Cài máy chủ ngôn ngữ tương ứng riêng.

### Kết nối

Thay /ABS bằng đường dẫn tuyệt đối đến repo trong [mẫu TOML](#connect). Kiểm tra tên trước khi hợp nhất cấu hình MCP, giữ thiết lập cũ rồi mở lại ứng dụng. Nếu máy đã chạy bản CBM khác, tạo hai thư mục riêng mới, quyền 700, đường dẫn ngắn thuộc tài khoản của bạn. Đặt CBM_RUNTIME_DIR và CBM_CACHE_DIR cho riêng máy chủ mới. Có thể bỏ bảng env khi chỉ dùng một bản. Không dùng chung cache đang hoạt động.

Xác minh initialize và tools/list, sau đó thử lập đồ thị và tra ký hiệu với dữ liệu giả. Danh sách công cụ chưa chứng minh ngôn ngữ hoạt động. Khi chỉ báo cáo, chặn thao tác ghi trong ứng dụng khách. Không dựa vào tên chế độ để giới hạn quyền. Kiểm tra cấu hình trước khi kích hoạt dự án.
