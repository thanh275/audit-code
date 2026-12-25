"""V3 decision table and validation. No ambient approval or implicit project execution."""

import re

VERSION = "3.0.0"
TABLE = [
    ("Quyền xử lý", "Báo cáo", "Kế hoạch chờ duyệt", "Sửa đúng quyền và kiểm tra lại"),
    ("Độ sâu", "Chỉ đọc", "Thêm build và thử nghiệm", "Đối chiếu cả yêu cầu"),
    ("Phạm vi", "Toàn dự án", "Mô-đun", "Thay đổi từ mốc Git"),
    ("Công cụ", "Tích hợp nhanh", "Tiêu chuẩn", "Tất cả phù hợp"),
    ("Giao diện", "Đọc mã", "Trình duyệt thử hoặc giả lập", "Thiết bị thật được duyệt"),
    ("Tài liệu", "Tự tìm", "Chỉ định", "Kết hợp"),
    ("Dọn dẹp", "Liệt kê", "Đề xuất", "Dọn danh sách đã duyệt riêng"),
    ("Bàn giao", "Tóm tắt", "Chi tiết", "Đủ bằng chứng đã lọc"),
    ("Độ phủ", "Lấy mẫu", "Mã tự viết", "Cả phụ thuộc phù hợp"),
    ("Logic", "Phân tích tĩnh", "Bài thử có sẵn", "Sinh thêm kịch bản"),
    ("Hồi quy", "Phần sửa", "Cả phần liên quan", "Toàn ứng dụng"),
    ("Dữ liệu thử", "Giả lập", "Cơ sở dữ liệu thử", "Staging đã duyệt"),
    ("Nền tảng", "Một", "Một số", "Tất cả khả dụng"),
    ("Tài nguyên", "Tiết kiệm", "Cân bằng", "Cao"),
    ("Tiến trình", "Từng bước", "Theo nhóm", "Liên tục trong quyền đã cấp"),
]
PRESETS = {
    # Stable defaults. No preset requests a live device, cleanup or staging.
    "QUICK": "1A 2A 3A 4A 5A 6A 7A 8A 9A 10A 11A 12A 13C 14A 15C",
    "FULL": "1B 2A 3A 4C 5A 6A 7B 8C 9C 10A 11C 12A 13C 14B 15C",
    "LOGIC": "1B 2C 3A 4B 5A 6A 7A 8C 9B 10C 11C 12A 13C 14B 15C",
    "UI": "1B 2B 3A 4B 5B 6A 7A 8B 9B 10C 11C 12A 13C 14B 15C",
    "COMPLETE": "1B 2C 3A 4C 5B 6A 7B 8C 9C 10C 11C 12A 13C 14B 15C",
    "REPAIR": "1C 2C 3A 4C 5B 6A 7B 8C 9C 10C 11C 12A 13C 14B 15C",
}
PLATFORMS = (
    "web",
    "ios",
    "macos",
    "android",
    "windows",
    "backend",
    "cli",
    "database",
    "flutter",
    "electron",
    "react-native",
    "services",
)
GROUPS = (
    "Dự án và nền tảng",
    "Kiểm kê nguồn",
    "Trạng thái Git",
    "Kiến trúc và điểm vào",
    "Quan hệ phụ thuộc",
    "Khám phá tính năng",
    "Tài liệu và yêu cầu",
    "Chất lượng mã",
    "Phân tích nghiệp vụ",
    "Mã có thể dư thừa",
    "Mã trùng",
    "Luồng dữ liệu",
    "Toàn vẹn và vệ sinh dữ liệu",
    "Build và môi trường",
    "Khám phá màn hình",
    "Hiển thị và trải nghiệm",
    "Chức năng",
    "Quy tắc nghiệp vụ",
    "Tích hợp",
    "Nhất quán dữ liệu",
    "Khôi phục",
    "Hiệu năng",
    "Sửa và hồi quy",
    "Phân loại tệp",
    "Nghiệm thu",
)
RUNTIME_GROUPS = {14, 16, 17, 18, 19, 20, 21, 22}
CHUNK = {"14A": 64, "14B": 256, "14C": 1024}


def questionnaire():
    return dict(
        version=VERSION,
        presets={**PRESETS, "CUSTOM": None},
        questions=[dict(number=i, title=t, A=a, B=b, C=c) for i, (t, a, b, c) in enumerate(TABLE, 1)],
    )


def select(preset, raw):
    if preset == "CUSTOM":
        preset = None
    if preset and raw:
        raise ValueError("Chọn một preset hoặc 15 mã CUSTOM")
    values = PRESETS[preset].split() if preset else [s.upper() for s in raw or []]
    if len(values) != 15 or any(
        v not in {f"{i}{letter}" for letter in "ABC"} for i, v in enumerate(values, 1)
    ):
        raise ValueError("Cần đúng 15 mã theo thứ tự 1–15 hoặc một preset. Xem questions")
    if "2A" in values and not {"5A", "10A", "12A"}.issubset(values):
        raise ValueError("2A chỉ đi với 5A, 10A và 12A")
    if "7C" in values and "1C" not in values:
        raise ValueError("7C cần 1C và danh sách được duyệt riêng")
    return values


def options(a):
    from scan import norm

    v = select(a.preset, a.choice)
    policy = {"choice": v, "preset": a.preset or "CUSTOM"}
    for k in ("include", "exclude", "metadata", "document", "nested", "asset"):
        policy[k] = sorted({norm(i) for i in getattr(a, k)})
    if a.asset and "5B" not in v:
        raise ValueError("Chỉ dùng --asset cho tài nguyên thử giao diện 5B đã duyệt")
    if bool(a.include) != ("3B" in v):
        raise ValueError("Chỉ 3B cần --include. Dùng --base cho 3C")
    if bool(a.base) != ("3C" in v):
        raise ValueError("3C cần --base <mốc Git cục bộ>")
    if bool(a.document) != ("6A" not in v):
        raise ValueError("6B/C cần --document trong phạm vi. 6A tự tìm")
    count = len(set(a.platform))
    if ("13A" in v and count != 1) or ("13B" in v and count < 2) or ("13C" in v and count):
        raise ValueError("13A cần một --platform, 13B cần nhiều, 13C tự nhận diện")
    if a.nested and a.base:
        raise ValueError("Chạy 3C riêng tại từng kho để dùng đúng mốc")
    if a.sample is not None and "9A" not in v:
        raise ValueError("Chỉ 9A dùng --sample")
    for ref in [*a.git_ref, *([a.base] if a.base else [])]:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./~-]*", ref) or ".." in ref:
            raise ValueError("Dùng tên nhánh, tag hoặc mã commit đơn lẻ")
    return dict(
        policy,
        platform=sorted(set(a.platform)),
        base=a.base,
        git_ref=sorted(set(a.git_ref)),
        sample=(a.sample or 100) if "9A" in v else None,
        batch=a.batch or CHUNK[v[13]],
        timeout=a.timeout,
    )
