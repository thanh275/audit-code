# audit-code 3.0

[English](#english) · [Tiếng Việt](#tiếng-việt) · [v3.0.0 ZIP](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip) · [Release](https://github.com/thanh275/audit-code/releases/tag/v3.0.0)

## English

A manually invoked, Vietnamese-language skill for Codex and Hermes. Inspect a whole project, turn approved requirements into tests and resume a review in a new session. Each run keeps its evidence outside the project. A local CLI handles inventory, isolated checks and reports. The reviewer verifies behavior, makes decisions and performs any authorized repairs.

### Get started on Apple Silicon

Download the **[complete ZIP](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip)** and extract it on a native Apple Silicon Mac running macOS 14 or later. Allow about 5 GB free plus room for your reviews. Open Terminal at the extracted folder. Choose **one** installation command.

| Goal | Command |
|---|---|
| Codex | `/bin/sh install-mac.sh` |
| Codex and Hermes | `/bin/sh install-mac.sh --hermes` |
| Upgrade unchanged 2.0.0 clients | `/bin/sh install-mac.sh --hermes --upgrade` |
| Local CLI and tools only | `/bin/sh install-mac.sh --runtime-only` |

```sh
AC="$HOME/.local/share/audit-code/3.0.0"
CLI="$AC/bin/audit-code"
"$CLI" doctor
"$CLI" questions
```

![Installation checks from a clean sample home](docs/offline.svg)

The installer preserves client configuration, previous versioned runtimes and existing reports. It stops on custom client folders. Open a fresh Codex or Hermes session if needed. Invoke `$audit-code` in Codex or `/audit-code` in Hermes with the physical project path and a mode. Example in Vietnamese — `Dùng $audit-code kiểm tra /path/to/project bằng FULL, chỉ đọc.`

### Choose what to verify

| Mode | Scope |
|---|---|
| QUICK | Inventory and an explicit sample, 100 eligible inputs by default plus specified documents |
| FULL | Read all eligible source and applicable dependencies, review statically and plan changes |
| LOGIC | Check behavior against approved requirements with existing and generated cases |
| UI | Test an authorized sample UI, layout and interactions |
| COMPLETE | Combine full inspection, requirements, UI and logic checks with a proposed plan |
| REPAIR | Add scoped edits and full regression with a single editor |
| CUSTOM | Answer the [15 groups](skills/audit-code/SKILL.md) individually |

The skill asks for missing choices. Running code, using a device or staging, changing files and cleaning up have separate permissions. Exclude private inputs before starting. Use only approved test data. When a requirement is unclear the result stays unverified.

### Follow one review

Set `ROOT` to the authorized physical directory. This example uses a static pass. Review the scope and [options](skills/audit-code/references/process.md) for Git refs, nested repositories, selected modules and exclusions.

```sh
RUN=$("$CLI" start --root "$ROOT" --preset FULL)
"$CLI" progress --run "$RUN" --lang en
"$CLI" pending --run "$RUN"
"$CLI" render --run "$RUN"
"$CLI" validate --run "$RUN"
```

![English progress output captured from a local trial](docs/cli.svg)

This sample deliberately includes a broken boundary rule and layout. The four failing cases passed after the sample was corrected.

1. **Read.** SQLite records a file inventory, hashes of successfully read text, symbols, relationships, suggested cases and tool results by batch. There is no fixed project-wide file cap in the full modes. Reports distinguish excluded, unreadable and filtered inputs from successful reads. Parsing, time and machine resources still have practical limits.
2. **Test.** Use a runtime mode for [approved scenarios](skills/audit-code/references/scenarios.md). Check `suggestions.json` and `ideas.ndjson` when present. The reviewer supplies an expected outcome and validates the plan before `queue` and `exercise`. Supported local trials include Python, Node, SQLite and offline Chromium. Use filtered test receipts for compatible external runs. A tool accepting an input does not prove the feature works.
3. **Resume.** Use `"$CLI" runs --root "$ROOT"` and `"$CLI" resume --run "$RUN"`. Exit 3 flags a changed source. Compare the changes before `refresh` or the authorized repair workflow. Keep the run directory private.
4. **Review.** Enter evidence for applicable items across 25 areas. Rerender, then use `validate` for the 24 report files and `accept` for the audit verdict. Exit 4 means a trial or acceptance still needs attention. Find `00_TONG_QUAN.html` and `01_BAO_CAO_CHI_TIET.md` under `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/` in the run directory.

### What works offline

The ZIP contains **37 source archives from 36 projects** including four MCP servers. The runtime ships with its own Python, Node, Chromium and selected tools. The CLI can start its local MCP processes without changing global settings. Seven optional projects are source-only. Restore the packaged sources without upstream clones, Git LFS or submodules.

![Selected archives verified by the source restorer](docs/sources.svg)

- [Offline installation, source recovery and removal](docs/OFFLINE.md) · [Component versions](docs/COMPONENTS.md) · [Selection rationale](docs/SELECTION.md) · [MCP rebuild notes](docs/MCP.md)
- A compatible AI client and model, the project's dependencies, Git history, native SDKs, real devices and live services remain external when required. No specific Xcode version is imposed. On another host with Python 3.12+, try `python3.12 -IB skills/audit-code/scripts/audit.py --help` for the portable static workflow.
- If installation fails, check the architecture, free space and complete extraction. A missing tool or inaccessible environment must be reported. Keep OS protections enabled. Run `/bin/sh uninstall-mac.sh` to preview removal.

### Verification and contributions

Run `python3.12 -IB tests/test_skill.py -v` for portable checks. On an Apple Silicon Mac use `/bin/sh tests/verify-mac.sh`. See [acceptance tests and limits](docs/ACCEPTANCE.md) for the 100,000-file exercise and the sample app.

[Contributing](CONTRIBUTING.md) · [Security reporting](SECURITY.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Changes](CHANGELOG.md) · [Apache-2.0 for original work](LICENSE) · [Third-party terms](NOTICE)

### Support the project

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)

