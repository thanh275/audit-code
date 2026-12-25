# Build và hành vi

Đọc [kịch bản](../scenarios.md) trước khi chạy. Ghép các hướng dẫn theo nền tảng thực tế. Mỗi nhiệm vụ host cần đích thử, lệnh đã rà, mã thoát, số ca thật, bằng chứng đã lọc và giới hạn. Đặt tệp sinh, cấu hình thử và sản phẩm build ngoài nguồn thật. Xác minh đúng biến thể, phiên bản, thiết bị và dữ liệu giả. Không truyền biến môi trường đăng nhập cho ứng dụng thử.

| Môi trường | Cách đối chiếu |
|---|---|
| [Web](../platforms/web.md) | Bộ thử tự động dùng Chromium. Firefox và WebKit cần browser tương thích có sẵn trong host. So sánh viewport nhỏ và lớn, điều hướng, bàn phím, thao tác, tải lại, pixel và trợ năng. |
| [Android](../platforms/android.md) | Gradle, emulator hoặc thiết bị được duyệt. Đọc kết quả instrumentation đã lọc. |
| [iOS](../platforms/ios.md) và [macOS](../platforms/macos.md) | Dùng Xcode đang chọn nếu tương thích dự án. Không ghim hoặc đổi Xcode. Kiểm XCTest và thao tác UI. |
| [Windows](../platforms/windows.md) | Cần môi trường Windows đã duyệt để xác nhận hành vi native. |
| [Backend, CLI](../platforms/backend.md), worker, scheduler | Hàm, ca đơn vị, dòng lệnh, hợp đồng, mô phỏng dịch vụ và thử lại. Không kết nối nhà cung cấp ngoài. |
| Database | Chỉ dùng schema thử trong SQLite tạm với 12B hoặc DB thử được duyệt. So sánh kết quả đọc, giao dịch, ràng buộc, rollback và mở lại. |
| Flutter, React Native, Electron | Xác định công cụ có sẵn, ứng dụng con và nền tảng đích. Tách JS, Dart, renderer và bridge native. Không dùng bằng chứng một lớp thay cho cả app. |
| Monorepo và microservices | Lập danh sách ứng dụng, thư viện dùng chung và dịch vụ. Kiểm hợp đồng qua biên, thứ tự sự kiện, lỗi, thử lại và nhất quán dữ liệu. |

AUD-14 xác minh môi trường build. AUD-15 lập danh sách màn hình và thao tác. AUD-16 kiểm bố cục, trợ năng và thao tác. AUD-17 và 18 xác minh chức năng và quy tắc. AUD-19 đến 21 theo dõi tích hợp, nhất quán và phục hồi. AUD-22 nêu cấu hình, bước đo, số lần, ngân sách được duyệt và sai lệch. Thời gian cả ca có chi phí khởi động, khác thời gian phản hồi ứng dụng. Với thiết bị thật, staging và dịch vụ, không phát sinh chi phí hoặc thay đổi dữ liệu thật khi chưa có quyền riêng.
