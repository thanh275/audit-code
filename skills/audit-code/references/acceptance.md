# Ghi nhận và nghiệm thu

`pending` liệt kê phần chưa giải quyết. Dùng danh sách JSON tại `RUN/evidence.json` cho từng đợt rồi gọi `"$CLI" record --run "$RUN"`. Không ghi trực tiếp SQLite. Các mẫu dưới đây minh họa cấu trúc, không phải bằng chứng để dùng lại.

```json
[
  {"kind":"check","id":"AUD-04","status":"PARTIAL","evidence":"app.py dòng 8 gọi main. Chưa kiểm nhánh phục hồi."},
  {"kind":"finding","id":"F-01","status":"FAIL","evidence":"P2 · calc.py dòng 1 loại biên 8. Bài limit.edge6 thất bại. Cần đối chiếu SPEC dòng 7."},
  {"kind":"manual-test","id":"DEVICE-01","status":"BLOCKED","evidence":"Chưa có thiết bị thử được duyệt cho ứng dụng iOS."}
]
```

- `kind` gồm check, host, feature, screen, requirement, manual-test, module, finding, plan, cleanup. Dùng đúng id đã có cho check và host. Module và đường dẫn dọn phải có trong kiểm kê. 1A không ghi plan. Với finding ghi P0 mất dữ liệu hoặc không hoạt động đến P4 cải tiến, bằng chứng tệp và dòng, tái hiện bằng dữ liệu giả, tác động, nguyên nhân và cách xử lý. Với plan ghi thứ tự, phạm vi, điều kiện nghiệm thu và cách hoàn nguyên. Với manual-test ghi môi trường, mục tiêu, ca thử, mã thoát, số bài và hạn chế. Không đưa log thô hoặc dữ liệu đăng nhập vào báo cáo.
- PASS cần quan sát xác nhận. FAIL là sai có căn cứ. PARTIAL cho phần đã thử. BLOCKED thiếu điều kiện. NOT_RUN chưa làm. NOT_FOUND chưa tìm thấy. UNVERIFIED chưa đủ bằng chứng. N/A cần lý do không áp dụng. Không chuyển phần thiếu điều kiện sang N/A chỉ để đạt. 2A không xác nhận hành vi. Đánh giá bằng chứng đọc ở nhóm tĩnh. Nếu chỉ được phép đọc, nêu rõ phần hành vi nằm ngoài phạm vi.
- AUD-01 đến AUD-24 chia theo các mô-đun trong hướng dẫn. AUD-25 tự tổng hợp. Dùng `status`, `pending`, `cases` và bảng chi tiết để đối chiếu tệp đủ điều kiện, bản đồ, mức xem xét thủ công, màn hình, tính năng, yêu cầu và ca thử. Nêu rõ tử số và mẫu số. Tách phần dự kiến khỏi phần đã chạy, trạng thái công cụ khỏi kết quả dự án và artifact khỏi kết luận. Không suy từ mẫu sang toàn bộ.

## Kết quả từ môi trường khác

Chỉ sau khi đã đối chiếu mốc, đích và thao tác thật, chuyển bản tổng hợp đã lọc vào `RUN/evidence`. Dùng định dạng tối thiểu, tên tệp đơn giản. Không sao chép kết quả chứa dữ liệu riêng, log, tên thiết bị hay đường dẫn tuyệt đối. Ví dụ với mốc 1 và môi trường iOS được duyệt.

```sh
"$CLI" import-results --run "$RUN" --revision 1 --platform ios --format junit --file suite.xml
```

- junit chỉ nhận testsuites, testsuite, testcase và các thẻ rỗng failure, error, skipped. Bỏ thuộc tính thừa và phần văn bản. Đếm testcase thực tế, đối chiếu số ở thẻ gốc nếu có.
- xctest dùng bản tổng hợp JSON tối thiểu có totalTestCount, passedTests, failedTests, skippedTests, expectedFailures và result. Chỉ dùng Passed khi kết quả thật tương ứng. Không nhập thư mục xcresult thô.
- lcov dùng .info với mục SF tương đối trong phạm vi, DA và end_of_record. Dòng chạy không chứng minh kiểm thử đúng. Chỉ ghi độ phủ của các dòng đã cung cấp.

Kết quả nhập gắn phiên, SHA-256 và nền tảng do người dùng hoặc AI đã xác minh. Công cụ không thể tự chứng minh nguồn gốc của báo cáo ngoài. Không thay xác minh thiết bị, build hay yêu cầu bằng lệnh nhập.

## Xuất và đối chiếu

```sh
"$CLI" render --run "$RUN"
"$CLI" validate --run "$RUN"
"$CLI" accept --run "$RUN"
```

Mở `00_TONG_QUAN.html` và `01_BAO_CAO_CHI_TIET.md`. Hồ sơ gồm 20 CSV đầy đủ, JSON tổng hợp và SHA256SUMS. Kiểm tra 24 đầu ra, mốc nguồn, chỉ số và việc còn lại. 8A, 8B, 8C thay đổi phần xem nhanh và độ chi tiết khi bàn giao. Các bảng gốc vẫn đủ dòng. `validate` xác minh tính toàn vẹn. `accept` đòi đủ căn cứ áp dụng, không chấp nhận khảo sát mẫu, kiểm thử lỗi, phần thiếu bằng chứng hoặc nguồn thay đổi. PASS chỉ trong phạm vi được phép. Báo cáo thể hiện kết quả máy và nhận định của người kiểm tra, không chứng nhận mọi lỗi đã được tìm thấy.

Giao đường dẫn thật tại máy, tổng hợp ngắn bằng tiếng Việt, danh sách lỗi theo tác động, kết quả trước và sau, giới hạn cùng việc cần quyết định. Giữ báo cáo riêng, không tự đăng.