## Tiếng Việt

[English](#english) · [Tải ZIP v3.0.0](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip) · [Bản phát hành](https://github.com/thanh275/audit-code/releases/tag/v3.0.0)

Skill tiếng Việt cho Codex và Hermes, chỉ hoạt động khi được gọi đích danh. Bạn có thể kiểm tra toàn dự án, chuyển yêu cầu đã duyệt thành ca thử và tiếp tục khi đổi phiên. Mỗi lượt lưu bằng chứng riêng bên ngoài dự án. CLI phụ trách kiểm kê, thử cô lập và xuất báo cáo. Người kiểm tra đối chiếu hành vi, kết luận và thực hiện các sửa đổi đã được phép.

### Cài trên Mac Apple Silicon

Tải **[ZIP đầy đủ](https://github.com/thanh275/audit-code/archive/refs/tags/v3.0.0.zip)** và giải nén toàn bộ trên Mac Apple Silicon chạy macOS 14 trở lên ở chế độ gốc. Dự trù khoảng 5 GB trống và thêm chỗ lưu kết quả. Mở Terminal tại thư mục vừa giải nén. Chọn **một** lệnh cài phù hợp.

| Mục đích | Lệnh |
|---|---|
| Codex | `/bin/sh install-mac.sh` |
| Codex và Hermes | `/bin/sh install-mac.sh --hermes` |
| Nâng cấp hai thư mục skill 2.0.0 còn nguyên bản | `/bin/sh install-mac.sh --hermes --upgrade` |
| Chỉ cài CLI và công cụ tại máy | `/bin/sh install-mac.sh --runtime-only` |

```sh
AC="$HOME/.local/share/audit-code/3.0.0"
CLI="$AC/bin/audit-code"
"$CLI" doctor
"$CLI" questions
```

![Kiểm tra sau khi cài trên thư mục người dùng thử nghiệm](docs/offline.svg)

Trình cài giữ cấu hình của hai ứng dụng, bộ chạy phiên bản trước và báo cáo cũ. Nếu phát hiện thư mục skill đã tùy biến, trình cài sẽ dừng. Mở phiên mới nếu danh sách skill chưa cập nhật. Trên Codex, gọi `$audit-code`. Trên Hermes, gọi `/audit-code`. Ghi kèm đường dẫn thật và chế độ muốn dùng. Ví dụ `Dùng $audit-code kiểm tra /path/to/project bằng FULL, chỉ đọc.`

### Chọn phạm vi

| Chế độ | Công việc |
|---|---|
| QUICK | Kiểm kê và đọc mẫu, mặc định 100 đầu vào đủ điều kiện cùng tài liệu chỉ định |
| FULL | Đọc tĩnh toàn bộ mã và phụ thuộc phù hợp, đề xuất kế hoạch |
| LOGIC | Kiểm tra nghiệp vụ theo yêu cầu đã duyệt bằng bài có sẵn và ca sinh thêm |
| UI | Thử giao diện mẫu được phép, bố cục và tương tác |
| COMPLETE | Kết hợp kiểm tra mã, yêu cầu, giao diện, logic và lập kế hoạch |
| REPAIR | Thêm sửa trong phạm vi và hồi quy toàn ứng dụng, mỗi lúc chỉ một bên sửa |
| CUSTOM | Tự trả lời [15 nhóm câu hỏi](skills/audit-code/SKILL.md) |

Skill hỏi các lựa chọn còn thiếu. Chạy mã, dùng thiết bị hoặc staging, sửa tệp và dọn dẹp có quyền riêng. Loại trừ dữ liệu riêng trước khi bắt đầu. Chỉ dùng dữ liệu thử đã duyệt. Nếu chưa rõ kết quả đúng theo nghiệp vụ, skill giữ trạng thái chưa xác minh.

### Theo dõi một lượt

Đặt `ROOT` là thư mục thật đã được duyệt. Ví dụ dưới đây chỉ kiểm tra tĩnh. Xem [tùy chọn phạm vi](skills/audit-code/references/process.md) để bổ sung mốc Git, kho lồng, mô-đun và phần loại trừ.

```sh
RUN=$("$CLI" start --root "$ROOT" --preset FULL)
"$CLI" progress --run "$RUN"
"$CLI" pending --run "$RUN"
"$CLI" render --run "$RUN"
"$CLI" validate --run "$RUN"
```

![Tiến độ tiếng Anh từ một lượt chạy tại máy](docs/cli.svg)

Ứng dụng mẫu được cài sẵn lỗi kiểm tra giá trị biên và bố cục. Bốn ca lỗi trong hình đều đạt sau khi sửa mẫu.

1. **Đọc.** SQLite lưu kiểm kê, mã băm văn bản đã đọc được, ký hiệu, quan hệ, gợi ý và kết quả công cụ theo lô. Các chế độ toàn bộ không đặt trần tổng số tệp. Báo cáo phân biệt đầu vào bị loại, không đọc được, cần lọc và đọc thành công. Bộ phân tích, thời gian và tài nguyên máy vẫn có giới hạn thực tế.
2. **Thử.** Chọn chế độ có chạy để dùng [kịch bản đã duyệt](skills/audit-code/references/scenarios.md). Xem `suggestions.json` và `ideas.ndjson` nếu có. Người kiểm tra xác lập kỳ vọng, rà kế hoạch trước khi dùng `queue` và `exercise`. Có thể thử tại máy bằng Python, Node, SQLite và Chromium ngoại tuyến, hoặc nhập kết quả ngoài đã lọc theo định dạng hỗ trợ. Công cụ nhận tệp chưa chứng minh chức năng chạy đúng.
3. **Tiếp tục.** Dùng `"$CLI" runs --root "$ROOT"` và `"$CLI" resume --run "$RUN"`. Mã thoát 3 báo nguồn đã đổi. So sánh thay đổi trước khi dùng `refresh` hoặc quy trình sửa đã duyệt. Giữ riêng thư mục lượt chạy.
4. **Kết luận.** Ghi bằng chứng áp dụng trong 25 nhóm. Xuất lại rồi dùng `validate` kiểm 24 tệp đầu ra, `accept` xét kết quả audit. Mã thoát 4 báo còn bài thử hoặc điều kiện nghiệm thu chưa đạt. Mở `00_TONG_QUAN.html` và `01_BAO_CAO_CHI_TIET.md` trong thư mục lượt chạy dưới `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/`.

### Phạm vi ngoại tuyến

ZIP chứa **37 gói mã nguồn của 36 dự án**, gồm bốn máy chủ MCP. Bộ cài có Python, Node, Chromium và công cụ được chọn. CLI có thể tự khởi động MCP cục bộ mà vẫn giữ nguyên cấu hình chung. Bảy dự án tùy chọn chỉ có mã nguồn. Có thể khôi phục những gói này từ ZIP, không cần kho gốc, Git LFS hoặc submodule.

![Một số gói mã nguồn đã đối chiếu bằng trình khôi phục](docs/sources.svg)

- [Cài, khôi phục mã và gỡ](docs/OFFLINE.md#tiếng-việt) · [Phiên bản thành phần](docs/COMPONENTS.md#tiếng-việt) · [Lý do chọn công cụ](docs/SELECTION.md#tiếng-việt) · [Dựng lại MCP](docs/MCP.md#tiếng-việt)
- Ứng dụng và mô hình AI, phụ thuộc của dự án, lịch sử Git, SDK, thiết bị thật và dịch vụ trực tuyến là điều kiện bên ngoài khi cần. Không ép phiên bản Xcode. Trên máy khác có Python 3.12+, dùng `python3.12 -IB skills/audit-code/scripts/audit.py --help` để xem phần kiểm tra tĩnh dùng được.
- Nếu cài lỗi, kiểm tra kiến trúc, dung lượng trống và việc giải nén đủ tệp. Ghi rõ khi thiếu công cụ hoặc môi trường. Giữ cơ chế bảo vệ của hệ điều hành. Dùng `/bin/sh uninstall-mac.sh` để xem trước danh sách gỡ.

### Kiểm thử và đóng góp

Chạy `python3.12 -IB tests/test_skill.py -v` cho phần dùng chung. Trên Mac Apple Silicon, chạy `/bin/sh tests/verify-mac.sh`. Xem [bài nghiệm thu và giới hạn](docs/ACCEPTANCE.md#tiếng-việt) cho bài 100.000 tệp và ứng dụng mẫu.

[Đóng góp](CONTRIBUTING.md#tiếng-việt) · [Báo lỗi riêng](SECURITY.md#tiếng-việt) · [Quy tắc ứng xử](CODE_OF_CONDUCT.md#tiếng-việt) · [Thay đổi](CHANGELOG.md) · [Apache-2.0 cho mã tự viết](LICENSE) · [Giấy phép thành phần bên thứ ba](NOTICE)

### Ủng hộ dự án

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)
