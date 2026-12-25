# English

[Tiếng Việt](#tiếng-việt)

Use synthetic fixtures. Run `python3.12 -IB tests/test_skill.py -v` and `python3.12 -IB restore.py --out mcp-src` in a clean checkout. After reviewing installer inputs, update `offline/inputs.sha256` with `python3.12 -IB offline/manifest.py --write`. Run `/bin/sh tests/verify-mac.sh` on Apple Silicon. Use [scale acceptance](docs/ACCEPTANCE.md) for scheduler changes.

Describe the requested scope, results and untested platforms in your PR. For archive updates, verify the original package and source identity, retain all notices, update hashes and retest the relevant launchers. Never include a real audit, personal data or machine-specific paths.

## Tiếng Việt

[English](#english)

Dùng dữ liệu giả. Chạy `python3.12 -IB tests/test_skill.py -v` và `python3.12 -IB restore.py --out mcp-src` trong bản tải sạch. Sau khi rà soát đầu vào bộ cài, cập nhật mã băm bằng `python3.12 -IB offline/manifest.py --write`. Chạy `/bin/sh tests/verify-mac.sh` trên Apple Silicon. Khi sửa bộ điều phối, dùng [bài thử lớn](docs/ACCEPTANCE.md#tiếng-việt).

Nêu phạm vi, kết quả và nền tảng chưa thử trong PR. Khi đổi gói, kiểm bản phân phối và nguồn, giữ các thông báo, cập nhật mã băm và kiểm tra lại lệnh tương ứng. Không đưa báo cáo thật, dữ liệu cá nhân hoặc đường dẫn máy vào kho.
