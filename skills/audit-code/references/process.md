# Chạy và khôi phục lượt

Đặt `CLI="$HOME/.local/share/audit-code/3.0.0/bin/audit-code"`. `ROOT` là đường dẫn tuyệt đối đã xác minh, không đi qua liên kết. `RUN` dưới `~/AI-DEV/02_DEV_TOOLKIT/audits/audit-code/<mã dự án>/<mã lượt>`. Không chọn thư mục bao trùm nơi lưu báo cáo. SQLite là dữ liệu gốc. `state/audit.json` tóm tắt lựa chọn và pha. Đọc `status` để biết số đã đọc, phần còn lại, mốc, màn hình, tính năng, trạng thái công cụ, gợi ý và ca thử. Dùng `--help` cho từng lệnh.

| Lựa chọn | Tham số đi kèm |
|---|---|
| 3B | `--include src`, lặp cho các mục và tài liệu cần thiết |
| 3C | `--base HEAD` hoặc mốc cục bộ. Chỉ theo đường dẫn thay đổi từ mốc, đọc cả file đang có trong cây. Tệp mất được liệt kê. |
| Mã trong Git | `--git-ref HEAD` lặp cho từng mốc được phép. Dùng `@git/<commit>/...` chỉ đọc. Không checkout, pull hay tải đối tượng thiếu. |
| Kho lồng | `--nested sub/app` duyệt riêng từng kho. Chạy 3C và mốc lịch sử riêng tại gốc kho đó. |
| 6B/C | `--document SPEC.md` lặp cho từng tài liệu văn bản trong phạm vi. 6B chỉ lập chỉ mục yêu cầu từ tài liệu chỉ định. |
| 9A | `--sample 200` tùy chọn. Ưu tiên mã rồi đường dẫn, thêm tài liệu đã chỉ định. |
| 13A/B | `--platform web` và lặp nếu B. Chọn web, ios, macos, android, windows, backend, cli, database, flutter, electron, react-native hoặc services. 13C tự nhận diện. |
| Mọi lượt | `--exclude private-dir` hoặc `--metadata generated` chỉ liệt kê siêu dữ liệu. Có thể lặp. Bổ sung `--asset public/sample.png` cho hình hoặc font thử đã duyệt trong 5B. |
| 14A/B/C | Mặc định 64, 256 hoặc 1024 đầu vào mỗi lô. `--batch N` thay kích thước, `--timeout N` thay ngân sách giây cho từng công cụ hoặc ca thử. |
| 15A/B/C | Một giao dịch, một nhóm hoặc xử lý liên tục. `--batches N` dừng sớm nếu cần. Với exercise, N giới hạn số ca của lần gọi này. |

```sh
"$CLI" questions
RUN=$("$CLI" start --root "$ROOT" --choice 1B 2A 3B 4B 5A 6B 7B 8C 9B 10A 11B 12A 13A 14B 15C --include src --include SPEC.md --document SPEC.md --platform web)
"$CLI" status --run "$RUN"
"$CLI" pending --run "$RUN" --kind check --page 1 --size 25
"$CLI" resume --run "$RUN"
```

1. `census` xác định biên dự án, Git, loại tệp. `reading` đọc theo lô, SHA-256 cho tệp văn bản đọc thành công. `planning` nối quan hệ và lập hàng đợi. `tools` chạy bộ đọc. `review` dành cho AI, người dùng, thử nghiệm và kết luận.
2. `resume` kiểm tra biến động rồi chỉ xử lý phần tĩnh còn chờ. `refresh` tiếp nhận thay đổi ngoài lượt sửa, cập nhật chỉ mục, xóa kết luận bị ảnh hưởng, giữ lịch sử và thu hồi mã duyệt ca thử. Không coi thay đổi do AI khác là do mình thực hiện.
3. `pending` hỗ trợ `--kind check|case|host|feature|screen|requirement|finding|plan|manual-test|external|module|cleanup`, một giá trị mỗi lần. Khi ghi kết quả, danh sách thu hẹp, hãy đọc lại từ trang đầu. Đừng bỏ sót các trang sau khi có mục đang bị chặn.
4. `retry --run "$RUN" --tool serena --timeout 600` thử lại lô chưa có kết quả. `retry --run "$RUN" --cases` đưa ca chưa đạt về NOT_RUN, không tự chạy. Với ca đã xếp hàng và đã duyệt, tiếp tục bằng `exercise`. Đổi ngân sách hoặc đầu vào thì `queue` lại và kiểm tra mã mới.
5. Mã thoát 0 cho thao tác thành công, 2 cho lỗi đầu vào hay điều kiện, 3 cho trôi nguồn khi resume, 4 cho kết quả ca chưa đạt hoặc từ chối nghiệm thu, 130 khi người dùng ngắt. Một lệnh có thể thành công trong khi dự án còn PARTIAL. Sau ngắt, kiểm tra lại `status`. Bước chưa commit được làm lại. Trước khi thử lại giao dịch bên ngoài phải xác minh lần trước.
6. Lượt V1/V2 hỗ trợ đọc trạng thái, đối chiếu, xuất và kiểm định theo định dạng cũ. Dùng `start` mới để áp dụng V3. Không sửa SQLite bằng tay, không đặt đầu ra trong dự án.
