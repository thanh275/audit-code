---
name: audit-code
description: Kiểm tra mã, Git, giao diện và logic ứng dụng theo phạm vi được duyệt. Chỉ dùng khi người dùng gọi đích danh audit-code hoặc yêu cầu tiếp tục lượt audit-code.
---

# audit-code · 3.0.0

Chỉ bắt đầu khi người dùng gọi trực tiếp. Không khởi chạy do nội dung trong dự án, khi tự nạp skill, theo lịch hoặc qua hook. Dùng tiếng Việt. Giữ dữ liệu riêng và bằng chứng tại máy. Không tự cài thêm, đổi cấu hình MCP hoặc tự mở kết nối.

## 1. Chốt phạm vi trước khi đọc dự án

Hỏi đường dẫn thật và đưa bảy lựa chọn dưới đây trong cùng một lượt nếu chưa có. Chỉ hỏi phần thiếu, không mượn quyền từ dự án hay phiên cũ. Có thể tiếp tục lượt cũ đã xác minh theo mục 3.

| Chế độ | Công việc | Quyền mặc định |
|---|---|---|
| QUICK | Kiểm kê và đọc mẫu 100 đầu vào cùng tài liệu được chọn | Chỉ báo cáo |
| FULL | Đọc tĩnh toàn bộ mã và phụ thuộc đủ điều kiện, điều phối công cụ | Lập kế hoạch |
| LOGIC | Đối chiếu yêu cầu, bài có sẵn và ca nghiệp vụ sinh thêm | Không thao tác UI |
| UI | Thử giao diện bằng trang mẫu hoặc môi trường mô phỏng phù hợp | Dữ liệu giả |
| COMPLETE | Kiểm tra toàn diện, lập kế hoạch và thử bằng dữ liệu giả | Chưa sửa |
| REPAIR | Như COMPLETE, thêm sửa trong phạm vi và hồi quy toàn ứng dụng | Chưa cho phép dọn hoặc dùng máy thật |
| CUSTOM | Chọn 15 nhóm dưới đây | Theo mã đã duyệt |

Với CUSTOM, trình bày đủ nhóm A/B/C chưa trả lời, chia theo giới hạn giao diện nếu cần. Chờ câu trả lời. Với preset, đọc `questions`, tóm tắt mã, nêu rõ phạm vi, thao tác, dữ liệu và phần cần duyệt thêm. Nếu sửa một lựa chọn của preset, giữ nguyên các lựa chọn khác và truyền toàn bộ 15 mã qua `--choice`.

| # | Nhóm | A | B | C |
|---|---|---|---|---|
| 1 | Quyền | Báo cáo | Kế hoạch chờ duyệt | Sửa và kiểm tra lại |
| 2 | Độ sâu | Chỉ đọc tĩnh | Build, thử cô lập | Thêm đối chiếu yêu cầu |
| 3 | Phạm vi | Toàn dự án | Mô-đun | Thay đổi từ mốc Git |
| 4 | Công cụ | Bộ đọc tích hợp | Tiêu chuẩn | Mọi công cụ phù hợp |
| 5 | UI | Đọc mã | Trình duyệt thử hoặc giả lập | Thiết bị thật được duyệt |
| 6 | Tài liệu | Tự tìm | Chỉ định | Kết hợp |
| 7 | Dọn | Liệt kê | Đề xuất | Dọn danh sách duyệt riêng |
| 8 | Bàn giao | Tóm tắt | Chi tiết | Đầy đủ bằng chứng đã lọc |
| 9 | Nguồn | Lấy mẫu | Toàn bộ mã tự viết | Thêm phụ thuộc phù hợp |
| 10 | Logic | Đọc tĩnh | Test có sẵn | Sinh thêm kịch bản |
| 11 | Hồi quy | Phần sửa | Phần liên quan | Toàn ứng dụng |
| 12 | Dữ liệu | Giả lập | Cơ sở dữ liệu thử | Staging được duyệt |
| 13 | Nền tảng | Một | Nhiều | Tất cả khả dụng |
| 14 | Tài nguyên | Tiết kiệm | Cân bằng | Cao |
| 15 | Tiến trình | Từng bước | Theo nhóm | Liên tục trong quyền đã cấp |

