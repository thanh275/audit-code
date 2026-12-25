"""One compact terminal view. Computed exclusively from the current SQLite checkpoint."""

from choices import VERSION
from ledger import get, one, tally


def report(db, lang):
    en = lang == "en"
    data = tally(db)
    files = data["files"]
    cases = data["cases"]
    lines = [
        f"AUDIT-CODE  {VERSION}   /   {get(db, 'policy').get('preset', 'CUSTOM')}   /   {data['phase'].upper()}",
        "─" * 58,
    ]

    def line(english, vietnamese, n, total=None):
        label = english if en else vietnamese
        value = f"{n:,}" if isinstance(n, int) else n
        if total is not None:
            value += f" / {total:,}"
        lines.append(f"{label:<34}{value:>24}")

    line("Source revision", "Mốc kiểm kê", data["revision"])
    line("Files inventoried", "Tệp kiểm kê", files["inventory"])
    line("Read / eligible", "Đã đọc / đủ điều kiện", files["read"], files["eligible"])
    if files["percent"] is not None:
        line("Reading progress", "Tiến độ đọc", f"{files['percent']:.2f}%")
    line("Modules read / found", "Mô-đun đã đọc / tìm thấy", files["modules_read"], files["modules"])
    line("Symbol references mapped", "Ký hiệu đã lập bản đồ", data["facts"].get("symbol", 0))
    for kind, english, vn in [
        ("screen", "Screens confirmed", "Màn hình đã xác minh"),
        ("feature", "Features confirmed", "Tính năng đã xác minh"),
        ("requirement", "Requirements confirmed", "Yêu cầu đã xác minh"),
    ]:
        row = data["progress"].get(kind, {})
        line(english, vn, row.get("verified", 0), row.get("total", 0))
    line("Test ideas", "Gợi ý kịch bản", data["ideas"])
    line("Passed / queued cases", "Ca đạt / đã xếp hàng", cases.get("PASS", 0), sum(cases.values()))
    for state in ("FAIL", "PARTIAL", "BLOCKED", "NOT_RUN", "UNVERIFIED"):
        if cases.get(state):
            line("  " + state, "  " + state, cases[state])
    line("Pending tool inputs", "Đầu vào công cụ còn chờ", data["tool_files"].get("PENDING", 0))
    line(
        "Open review items",
        "Việc còn phải đối chiếu",
        one(db, "SELECT count(*) FROM work WHERE id!='AUD-25' AND status NOT IN ('PASS','N/A')"),
    )
    lines.append("─" * 58)
    lines.append(
        "Saved checkpoint. Use validate and accept for the verdict."
        if en
        else "Đã lưu mốc. Dùng validate và accept để nghiệm thu."
    )
    return "\n".join(lines)
