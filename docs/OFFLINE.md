# English

[Tiếng Việt](#tiếng-việt) · [README](../README.md) · [Components](COMPONENTS.md)

## One download

1. On a connected machine, download the [complete v3.0.0 ZIP](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip). Keep the ZIP if you want to reinstall without any remote source. Transfer it intact to a native Apple Silicon Mac on macOS 14 or later. Allow about 5 GB of free space for extraction and installation, plus room for your audit data.
2. Extract all files together, including the split archives. Open Terminal at the root containing `install-mac.sh`. Use a trusted release. Checksums detect changes to that copy, they do not independently authenticate its origin.
3. For both Codex and Hermes, run the commands below. Omit `--hermes` for Codex only. There is no Xcode version check, no brew, pip, npm, sudo or profile update.

```sh
/bin/sh install-mac.sh --hermes
AC="$HOME/.local/share/audit-code/3.0.0"
CLI="$AC/bin/audit-code"
"$CLI" doctor
"$CLI" questions
```

![Offline verification from a clean sample installation](offline.svg)

The installer checks input hashes and the split runtime archives, creates a private staging directory, verifies and expands selected dependencies, then activates the requested clients. The Codex discovery directory is `~/.agents/skills/audit-code`. Hermes has a manual slash entry in `~/.hermes/skills/audit-code` and shares resources with Codex. Open a fresh client session if the client caches its skill list. Use `$audit-code` in Codex and `/audit-code` in Hermes. A compatible AI client and model are external. An online provider can still require a connection.

### Existing installation

For the original V2 folders, use `/bin/sh install-mac.sh --hermes --upgrade`. The installer checks the previous client contents and leaves the 2.0.0 runtime, reports and client configuration in place. A custom folder stops activation. Review it before merging any changes. For an existing, verified 3.0.0 runtime, use `"$AC/runtime/python/bin/python3" -IB "$AC/clients.py" activate --hermes` to activate absent clients. Add `--upgrade` only for unchanged V2 client folders. The installer refuses to replace a 3.0.0 runtime. `--runtime-only` installs just the versioned runtime and packaged source, without activating clients.

### Offline use

Set ROOT to the physical absolute path of an authorized project, outside the report directory. FULL is static. Use QUICK for an explicit sample. LOGIC, UI, COMPLETE and REPAIR use the permission and evidence workflow. See [scenario examples](../skills/audit-code/references/scenarios.md).

```sh
RUN=$("$CLI" start --root "$ROOT" --preset FULL)
"$CLI" progress --run "$RUN" --lang en
"$CLI" pending --run "$RUN"
"$CLI" render --run "$RUN"
"$CLI" validate --run "$RUN"
```

Review the evidence before `accept`. A partial audit can have valid report files. Output stays in `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code`. To resume, run `"$CLI" runs --root "$ROOT"` and check `status` and `resume` with the correct `--run`. Exit 3 requires a source comparison. Exit 4 indicates tests or acceptance still need attention. Do not rerun operations with external effects blindly.

### Components and limits

The CLI starts its own local MCP processes as needed. The bundled Serena launcher turns off upstream usage reporting for its own process. Registration is optional. Inspect `$AC/mcp.toml` before merging any entry into client settings. Preserve other servers and trust settings. A responding server alone proves only discovery. The [MCP guide](MCP.md) covers rebuilding the original pair. No rebuilding is needed for packaged executables.

Verify all 37 archives locally or extract them in full to a **new** directory. Use `--only pytest` or another [component name](COMPONENTS.md) for one source. Keep extracted source outside the audited application.

```sh
"$AC/runtime/python/bin/python3" -IB "$AC/sources/restore.py"
"$AC/runtime/python/bin/python3" -IB "$AC/sources/restore.py" --out audit-sources
```

![Selected source verification output](sources.svg)

Seven optional snapshots are source-only. Maestro, ClamAV, malcontent, MegaLinter, pact-js, Superpowers and swift-snapshot-testing have no dedicated prebuilt runner here. Native SDKs, browser engines other than Chromium, compatible project dependencies, test devices, current signature databases, Docker and authorized staging services are separate requirements. Local Git history needs a local Git installation and repository objects. No offline mode can replace a live service with verified live behavior.

### Removal and troubleshooting

Run `/bin/sh uninstall-mac.sh` from this checkout for a preview. Add `--apply` to remove verified V3 client folders. Add `--runtime` as well to remove the verified managed runtime only if its state is untouched. Modified folders stay in place. Existing audits, prior versions and MCP settings are never removed. Review any manually registered entries before removing their runtime.

If installation fails, check that the ZIP is complete, the paths are real directories and you are using native arm64. For missing runtimes or unavailable Mac isolation, record BLOCKED. Keep OS protections enabled. A Python 3.12+ host can invoke `python3.12 -IB skills/audit-code/scripts/audit.py` for the portable static workflow without installation.

## Tiếng Việt

[English](#english) · [README](../README.md#tiếng-việt) · [Thành phần](COMPONENTS.md#tiếng-việt)

### Cài bằng một ZIP

1. Tải [ZIP đầy đủ v3.0.0](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip) khi có mạng. Giữ ZIP để có thể cài lại dù kho gốc biến mất. Chuyển nguyên ZIP đến Mac Apple Silicon chạy macOS 14 trở lên. Nên chừa khoảng 5 GB cho giải nén và cài đặt, thêm dung lượng kiểm tra dự án.
2. Giải nén trọn bộ. Mở Terminal tại thư mục có `install-mac.sh`. Dùng bản phát hành tin cậy. Mã băm kiểm tra nội dung của bản tải, không tự xác thực danh tính nơi phát hành.
3. Dùng lệnh dưới cho cả hai ứng dụng, bỏ `--hermes` nếu chỉ dùng Codex. Không cần một phiên bản Xcode cố định, Homebrew, pip, npm, sudo hoặc đổi cấu hình shell.

```sh
/bin/sh install-mac.sh --hermes
AC="$HOME/.local/share/audit-code/3.0.0"
CLI="$AC/bin/audit-code"
"$CLI" doctor
"$CLI" questions
```

Bộ cài kiểm tra đầu vào và mã băm từng phần, giải nén trong thư mục riêng rồi kích hoạt. Codex đọc `~/.agents/skills/audit-code`. Hermes dùng lệnh riêng trong `~/.hermes/skills/audit-code` và dùng chung tài nguyên. Mở phiên mới nếu ứng dụng lưu danh sách cũ. Gọi `$audit-code` trong Codex hoặc `/audit-code` trong Hermes. Ứng dụng AI và mô hình do chủ máy cung cấp. Nhà cung cấp AI trực tuyến vẫn có thể cần mạng.

### Nâng cấp

Với V2 nguyên trạng, chạy `/bin/sh install-mac.sh --hermes --upgrade`. Giữ nguyên bộ chạy 2.0.0, báo cáo và cấu hình. Nếu có thay đổi riêng, bộ cài từ chối ghi đè. Nếu đã có runtime 3.0.0 được xác minh nhưng chưa có hai thư mục skill, chạy `"$AC/runtime/python/bin/python3" -IB "$AC/clients.py" activate --hermes`. Chỉ thêm `--upgrade` để thay V2 nguyên trạng. Không tự thay runtime 3.0.0. `--runtime-only` chỉ cài bộ chạy và nguồn vào thư mục phiên bản.

### Sử dụng và khôi phục

Đặt ROOT là đường dẫn tuyệt đối thật của dự án được phép, tách khỏi thư mục báo cáo. FULL chỉ đọc tĩnh. QUICK lấy mẫu. LOGIC, UI, COMPLETE và REPAIR theo quy trình quyền và bằng chứng. Xem [ví dụ kịch bản](../skills/audit-code/references/scenarios.md).

```sh
RUN=$("$CLI" start --root "$ROOT" --preset FULL)
"$CLI" progress --run "$RUN"
"$CLI" pending --run "$RUN"
"$CLI" render --run "$RUN"
"$CLI" validate --run "$RUN"
```

Đọc bằng chứng rồi mới dùng `accept`. Báo cáo có thể nguyên vẹn khi kiểm tra chưa đạt. Dữ liệu lưu trong `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code`. Tìm lại bằng `"$CLI" runs --root "$ROOT"`, xem `status` và `resume` đúng lượt. Mã 3 cần đối chiếu nguồn, mã 4 cần xem lại ca thử hoặc nghiệm thu. Không tự lặp thao tác có tác động bên ngoài.

CLI tự gọi MCP cục bộ khi cần. Trình khởi động Serena trong bộ cài tắt gửi thống kê sử dụng cho riêng tiến trình đó. Không bắt buộc đăng ký MCP trong cấu hình ứng dụng. Chỉ hợp nhất mục mong muốn từ `$AC/mcp.toml` sau khi xem kỹ. Giữ các máy chủ và quyền khác. Bắt tay thành công chưa chứng minh chức năng. Hướng dẫn [MCP](MCP.md#tiếng-việt) mô tả dựng lại hai dự án ban đầu. Không cần dựng lại bộ chạy đã đóng gói.

```sh
"$AC/runtime/python/bin/python3" -IB "$AC/sources/restore.py"
"$AC/runtime/python/bin/python3" -IB "$AC/sources/restore.py" --out audit-sources
```

Dùng thư mục đích mới ngoài ứng dụng đang kiểm tra. Thêm `--only pytest` hoặc tên khác trong [danh mục](COMPONENTS.md#tiếng-việt) để khôi phục một gói.

Maestro, ClamAV, malcontent, MegaLinter, pact-js, Superpowers và swift-snapshot-testing chỉ có mã nguồn. SDK native, trình duyệt ngoài Chromium, phụ thuộc riêng của dự án, thiết bị, cơ sở dữ liệu nhận diện cập nhật, Docker và staging được phép là điều kiện riêng. Đọc lịch sử Git cần Git và đối tượng cục bộ. Mô phỏng không chứng minh hành vi trên dịch vụ thật.

### Gỡ và xử lý lỗi

Chạy `/bin/sh uninstall-mac.sh` để xem trước. Thêm `--apply` để gỡ các thư mục skill V3 đã xác minh. Thêm cả `--runtime` để gỡ bộ chạy còn nguyên trạng và chưa phát sinh dữ liệu riêng. Tệp đã sửa, lịch sử kiểm tra, bản cũ và cấu hình MCP được giữ. Rà soát mục MCP do chủ máy đăng ký trước khi gỡ bộ chạy.

Nếu lỗi, kiểm tra ZIP đầy đủ, đường dẫn thật và tiến trình arm64. Khi thiếu môi trường hoặc cơ chế cô lập, ghi BLOCKED. Giữ bảo vệ hệ điều hành. Có thể gọi `python3.12 -IB skills/audit-code/scripts/audit.py` để dùng phần đọc tĩnh di động trên máy có Python 3.12 trở lên.
