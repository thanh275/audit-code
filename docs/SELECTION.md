# English

[Tiếng Việt](#tiếng-việt) · [Components and exact versions](COMPONENTS.md)

## Choosing the V3 tools

This is a selection record for the 23 candidates. **Bundled** means tested with the packaged runtime. **Host** means supply an authorized, compatible installation and review its command and data before use. **Deferred** means the ZIP uses a narrower local approach or leaves that job to the project. Links identify the upstream project or distribution for checking terms. The release preserves the included licenses, with no permission assumed for repackaging an SDK.

| Candidate and upstream | Decision for this ZIP | Role and dependency |
|---|---|---|
| [Appium](https://github.com/appium/appium) · Apache-2.0 | Host | Mobile automation needs a matching platform driver and target. |
| [WebdriverIO](https://github.com/webdriverio/webdriverio) · MIT | Deferred | The bundled Playwright path covers the local web checks. |
| [Detox](https://github.com/wix/Detox) · MIT | Host | React Native requires a matching instrumented build. |
| [XCUITest](https://developer.apple.com/documentation/xcuiautomation) · Apple SDK | Host | Run a reviewed UI target in Apple’s toolchain. |
| [Espresso](https://developer.android.com/training/testing/espresso) · AndroidX | Host | The app, instrumentation APK and selected target must match. |
| [UI Automator](https://developer.android.com/training/testing/other-components/ui-automator) · AndroidX | Host | Requires an authorized Android target and project setup. |
| [XCTest](https://developer.apple.com/documentation/xctest) · Apple SDK | Host | Accept a filtered summary from the existing scheme. No Xcode version is pinned. |
| [Hypothesis](https://pypi.org/project/hypothesis/) | Deferred | Explicit bounds and state transitions cover the packaged deterministic cases. No property shrinking is claimed. |
| [fast-check](https://github.com/dubzzz/fast-check) · MIT | Deferred | Reuse reviewed examples and the boundary engine for JS. |
| [pytest](https://docs.pytest.org/en/stable/license.html) · MIT | Bundled | 9.2.0 with four pure Python dependencies. Real parameterized tests, no automatic plugin loading. |
| [Vitest](https://github.com/vitest-dev/vitest) · MIT | Host | Preserve the application’s transforms, dependency versions and test configuration. |
| [Jest](https://github.com/jestjs/jest) · MIT | Host | Use the project’s compatible installation. Node’s own runner is bundled separately. |
| [Allure](https://github.com/allure-framework/allure2) · Apache-2.0 | Deferred | The local journal, CSV and HTML outputs avoid an extra JVM and results service. |
| [BackstopJS](https://github.com/garris/BackstopJS) · MIT | Deferred | Use the same browser, fixture and approved reference as the interaction tests. |
| [Pixelmatch](https://github.com/mapbox/pixelmatch/blob/main/LICENSE) · ISC | Bundled | 8.0.0 and [pngjs](https://github.com/pngjs/pngjs/blob/main/LICENSE) 7.0.0 compare screenshots in memory. |
| [Istanbul](https://github.com/istanbuljs/nyc) | Host | Import filtered LCOV data instead of changing application instrumentation. |
| [Coverage.py](https://github.com/nedbat/coveragepy) · Apache-2.0 | Host | Built-in Python tracing counts executed lines. Host coverage can add a denominator. |
| [JaCoCo](https://www.jacoco.org/jacoco/trunk/doc/license.html) · EPL-2.0 | Host | JVM instrumentation belongs to the target build. |
| [llvm-cov](https://llvm.org/docs/CommandGuide/llvm-cov.html) | Host | Use matching native profiles, binaries and compiler. |
| [Graphviz](https://graphviz.org/license/) | Deferred | Indexed local dependency edges are available in CSV. |
| [Mermaid](https://github.com/mermaid-js/mermaid) · MIT | Deferred | The local report has no script or diagram-renderer dependency. |
| [WireMock](https://github.com/wiremock/wiremock) · Apache-2.0 | Deferred | Ordered synthetic browser responses handle the local cases. No external server. |
| [Testcontainers](https://github.com/testcontainers/testcontainers-java) · MIT | Host | Container engines, authorized images and platform licenses are separate requirements. |

The other new executable is [ShellCheck 0.11.0](https://github.com/koalaman/shellcheck/releases/tag/v0.11.0). The native arm64 archive, license and corresponding source tree travel together. No Homebrew library is needed for this binary. Use a trusted release and check the actual terms before redistributing modified packages. A host tool is never launched solely because the CLI found its name.

## Tiếng Việt

[English](#english) · [Danh mục và phiên bản](COMPONENTS.md#tiếng-việt)

Bảng trên ghi lý do lựa chọn từng công cụ trong 23 ứng viên, kèm liên kết đối chiếu điều khoản. Bundled có bản chạy và bài thử cùng gói. Host dùng môi trường dự án đã duyệt nếu có. Deferred chưa thêm vì có giải pháp cục bộ cho phạm vi hẹp hơn hoặc cần thiết lập riêng. Phát hiện tên công cụ không tự cấp quyền chạy.

| Nhóm | Cách dùng trong V3 |
|---|---|
| pytest và Pixelmatch | Có sẵn pytest 9.2.0 cùng bốn thư viện và Pixelmatch 8.0.0 cùng pngjs 7.0.0. Đã thử ca tham số và so sánh màn hình. |
| Appium, Detox, XCUITest, Espresso, UI Automator, XCTest | Cần dự án, driver, SDK hoặc bản build tương thích với thiết bị. Không ấn định phiên bản Xcode. |
| Vitest, Jest, Istanbul, Coverage.py, JaCoCo, llvm-cov | Giữ công cụ tương thích với ứng dụng, bộ biên dịch và định dạng đo. Có thể nhập kết quả tối thiểu JUnit, XCTest hoặc LCOV đã lọc. |
| WebdriverIO và BackstopJS | Dùng Chromium và Playwright tích hợp cho ca web cục bộ. |
| Hypothesis và fast-check | Bộ sinh ca theo ví dụ, biên và đồ thị trạng thái có kết quả mong đợi rõ. Không có chức năng thu nhỏ ví dụ ngẫu nhiên. |
| Allure, Graphviz, Mermaid | Bảng HTML, CSV và dữ liệu quan hệ liên lô dùng trực tiếp, không cần JVM hay trình dựng sơ đồ. |
| WireMock và Testcontainers | Mô phỏng phản hồi trong trình duyệt và dùng SQLite riêng. Docker, ảnh container và dịch vụ ngoài thuộc môi trường được cấp quyền. |

V3 còn thêm ShellCheck 0.11.0 cho arm64, kèm giấy phép và cây mã nguồn tương ứng. Bản chạy này không cần thư viện Homebrew. Khi phân phối lại, giữ nguyên thông báo của từng gói và xem điều khoản thực tế của đúng phiên bản.
