# audit-code

[English](#english) · [Tiếng Việt](#tiếng-việt) · [MCP setup](docs/MCP.md)

## English

A Vietnamese Codex and Hermes skill for reviewing a project and keeping evidence outside its source tree. The Python CLI inventories files, records changes and renders reports. The agent reviews the evidence and performs authorized checks. A generated report starts with **24 NOT_RUN checks**.

### Install

**[Download the complete Apple Silicon ZIP](https://github.com/thanh275/audit-code/archive/refs/tags/v2.0.0.zip)** · [Offline guide](docs/OFFLINE.md) · [Component inventory](docs/COMPONENTS.md)

On a new Apple Silicon Mac with macOS 14+, extract the entire ZIP. In Terminal, change to the extracted folder and run the following commands. Allow 4 GB of free space. The installer checks the payloads, installs the skill and four MCP servers, and retains all source packs. It leaves your client configuration alone.

```sh
/bin/sh install-mac.sh
AC="$HOME/.local/share/audit-code/2.0.0"
"$AC/bin/audit-code" tools
```

Use the bundled CLI directly for local inventory and reports. AI interactions require a compatible host and model. Review `$AC/mcp.toml` before registering the servers. See [the guide](docs/OFFLINE.md) for a working example and platform limits.

![Offline checks](docs/offline.svg)

### Python-only alternative

Download the full [v2.0.0 release](https://github.com/thanh275/audit-code/releases/tag/v2.0.0) or clone the repository. Keep the repository for MCP recovery. This macOS/Linux example installs only the skill and stops if it already exists. Use Python 3.10+ for the skill.

```sh
git clone https://github.com/thanh275/audit-code.git
cd audit-code
mkdir -p "$HOME/.agents/skills"
dest="$HOME/.agents/skills/audit-code"
mkdir "$dest" && cp -R skills/audit-code/. "$dest/"
```

Open a new Codex session and explicitly invoke `$audit-code` with an absolute project path. Example prompt in Vietnamese: `Dùng $audit-code kiểm tra /path/to/example`. Choose one option per row.

| Decision | A | B | C |
|---|---|---|---|
| 1. Action | Report | Report and plan | Authorized fixes and recheck |
| 2. Depth | Static only | Add isolated build and behavior tests | Also trace approved requirements |
| 3. Scope | All | Selected modules | Changes since agreed baseline |
| 4. Tools | Built-in | Standard | All applicable |
| 5. UI | Source | Isolated browser or simulator | Approved device |
| 6. Documents | Discover | Selected | Both |
| 7. Cleanup | List | Propose | Approved files only |
| 8. Delivery | Summary | Details | Filtered evidence |

Use `--include` for 3B/C and `--document` for 6B/C. Select 5A for 2A. 7C requires 1C and explicit file approval. On macOS 4B/C dispatches isolated tools on up to 500 filtered source files. The agent completes host tasks in `state/routes.json`. RAN confirms execution only. The CLI never runs the target. For an upgrade, install with `/bin/sh install-mac.sh --runtime-only`, compare local changes and update the skill folder from this release. For Hermes, install the same folder under `~/.hermes/skills/audit-code` and invoke `/audit-code`. Keep manual invocation.

For example, **1B 2A 3A 4B 5A 6A 7B 8B** requests a plan without executing project code. Run commands outside the target. Use a physical path without symlinks. Review exclusions first. Never point the scanner at private inputs. See [scope](skills/audit-code/references/permissions.md).

### Try a disposable example

```sh
CLI="$HOME/.agents/skills/audit-code/scripts/audit.py"
ROOT=$(mktemp -d) && ROOT=$(cd "$ROOT" && pwd -P) || exit 1
printf 'print("Hello")\n' > "$ROOT/hello.py"
RUN=$(python3 -I -B "$CLI" start --root "$ROOT" --choice 1B 2A 3A 4B 5A 6A 7B 8B)
python3 -I -B "$CLI" render --run "$RUN"
python3 -I -B "$CLI" validate --run "$RUN"
```

![CLI help from a local run](docs/cli.svg)

The CLI writes a snapshot, a review template and the tool inventory under `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/`. Complete `review.json` with reviewed evidence before final rendering. Open `00_TONG_QUAN.html` locally or use Markdown and CSV. Keep the run private. Use `resume` to detect drift (exit 3), `after` for approved 1C changes and `validate` to check output integrity. See the [workflow](skills/audit-code/references/process.md).

### Recover the MCP servers

All four MCP source trees and 25 companion snapshots are included. No submodules, Git LFS or upstream Git checkout. Run `python3.12 -I -B restore.py --out mcp-src` in the repository and follow [the build and configuration guide](docs/MCP.md). The core CLI runs without either server. Compilers, Python packages, language servers and optional external CLI tools are separate prerequisites. This source rebuild path is separate from the prebuilt Mac installer.

![Verified archives](docs/sources.svg)

### Support the project

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md) · [Apache-2.0 for original work](LICENSE) · [Third-party terms](NOTICE)

## Tiếng Việt

[English](#english) · [Hướng dẫn MCP](docs/MCP.md#tiếng-việt)

Skill Codex kiểm tra dự án bằng tiếng Việt và lưu bằng chứng ngoài thư mục nguồn. CLI Python kiểm kê tệp, so sánh thay đổi và xuất báo cáo. AI đánh giá bằng chứng và thực hiện các phép kiểm được phép. Báo cáo mới có **24 mục NOT_RUN**.

### Cài đặt

**[Tải ZIP đầy đủ cho Mac Apple Silicon](https://github.com/thanh275/audit-code/archive/refs/tags/v2.0.0.zip)** · [Hướng dẫn offline](docs/OFFLINE.md#tiếng-việt) · [Danh mục thành phần](docs/COMPONENTS.md#tiếng-việt)

Dùng macOS 14 trở lên, dành 4 GB trống. Giải nén toàn bộ, mở Terminal tại thư mục vừa giải nén rồi chạy hai lệnh sau.

```sh
/bin/sh install-mac.sh
"$HOME/.local/share/audit-code/2.0.0/bin/audit-code" tools
```

Trình cài kiểm tra gói, cài skill, bốn máy chủ MCP và lưu 29 gói nguồn. Có thể dùng CLI kiểm kê và xuất báo cáo ngay tại máy. Để trò chuyện với AI cần ứng dụng và mô hình phù hợp. Xem tệp mcp.toml được in ra sau khi cài để đăng ký MCP với ứng dụng.

![Kết quả thử cài offline](docs/offline.svg)

### Cài riêng skill khi đã có Python

Tải trọn [bản v2.0.0](https://github.com/thanh275/audit-code/releases/tag/v2.0.0) hoặc dùng khối lệnh cài đặt ở [phần Python](#python-only-alternative). Nếu tải ZIP, giải nén rồi chạy từ dòng `mkdir -p` tại thư mục gốc. Lệnh dành cho macOS/Linux, cần Python 3.10+ và dừng nếu thư mục skill đã tồn tại. Giữ cả repo để khôi phục MCP.

Mở phiên Codex mới và gọi `Dùng $audit-code kiểm tra /đường/dẫn/tuyệt/đối`. Chọn một đáp án mỗi hàng.

| Quyết định | A | B | C |
|---|---|---|---|
| 1. Hành động | Báo cáo | Báo cáo và kế hoạch | Sửa trong phạm vi được phép và kiểm tra lại |
| 2. Độ sâu | Chỉ đọc tĩnh | Thêm build và kiểm thử cô lập | Thêm đối chiếu yêu cầu đã duyệt |
| 3. Phạm vi | Tất cả | Mô-đun | Thay đổi từ mốc đã chọn |
| 4. Công cụ | Nhanh | Tiêu chuẩn | Tất cả phù hợp |
| 5. Giao diện | Mã nguồn | Trình duyệt thử hoặc giả lập | Thiết bị được phép |
| 6. Tài liệu | Tự tìm | Chỉ định | Cả hai |
| 7. Dọn dẹp | Liệt kê | Đề xuất | Tệp đã duyệt |
| 8. Bàn giao | Tóm tắt | Chi tiết | Kèm bằng chứng đã lọc |

Dùng `--include` với 3B/C và `--document` với 6B/C. 2A chỉ đi với 5A. 7C cần 1C và duyệt từng tệp. Trên Mac, 4B/C tự gọi công cụ cô lập trên tối đa 500 tệp nguồn đã lọc. AI thực hiện tiếp các mục host ở `state/routes.json`. RAN chỉ xác nhận công cụ đã chạy. CLI không chạy dự án. Để nâng cấp, dùng `/bin/sh install-mac.sh --runtime-only`, đối chiếu thay đổi riêng rồi cập nhật thư mục skill từ bản này. Với Hermes, cài cùng thư mục vào `~/.hermes/skills/audit-code` và gọi trực tiếp `/audit-code`.

Ví dụ **1B 2A 3A 4B 5A 6A 7B 8B** lập kế hoạch, không chạy mã dự án. Dùng đường dẫn thật, chạy ngoài dự án, xác định trước phần loại trừ và tránh dữ liệu riêng. Xem [phạm vi](skills/audit-code/references/permissions.md) và [ví dụ thử với dữ liệu giả](#try-a-disposable-example).

![Trợ giúp CLI](docs/cli.svg)

CLI lưu bản đồ, mẫu đánh giá và danh sách công cụ dưới `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/`. Điền bằng chứng vào `review.json` trước khi xuất kết quả cuối. Mở `00_TONG_QUAN.html` tại máy hoặc xem Markdown, CSV. Giữ riêng thư mục kết quả. Dùng `resume` để phát hiện thay đổi (mã 3), `after` khi sửa theo 1C và `validate` để xác minh tệp đầu ra. Xem [quy trình](skills/audit-code/references/process.md).

### Khôi phục MCP

Repo chứa mã nguồn bốn MCP và 25 gói nguồn liên quan. Không cần submodule, Git LFS hay clone repo gốc. Chạy `python3.12 -I -B restore.py --out mcp-src` rồi làm theo [hướng dẫn build và cấu hình](docs/MCP.md#tiếng-việt). CLI cơ bản chạy độc lập. Trình biên dịch, gói Python, máy chủ ngôn ngữ và CLI bổ trợ cần chuẩn bị riêng. Quy trình tự build có thể cần mạng. Trình cài Mac dùng bản đã build.

![Xác minh hai gói nguồn](docs/sources.svg)

### Ủng hộ dự án

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)

[Đóng góp](CONTRIBUTING.md) · [Bảo mật](SECURITY.md) · [Thay đổi](CHANGELOG.md) · [Apache-2.0 cho mã tự viết](LICENSE) · [Giấy phép bên thứ ba](NOTICE)
