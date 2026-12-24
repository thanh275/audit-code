# audit-code

[English](#english) · [Tiếng Việt](#tiếng-việt) · [MCP setup](docs/MCP.md)

## English

A Vietnamese Codex skill for reviewing a project and keeping evidence outside its source tree. The Python CLI inventories files, records changes and renders reports. The agent reviews the evidence and performs authorized checks. A generated report starts with **24 NOT_RUN checks**.

### Install

Download the full [v1.0.0 release](https://github.com/thanh27592/audit-code/releases/tag/v1.0.0) or clone the repository. Keep the repository for MCP recovery. This macOS/Linux example installs only the skill and stops if it already exists. Use Python 3.10+ for the skill.

```sh
git clone https://github.com/thanh27592/audit-code.git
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

For example, **1B 2A** requests a plan without executing project code. Run commands outside the target. Use a physical path without symlinks. Review exclusions first. Never point the scanner at private inputs. See [scope](skills/audit-code/references/permissions.md).

### Try a disposable example

```sh
CLI="$HOME/.agents/skills/audit-code/scripts/audit.py"
ROOT=$(mktemp -d) && ROOT=$(cd "$ROOT" && pwd -P) || exit 1
printf 'print("Hello")\n' > "$ROOT/hello.py"
RUN=$(python3 -I -B "$CLI" start --root "$ROOT" --choice 1B 2A)
python3 -I -B "$CLI" render --run "$RUN"
python3 -I -B "$CLI" validate --run "$RUN"
```

![CLI help from a local run](docs/cli.svg)

The CLI writes a snapshot, a review template and the tool inventory under `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/`. Complete `review.json` with reviewed evidence before final rendering. Open `00_TONG_QUAN.html` locally or use Markdown and CSV. Keep the run private. Use `resume` to detect drift (exit 3), `after` for approved 1C changes and `validate` to check output integrity. See the [workflow](skills/audit-code/references/process.md).

### Recover the MCP servers

Both source trees are in this repository, including build inputs and license notices. No submodules, Git LFS or upstream Git checkout. Run `python3.12 -I -B restore.py --out mcp-src` in the repository and follow [the build and configuration guide](docs/MCP.md). The core CLI runs without either server. Compilers, Python packages, language servers and optional external CLI tools are separate prerequisites. The bundle does not provide a fully offline workstation.

![Verified archives](docs/sources.svg)

### Support the project

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md) · [Apache-2.0 for original work](LICENSE) · [Third-party terms](NOTICE)

## Tiếng Việt

[English](#english) · [Hướng dẫn MCP](docs/MCP.md#tiếng-việt)

Skill Codex kiểm tra dự án bằng tiếng Việt và lưu bằng chứng ngoài thư mục nguồn. CLI Python kiểm kê tệp, so sánh thay đổi và xuất báo cáo. AI đánh giá bằng chứng và thực hiện các phép kiểm được phép. Báo cáo mới có **24 mục NOT_RUN**.

### Cài đặt

Tải trọn [bản v1.0.0](https://github.com/thanh27592/audit-code/releases/tag/v1.0.0) hoặc dùng khối lệnh cài đặt ở [phần trên](#install). Nếu tải ZIP, giải nén rồi chạy từ dòng `mkdir -p` tại thư mục gốc. Lệnh dành cho macOS/Linux, cần Python 3.10+ và dừng nếu thư mục skill đã tồn tại. Giữ cả repo để khôi phục MCP.

Mở phiên Codex mới và gọi `Dùng $audit-code kiểm tra /đường/dẫn/tuyệt/đối`. Chọn một đáp án mỗi hàng.

| Quyết định | A | B | C |
|---|---|---|---|
| 1. Hành động | Báo cáo | Báo cáo và kế hoạch | Sửa trong phạm vi được phép và kiểm tra lại |
| 2. Độ sâu | Chỉ đọc tĩnh | Thêm build và kiểm thử cô lập | Thêm đối chiếu yêu cầu đã duyệt |

Ví dụ **1B 2A** lập kế hoạch, không chạy mã dự án. Dùng đường dẫn thật, chạy ngoài dự án, xác định trước phần loại trừ và tránh dữ liệu riêng. Xem [phạm vi](skills/audit-code/references/permissions.md) và [ví dụ thử với dữ liệu giả](#try-a-disposable-example).

![Trợ giúp CLI](docs/cli.svg)

CLI lưu bản đồ, mẫu đánh giá và danh sách công cụ dưới `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/`. Điền bằng chứng vào `review.json` trước khi xuất kết quả cuối. Mở `00_TONG_QUAN.html` tại máy hoặc xem Markdown, CSV. Giữ riêng thư mục kết quả. Dùng `resume` để phát hiện thay đổi (mã 3), `after` khi sửa theo 1C và `validate` để xác minh tệp đầu ra. Xem [quy trình](skills/audit-code/references/process.md).

### Khôi phục MCP

Repo chứa mã nguồn hai MCP, đầu vào build và giấy phép. Không cần submodule, Git LFS hay clone repo gốc. Chạy `python3.12 -I -B restore.py --out mcp-src` rồi làm theo [hướng dẫn build và cấu hình](docs/MCP.md#tiếng-việt). CLI cơ bản chạy độc lập. Trình biên dịch, gói Python, máy chủ ngôn ngữ và CLI bổ trợ cần chuẩn bị riêng. Máy mới có thể cần Internet để tải các gói này.

![Xác minh hai gói nguồn](docs/sources.svg)

### Ủng hộ dự án

[Ko-fi](https://ko-fi.com/thanh2705) · [Donate.io.vn](https://donate.io.vn/nguyen-phuoc-thanh)

[Đóng góp](CONTRIBUTING.md) · [Bảo mật](SECURITY.md) · [Thay đổi](CHANGELOG.md) · [Apache-2.0 cho mã tự viết](LICENSE) · [Giấy phép bên thứ ba](NOTICE)