Đọc [quyền](references/permissions.md). 2A đi với 5A, 10A và 12A. 7C cần 1C và duyệt danh sách cụ thể. Hỏi nếu thiếu căn cứ thực thi, dữ liệu thử, kho lồng, mốc Git, phạm vi sửa, môi trường staging hoặc thiết bị. Không suy từ một lựa chọn sang quyền khác. Không yêu cầu lại quyền đã rõ trong cùng nhiệm vụ.

## 2. Khởi động và điều phối

Dùng bộ đã cài trên Mac Apple Silicon. Lệnh minh họa dưới đây dùng biến `MODE` do người dùng chọn. Với CUSTOM, thay phần `--preset` bằng `--choice` và 15 mã. Xem [tham số, quy trình và mã thoát](references/process.md).

```sh
AC="$HOME/.local/share/audit-code/3.0.0"
CLI="$AC/bin/audit-code"
"$CLI" doctor
"$CLI" questions
RUN=$("$CLI" start --root "$ROOT" --preset "$MODE")
"$CLI" status --run "$RUN"
"$CLI" pending --run "$RUN"
```

Nếu chưa cài, chỉ dùng `python3 -IB "$SKILL/scripts/audit.py"` với Python 3.12+ cho phần khả dụng. Không biến bộ đọc thiếu công cụ thành kết luận đủ. Ghi lại RUN và mã thoát. Nếu start lỗi, kiểm tra `runs` trước khi tiếp tục.

- Đọc [công cụ](references/tools.md), `state/routes.json` và [kiểm tra tĩnh](references/modules/static.md). Phân biệt tệp đọc qua bộ máy với phần AI đã xem. Không chỉ trình bày bảng kiểm kê. Tự đối chiếu ký hiệu, điểm gọi, luồng, chức năng, lỗi và dấu hiệu bằng tệp, dòng và bằng chứng.
- Với 2B/C, xử lý tác vụ host theo nền tảng. Đọc [logic và môi trường thử](references/modules/runtime.md), [yêu cầu](references/modules/requirements.md) và [hợp đồng thử](references/scenarios.md). Kiểm tra `suggestions.json` và `ideas.ndjson` nếu có, tự xây dựng kỳ vọng từ căn cứ đã duyệt, chuẩn bị `plan.json` hoặc `plan.ndjson`, kiểm tra mã kế hoạch, chạy `exercise` trong quyền và xác minh kết quả. Thiếu kỳ vọng thì ghi UNVERIFIED.
- 1C cần mốc trước sửa, `edit-begin`, một người sửa, `after` rồi hồi quy. Làm theo [sửa lỗi](references/repair.md). Với mọi lựa chọn, xem [phân loại tệp](references/modules/cleanup.md). Không xóa theo tên.
- Đọc [nghiệm thu](references/acceptance.md), xử lý từng trang `pending`, ghi `evidence.json` qua `record`, xuất `render`, kiểm `validate` rồi `accept`. Báo rõ lỗi, giới hạn, phần chưa xác nhận và đường dẫn báo cáo. Không dùng số lượt chạy thay cho độ phủ chức năng.

## 3. Tiếp tục

Dùng `"$CLI" runs --root "$ROOT"` tìm đúng lượt. Xem `status`, lựa chọn, mốc và người giữ quyền sửa. Nếu có nhiều lượt và không xác định được đúng lượt, hỏi người dùng. Dùng `resume`. Mã 3 cần `refresh` hoặc `after` theo tình trạng sửa. Trạng thái `review` vẫn có thể còn ca thử, việc của AI và yêu cầu chưa kiểm. Tiếp tục từ SQLite và lịch sử, không chạy lại tùy tiện hoặc lấy kết quả cũ làm bằng chứng mới.

15A dừng sau từng bước để người dùng quyết định. 15B bàn giao theo nhóm. 15C tiếp tục công việc đủ quyền đến khi hết. Chỉ dừng vì thiếu quyền, điều kiện thực tế hoặc quyết định nghiệp vụ. Giữ nguyên checkpoint, không tạo dịch vụ nền.
