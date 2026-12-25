# English

[Tiếng Việt](#tiếng-việt) · [Inventory](COMPONENTS.md) · [README](../README.md)

## Install from one ZIP

1. Download [v2.0.0](https://github.com/thanh275/audit-code/archive/refs/tags/v2.0.0.zip) on a connected device. Transfer the whole ZIP to the Mac. Keep the original for recovery. A copy of the skill folder alone lacks the runtime.
2. Use an Apple Silicon Mac in native mode with macOS 14+ and at least 4 GB free. Extract the ZIP and open Terminal in the folder containing install-mac.sh. Verify that you trust the release. The installer checks SHA-256 against the included manifests. The package has no Apple Developer ID notarization. If blocked by local policy, stop and follow your administrator's guidance.
3. Run the commands below as the current user. Installation uses system shell tools, bundled Python and Node, without Homebrew, Xcode, npm, pip, git, uv or an upstream clone. Existing installation paths stop the process. Keep any older installation separate. For a machine already using audit-code, try a separate macOS user first.

```sh
/bin/sh install-mac.sh
AC="$HOME/.local/share/audit-code/2.0.0"
"$AC/bin/audit-code" tools
"$AC/runtime/python/bin/python3" -I -B "$AC/sources/restore.py"
```

The skill lives at `~/.agents/skills/audit-code`. The versioned installation contains programs, private state, a copy of the skill, a sample mcp.toml and all source packs. Keep this location fixed. The graph uses a short socket path at `~/.ac-ipc-110`. Nothing is registered on startup. No shell profile edits, hooks, login items or changes to existing MCP servers.

## Local example

Run in the same Terminal window. The temporary example has one Python file. The printed path points to a private HTML report.

```sh
example=$(mktemp -d) && example=$(cd "$example" && pwd -P) || exit 1
printf 'def total(a,b): return a+b\n' > "$example/main.py"
run=$("$AC/bin/audit-code" start --root "$example" --choice 1B 2A 3A 4B 5A 6A 7B 8B) || exit 1
"$AC/bin/audit-code" render --run "$run"
"$AC/bin/audit-code" validate --run "$run"
```

The inventory and report renderer work without a model. The 24 review entries stay NOT_RUN until evidence is provided. A compatible host and an available model are required for AI review. Hosted Codex needs its own connection. A fully disconnected AI workflow requires a separately provisioned local client and model.

## Register MCP servers

Inspect `$AC/mcp.toml`. Merge only the desired entries into your client's configuration, resolving duplicate names and preserving existing settings. Restart the client. For Codex the user configuration is usually `~/.codex/config.toml`. Check that the client supports the tool allowlist before using Context Mode. Keep runtime and write actions subject to the project permissions. Use only synthetic or approved samples.

- **audit_graph** starts Codebase Memory MCP with a private cache.
- **audit_symbols** starts Serena in planning mode with local Pyright and TypeScript language servers. Other languages may need additional servers.
- **audit_context** uses Context Mode for approved text indexing and search. The sample limits tools to index, search and statistics. Hooks are not installed.
- **audit_browser** starts Playwright MCP with the bundled Chromium, its own sandbox and an isolated browser profile. Only use authorized test pages. Network isolation is a separate control.

For web tests, use `"$AC/bin/node"` with a test script. Pass `executablePath: process.env.CHROME_PATH` and `chromiumSandbox: true` to chromium.launch. See [the example](../tests/offline_web.cjs). Other projects may need matching browser settings, their own dependencies or SDKs. A version check does not establish that any product was tested.

## Recover sources

Run the following in a directory where audit-sources does not exist. Add `--only context-mode` to select one. No download is involved. Treat extracted projects as data pending review. Rebuilding optional tools may require additional packages.

```sh
"$AC/runtime/python/bin/python3" -I -B "$AC/sources/restore.py" --out audit-sources
```

## Coverage

The [inventory](COMPONENTS.md) separates 4 servers, 18 additional runtime or library snapshots and 7 source-only entries. The latter include Superpowers and six of the original 14 candidates. MegaLinter needs linters or images, ClamAV needs a built engine and current signatures, malcontent needs a build and allowed rules, Maestro needs a mobile environment, Swift Snapshot Testing and Pact need project integration. SonarQube and Qlty were deferred. No Apple or Android SDKs, Docker installation, real project dependencies, antivirus updates, cloud accounts or AI weights are included.

Run `/bin/sh tests/verify-mac.sh` from the repository for a disposable test. The installer and CLI tests run with network access denied. MCP tests allow local Unix sockets. Chromium uses a separate test because nesting its sandbox under sandbox-exec crashed the renderer. The browser checks open a blank tab, perform a click in an offline context and run axe-core. These tests do not certify Gatekeeper, a physical factory-reset Mac or every project.

## Tiếng Việt

[English](#english) · [Danh mục](COMPONENTS.md#tiếng-việt)

### Cài bằng một ZIP

1. Tải [ZIP v2.0.0](https://github.com/thanh275/audit-code/archive/refs/tags/v2.0.0.zip) trên thiết bị có mạng rồi chuyển nguyên ZIP sang Mac Apple Silicon, macOS 14 trở lên. Dành tối thiểu 4 GB trống. Giữ ZIP để phục hồi. Nếu nhờ AI, yêu cầu tải cả ZIP, đọc hướng dẫn này và cài bằng install-mac.sh.
2. Giải nén, mở Terminal ở thư mục chứa install-mac.sh rồi chạy [khối lệnh cài đặt](#install-from-one-zip). Dùng tài khoản thường, Terminal chạy native. Không cần Homebrew, Xcode, npm, pip, git, uv hoặc clone repo bên ngoài. Bộ cài so SHA-256 với danh mục đi kèm. Xác minh nguồn tải trước khi chạy. Gói chưa được Apple công chứng bằng Developer ID. Nếu macOS chặn, dừng và làm theo hướng dẫn quản trị máy.
3. Bộ cài dừng nếu đã có bản cũ. Có thể thử bằng tài khoản macOS khác. Skill nằm ở `~/.agents/skills/audit-code`. Giữ nguyên thư mục `~/.local/share/audit-code/2.0.0` chứa bộ chạy, trạng thái riêng, skill, mẫu mcp.toml và kho nguồn. Codebase Memory dùng socket ở `~/.ac-ipc-110`. Bộ cài không tự đăng ký dịch vụ, chỉnh hồ sơ shell, cài hook hay thay MCP đang chạy.
4. Chạy [ví dụ với dữ liệu giả](#local-example) trong cùng cửa sổ Terminal. CLI kiểm kê và xuất báo cáo khi không có AI. 24 mục giữ NOT_RUN cho tới khi có bằng chứng. Trò chuyện cần ứng dụng và mô hình. Codex dùng dịch vụ đám mây cần kết nối riêng. Muốn AI hoàn toàn ngoại tuyến cần có sẵn ứng dụng cùng mô hình cục bộ.

### Đăng ký và sử dụng

Kiểm tra `$AC/mcp.toml` rồi hợp nhất các mục cần thiết với cấu hình của ứng dụng, thường là `~/.codex/config.toml` cho Codex. Giữ mục cũ, tránh trùng tên rồi mở phiên mới. Kiểm tra ứng dụng có hỗ trợ giới hạn công cụ. Luôn tuân thủ quyền dự án.

- **audit_graph** dùng Codebase Memory với cache riêng.
- **audit_symbols** dùng Serena cùng Pyright và TypeScript Language Server. Ngôn ngữ khác có thể cần máy chủ bổ sung.
- **audit_context** dùng Context Mode để lập chỉ mục, tìm kiếm và thống kê nội dung đã duyệt. Không cài hook.
- **audit_browser** dùng Playwright MCP với Chromium đi kèm, bật sandbox và hồ sơ riêng. Chỉ mở trang thử được phép. Kiểm soát mạng riêng.

Khi thử web, chạy mã mẫu bằng `"$AC/bin/node"` và chỉ rõ đường dẫn CHROME_PATH như [ví dụ](../tests/offline_web.cjs). Dự án thực tế có thể cần cấu hình trình duyệt, bộ thư viện hoặc SDK riêng.

### Khôi phục và giới hạn

Dùng [lệnh khôi phục](#recover-sources) trong thư mục chưa có audit-sources. Thêm `--only context-mode` nếu chỉ cần một gói. Không cần tải repo gốc. Xem xét mã trước khi chạy.

Bộ cài gồm 4 máy chủ, 18 gói kèm công cụ hoặc thư viện và 7 gói chỉ có nguồn. Nhóm cuối gồm Superpowers và 6 ứng viên. MegaLinter cần bộ lint hoặc image, ClamAV cần build và chữ ký mới, malcontent cần build và bộ quy tắc phù hợp, Maestro cần môi trường di động, Swift Snapshot Testing và Pact cần tích hợp theo dự án. SonarQube và Qlty đã hoãn trong kế hoạch. Không kèm SDK Apple/Android, Docker, phụ thuộc riêng của dự án, cập nhật chống mã độc, tài khoản hay trọng số AI.

Chạy `/bin/sh tests/verify-mac.sh` tại gốc để thử độc lập. Bộ cài và CLI bị chặn mạng. MCP được dùng socket nội bộ. Chromium giữ sandbox riêng và thử tách biệt vì khi lồng hai sandbox tiến trình hiển thị gặp lỗi. Đã thử tab trắng, thao tác bấm và axe-core trong ngữ cảnh web offline. Chưa kiểm tra Gatekeeper trên Mac vừa xuất xưởng hoặc mọi loại dự án.
