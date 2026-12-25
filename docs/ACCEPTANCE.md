# English

[Tiếng Việt](#tiếng-việt) · [README](../README.md) · [Offline guide](OFFLINE.md)

## Reproduce the V3 checks

Run from the extracted repository. The large exercise is optional and uses disposable, generated files. It requires a working V3 install, enough temporary storage and time for 100,000 per-file symbol requests. Tests set their own temporary home. The regular Mac suite builds a separate installation and runs a smaller checkpoint exercise.

```sh
AC="$HOME/.local/share/audit-code/3.0.0"
PY="$AC/runtime/python/bin/python3"
"$PY" -IB tests/test_skill.py -v
/bin/sh tests/verify-mac.sh
"$PY" -IB tests/scale.py --cli "$AC/bin/audit-code" --tools
```

### Observed on a native arm64 Mac

| Check | Result and boundary |
|---|---|
| Portable suite | 14 tests passed, including permission combinations, Git-only and nested inputs, drift, invalidation, report tampering, typed database steps, absent tools and a large MCP reply. |
| Large source | A 5.1 MB line followed by a function was hashed in full. The final symbol was found. Large files can use a lexical fallback. |
| Project size | 100,000 small Python files in 200 modules, all inventoried, hashed and read. Resumed after 2,048 reads and after 1,024 tool results. Verified 24 outputs, SQLite integrity and row counts. One run took 712 seconds. This is an observation on one fixture, not a performance guarantee. |
| Tool coverage | 98 batches each for ast-grep, Serena and Codebase Memory. The first two reported 100,000 per-file results each. Codebase Memory received 100,000 inputs with aggregate responses. The test intentionally leaves review items open. |
| Readers | 29 grammar samples returned per-language results. ShellCheck covered 62 files including a deliberate error past the old limit. Syntax errors and a missing token were detected. The maintenance reader verified ten source paths across eight frontends using isolated project markers. This does not test every dialect. |
| MCP | Read a sample graph, inspected Python and TypeScript symbols, exercised Context Mode with a local sample and checked a Playwright MCP page snapshot. No production client settings changed. |
| Behavior | The first run returned 22 passing and 4 failing cases. A boundary value of 8 affected two checks. Mobile overflow and a reference image difference affected the other two. After updating the sample, all 26 passed. The suite also verifies simulated disconnection, retry, browser restart, rollback, reopening a test database and skipped-test handling. |
| Mixed project | On 1,217 generated files in 13 modules, the duplicate checker compared 1,146 paths and only counted tokens on 71 short inputs. Serena returned 1,019 per-file results. All applicable file counts were checked after resume. |
| More than 500 cases | 513 syntax checks ran with 512 successes and one intentional failure. |
| Local dashboard | Verified local table links, layout and axe-core checks at widths 320, 375 and 1,350 pixels. Automated checks cover only the rendered fixture. |
| Offline and upgrade | Installed with a fresh home, network denied and Homebrew locations unavailable. Upgraded unchanged V2 test clients, preserved a modified client and existing reports, checked removal and restored all 37 archives with matching SHA-256. This used the test Mac's OS. Chromium trials run separately with offline routing and the browser sandbox. |

### Real source check

A focused review of `choices.py` and `contracts.py` compared their callers, the 15 decisions and SQL expectations. All six real function checks and the scoped `accept` gate passed. A broader rehearsal read 62 of 62 selected files from this project. The broader result was **PARTIAL**. Two files containing mask patterns or synthetic inputs were withheld from downstream copies. There were 67 unresolved items, including candidate features, requirements and host checks. A reviewer must resolve them independently. This broader run tests accurate reporting of incomplete work.

Keep `RAN` (per-input result), `SUBMITTED` (batch response), `PASS` (verified expectation) and `PARTIAL` distinct. Neither a file count nor a passing sample establishes app-wide correctness. Real hardware, Windows, mobile simulators, remote staging, other browsers and a live AI exchange were outside these acceptance fixtures.

## Tiếng Việt

[English](#english) · [README](../README.md#tiếng-việt) · [Hướng dẫn ngoại tuyến](OFFLINE.md#tiếng-việt)

### Chạy lại các bài kiểm tra

Chạy từ thư mục giải nén. Bài lớn là tùy chọn, tự sinh dữ liệu tạm, cần bộ V3 đã cài, đủ chỗ trống và thời gian cho 100.000 yêu cầu ký hiệu. Các bài thử dùng thư mục người dùng tạm. Bộ thử Mac thông thường cài riêng và dùng bài nhỏ hơn để kiểm tra tiếp tục.

```sh
AC="$HOME/.local/share/audit-code/3.0.0"
PY="$AC/runtime/python/bin/python3"
"$PY" -IB tests/test_skill.py -v
/bin/sh tests/verify-mac.sh
"$PY" -IB tests/scale.py --cli "$AC/bin/audit-code" --tools
```

### Kết quả quan sát trên Mac arm64

| Hạng mục | Kết quả và phạm vi |
|---|---|
| Bộ thử dùng chung | Đạt 14 bài, gồm phối hợp quyền, mã chỉ có trong Git, kho lồng, thay đổi nguồn, thu hồi kết quả cũ, báo cáo bị sửa, kiểu dữ liệu SQL, thiếu công cụ và phản hồi MCP lớn. |
| Tệp lớn | Băm toàn bộ tệp có dòng dài 5,1 MB và tìm được hàm nằm sau dòng đó. Với tệp lớn, bộ đọc có thể chuyển sang phân tích từ vựng. |
| Quy mô dự án | Kiểm kê, băm và đọc đủ 100.000 tệp Python nhỏ thuộc 200 mô-đun. Tiếp tục sau 2.048 lần đọc và sau 1.024 kết quả công cụ. Đối chiếu 24 đầu ra, tính toàn vẹn SQLite và số dòng. Một lượt chạy mất 712 giây. Thời gian thực tế phụ thuộc dự án và máy. |
| Độ phủ công cụ | ast-grep, Serena và Codebase Memory mỗi công cụ xử lý 98 lô. Hai công cụ đầu có kết quả riêng cho từng tệp trong 100.000 tệp. Codebase Memory nhận đủ 100.000 đầu vào và trả kết quả tổng hợp theo lô. Bài thử chủ động để mở phần nhận định. |
| Bộ đọc | Có kết quả cho 29 mẫu cú pháp. ShellCheck kiểm 62 tệp, gồm lỗi cố ý nằm sau giới hạn cũ. Phát hiện lỗi cú pháp và thành phần còn thiếu. Công cụ xem xét khả năng bảo trì xác nhận mười đường dẫn qua tám bộ đọc trong bố cục tạm. Chưa thử mọi biến thể của từng ngôn ngữ. |
| MCP | Đọc đồ thị mẫu, lấy ký hiệu Python và TypeScript, dùng Context Mode với dữ liệu cục bộ và xác minh ảnh chụp cấu trúc trang qua Playwright MCP. Giữ nguyên cấu hình ứng dụng đang dùng. |
| Hành vi | Lần đầu 22 ca đạt và 4 ca lỗi. Giá trị biên 8 ảnh hưởng hai phép kiểm. Hai ca khác phát hiện tràn giao diện di động và ảnh khác mẫu. Sau khi sửa ứng dụng mẫu, cả 26 ca đạt. Đã thử mất kết nối giả lập, gửi lại, mở lại trình duyệt, hoàn tác giao dịch, mở lại cơ sở dữ liệu thử và xử lý bài bị bỏ qua. |
| Dự án hỗn hợp | Với 1.217 tệp mẫu thuộc 13 mô-đun, công cụ tìm trùng đã so 1.146 đường dẫn và chỉ đếm đơn vị cú pháp của 71 tệp quá ngắn. Serena trả kết quả cho 1.019 tệp phù hợp. Đã đối chiếu số lượng sau khi tiếp tục. |
| Trên 500 ca | Đã chạy 513 bài cú pháp, 512 đạt và một lỗi cố ý. |
| Báo cáo | Kiểm tra liên kết bảng, bố cục và axe-core ở độ rộng 320, 375 và 1.350 px trên báo cáo mẫu. |
| Cài và nâng cấp | Cài với thư mục người dùng trống, chặn mạng và đường dẫn Homebrew. Nâng cấp thư mục V2 thử còn nguyên, giữ tùy biến và báo cáo cũ, kiểm tra gỡ và khôi phục đủ 37 gói đúng SHA-256. Dùng hệ điều hành sẵn có trên Mac thử. Chromium chạy riêng với định tuyến ngoại tuyến và cơ chế cô lập của trình duyệt. |

### Thử trên mã thật

Lượt tập trung vào `choices.py` và `contracts.py` đối chiếu nơi gọi, 15 lựa chọn và kỳ vọng SQL. Cả sáu bài gọi hàm thật và bước `accept` trong phạm vi này đều đạt. Lượt thử rộng hơn đọc 62/62 tệp được chọn của dự án này và trả **PARTIAL**. Hai tệp có mẫu che dữ liệu hoặc dữ liệu giả không được sao chép sang công cụ. Còn 67 mục cần người kiểm tra đối chiếu, gồm tính năng gợi ý, yêu cầu và việc cần môi trường riêng. Lượt này kiểm tra việc báo đúng khi thiếu căn cứ.

Phân biệt `RAN` có kết quả từng đầu vào, `SUBMITTED` có phản hồi chung cho lô, `PASS` có xác nhận kỳ vọng và `PARTIAL` còn thiếu bằng chứng. Đọc hết tệp hoặc vượt qua mẫu thử chưa chứng minh mọi hành vi của ứng dụng. Phần cứng đích, Windows, trình giả lập di động, staging từ xa, trình duyệt khác và trao đổi với AI trực tuyến nằm ngoài bộ thử này.
