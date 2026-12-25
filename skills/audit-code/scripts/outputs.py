"""Render reproducible, self-contained local reports and check their contents."""

import csv
import hashlib
import html
import io
import json
import os
import tempfile
from collections import Counter
from pathlib import Path
from scan import clean

NAMES = """Kiểm kê|Nền tảng|Kiến trúc|Bản đồ mã|Điểm khởi chạy|Chất lượng mã|Mã trùng|Mã dư thừa|Phần chưa hoàn tất|Thành phần và giấy phép|Kiểm tra mã độc|Toàn vẹn tệp|Bảo vệ dữ liệu|Giao diện|Hiển thị|Điều hướng|Trải nghiệm|Tính năng|Hành vi thực tế|Tích hợp|Đối chiếu yêu cầu|Hiệu năng|Build và hồi quy|Nghiệm thu""".split(
    "|"
)
STATUS = "PASS FAIL PARTIAL BLOCKED NOT_RUN NOT_FOUND N/A UNVERIFIED".split()
COLS = {
    "checks": ["Mã", "Hạng mục", "Trạng thái", "Phạm vi và bằng chứng"],
    "findings": ["Mã", "Mức", "Vấn đề", "Bằng chứng", "Tác động", "Đề xuất"],
    "features": ["Tính năng", "Căn cứ", "Mã và kiểm thử", "Trạng thái", "Giới hạn"],
    "coverage": ["Phạm vi", "Tổng", "Đã kiểm", "Còn lại", "Cách đo"],
    "cleanup": [
        "Nhóm",
        "Đường dẫn",
        "Byte",
        "Sửa lần cuối (UTC)",
        "Lý do và điều kiện",
    ],
    "plan": ["Ưu tiên", "Phạm vi", "Cách làm", "Nghiệm thu và quay lại"],
    "tests": ["Phép kiểm", "Môi trường và lệnh", "Mã thoát", "Kết quả", "Phạm vi"],
}
LABEL = {
    "checks": "24 hạng mục",
    "findings": "Phát hiện",
    "features": "Ma trận tính năng",
    "coverage": "Độ bao phủ",
    "cleanup": "Đề xuất dọn dẹp",
    "plan": "Kế hoạch xử lý",
    "tests": "Bằng chứng",
}
FN = {
    "checks": "01_HANG_MUC",
    "findings": "02_PHAT_HIEN",
    "features": "03_TINH_NANG",
    "coverage": "04_DO_BAO_PHU",
    "cleanup": "06_DON_DEP",
    "plan": "05_KE_HOACH",
    "tests": "07_KIEM_TRA",
}
ASSETS = Path(__file__).resolve().parent.parent / "assets"


def template(state):
    a, b = state["choice"][:2]
    data = {
        "summary": "Chưa kết luận",
        "limits": "Chưa đánh giá",
        "next": "Đối chiếu bằng chứng",
        **{k: [] for k in COLS},
    }
    for i, n in enumerate(NAMES, 1):
        outside = (b == "2A" and i in (19, 22, 23)) or (b != "2C" and i == 21)
        data["checks"].append(
            [
                f"AUD-{i:02}",
                n,
                "NOT_RUN",
                "Ngoài mức đã chọn" if outside else "Chưa kiểm tra",
            ]
        )
    return data


def csvtext(rows):
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\n")
    for row in rows:
        w.writerow(
            [
                ("'" + str(x))
                if str(x).lstrip().startswith(("=", "+", "-", "@"))
                else x
                for x in row
            ]
        )
    return "\ufeff" + buf.getvalue()


def check(state, snap, r):
    for k in ("summary", "limits", "next"):
        if not isinstance(r[k], str) or not r[k].strip():
            raise ValueError("Thiếu " + k)
    for k, h in COLS.items():
        for row in r[k]:
            if (
                not isinstance(row, list)
                or len(row) != len(h)
                or any(type(x) not in (str, int) or not str(x).strip() for x in row)
            ):
                raise ValueError("Sai cột trong " + k)
    if len(r["checks"]) != 24:
        raise ValueError("Cần đủ 24 mục")
    for i, (code, name, status, detail) in enumerate(r["checks"], 1):
        if code != f"AUD-{i:02}" or name != NAMES[i - 1] or status not in STATUS:
            raise ValueError("Kiểm tra lại thứ tự, tên hoặc trạng thái")
        if status in ("PASS", "FAIL", "PARTIAL") and (
            len(detail) < 12 or detail in ("Chưa kiểm tra", "Ngoài mức đã chọn")
        ):
            raise ValueError("Thiếu bằng chứng " + code)
        if (
            state["choice"][1] == "2A"
            and i in (19, 22, 23)
            and status in ("PASS", "FAIL")
        ):
            raise ValueError("2A không nghiệm thu hành vi")
    if state["choice"][0] == "1A" and r["plan"]:
        raise ValueError("1A chỉ báo cáo")
    for f in r["features"]:
        if f[3] not in STATUS or (state["choice"][1] == "2A" and f[3] == "PASS"):
            raise ValueError("Kiểm tra trạng thái tính năng")
    for x in r["coverage"]:
        if not all(type(n) == int and n >= 0 for n in x[1:4]) or x[1] != x[2] + x[3]:
            raise ValueError("Sai số liệu độ bao phủ")
    for item in r["findings"]:
        if item[1] not in ("P0", "P1", "P2", "P3", "P4"):
            raise ValueError("Mức ưu tiên không hợp lệ")
    inventory = {f["path"]: f for f in snap["files"]}
    marked = set()
    for group, p, size, date, reason in r["cleanup"]:
        if (
            group not in ("DỌN", "LƯU TRỮ", "GIỮ", "XEM LẠI")
            or p not in inventory
            or p in marked
            or size != inventory[p]["size"]
            or date != inventory[p]["modified"]
        ):
            raise ValueError("Dòng dọn dẹp sai hoặc trùng")
        marked.add(p)
    for s in [r[k] for k in ("summary", "limits", "next")] + [
        x for k in COLS for row in r[k] for x in row
    ]:
        if clean(s) != str(s):
            raise ValueError("Có dữ liệu cần che trước khi xuất")


def table_html(headers, rows):
    h = "".join("<th>" + html.escape(x) + "</th>" for x in headers)
    body = []
    for row in rows:
        cells = []
        for value in row:
            style = (
                "good"
                if value == "PASS"
                else "bad"
                if value in ("FAIL", "P0", "P1")
                else "warn"
                if value in ("PARTIAL", "BLOCKED", "P2")
                else ""
            )
            cells.append(
                '<td class="' + style + '">' + html.escape(str(value)) + "</td>"
            )
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<div class="wide" tabindex="0"><table><thead><tr>'
        + h
        + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table></div>"
    )


def mdcell(x):
    return (
        html.escape(str(x))
        .replace("|", r"\|")
        .replace("\n", " ")
        .replace("[", r"\[")
        .replace(chr(96), r"\&#96;")
    )


def compile_report(state, snap, r):
    check(state, snap, r)
    name = Path(state["root"]).name
    info = " · ".join([state["started"], *state["choice"], state["snapshot"]])
    files = snap["files"]
    source = [f for f in files if f["code"]]
    measured = sum("sha256" in f for f in files)
    summary = [
        ("File kiểm kê", len(files)),
        ("Đã đọc tĩnh", measured),
        ("File mã nguồn", len(source)),
        ("Phát hiện", len(r["findings"])),
    ]
    cards = "".join(f"<div><b>{v:,}</b><span>{k}</span></div>" for k, v in summary)
    md = [
        "# " + mdcell(name),
        info,
        mdcell(r["summary"]),
        "**Giới hạn**  \n" + mdcell(r["limits"]),
        "**Tiếp theo**  \n" + mdcell(r["next"]),
    ]
    body = []
    nav = []
    results = {}
    for k in ["findings", "coverage", "cleanup", "plan", "features", "checks", "tests"]:
        rows = r[k]
        if k == "plan" and state["choice"][0] == "1A":
            continue
        if k == "cleanup":
            rows = sorted(
                rows,
                key=lambda v: (
                    ["DỌN", "LƯU TRỮ", "XEM LẠI", "GIỮ"].index(v[0]),
                    -v[2],
                    v[1],
                ),
            )
        results[FN[k] + ".csv"] = csvtext([COLS[k]] + rows)
        title = LABEL[k]
        nav.append(f'<a href="#{k}">{title}</a>')
        body.append(f'<section id="{k}"><h2>{title} <small>{len(rows)}</small></h2>')
        md.append("## " + title)
        if k == "cleanup" and rows:
            groups = Counter(row[0] for row in rows)
            sizes = Counter()
            for row in rows:
                sizes[row[0]] += row[2]
            line = " · ".join(
                f"{key} {groups[key]} file ({sizes[key]:,} B)"
                for key in ("DỌN", "LƯU TRỮ", "XEM LẠI", "GIỮ")
            )
            body.append(
                "<p>"
                + line
                + "</p><p>Kích thước logic. Chưa xóa hoặc di chuyển file.</p>"
            )
            md.append(line)
        if rows:
            maxrows = 40 if k == "cleanup" else 120
            if len(rows) > maxrows:
                body.append(
                    f'<p>Hiển thị {maxrows} dòng. <a href="{FN[k]}.csv">Xem đầy đủ trong CSV</a>.</p>'
                )
                md.append("Chi tiết đầy đủ trong " + FN[k] + ".csv")
            body.append(table_html(COLS[k], rows[:maxrows]))
            mr = [COLS[k], ["---"] * len(COLS[k])] + rows[:maxrows]
            md.append(
                "\n".join(
                    "| " + " | ".join(mdcell(c) for c in row) + " |" for row in mr
                )
            )
        else:
            body.append("<p>Chưa có mục được ghi nhận.</p>")
            md.append("Chưa có mục được ghi nhận.")
        body.append("</section>")
    from string import Template

    results["00_TONG_QUAN.html"] = Template(
        (ASSETS / "report.html").read_text(encoding="utf-8")
    ).substitute(
        body="".join(body),
        nav="".join(nav),
        cards=cards,
        name=html.escape(name),
        meta=html.escape(info),
        summary=html.escape(r["summary"]),
        limits=html.escape(r["limits"]),
        next=html.escape(r["next"]),
    )
    results["01_BAO_CAO_CHI_TIET.md"] = "\n\n".join(md) + "\n"
    keys = ["path", "size", "modified", "mode", "code", "method", "lines", "sha256"]
    results["08_KIEM_KE.csv"] = csvtext(
        [keys] + [[f.get(k, "") for k in keys] for f in files]
    )
    results["09_CAN_DOI_CHIEU.csv"] = csvtext(
        [["File", "Dòng", "Dấu hiệu"]] + snap["markers"] + snap["unconfirmed"]
    )
    results["10_BAN_DO.csv"] = csvtext(
        [["File", "Tên", "Dòng", "Độ dài"]]
        + [[k, *s] for k, v in snap["symbols"].items() for s in v["symbols"]]
    )
    results["11_TRUNG_NOI_DUNG.csv"] = csvtext(
        [["Nhóm", "File"]]
        + [[i, p] for i, g in enumerate(snap["duplicates"], 1) for p in g]
    )
    results["SHA256SUMS"] = "".join(
        hashlib.sha256(data.encode()).hexdigest() + "  " + n + "\n"
        for n, data in sorted(results.items())
    )
    return results


def render(run, state, snap, r):
    results = compile_report(state, snap, r)
    for name, content in results.items():
        out = run / name
        if out.is_symlink():
            raise ValueError("Không ghi qua symlink")
        with tempfile.NamedTemporaryFile(dir=run, delete=False) as f:
            f.write(content.encode("utf-8"))
        os.replace(f.name, out)
    print(run / "00_TONG_QUAN.html")


def validate(run, state, snap, r):
    results = compile_report(state, snap, r)
    for name, content in results.items():
        p = run / name
        if (
            p.is_symlink()
            or p.stat().st_nlink != 1
            or p.read_bytes() != content.encode("utf-8")
        ):
            raise ValueError("Kết quả không khớp " + name)
    print(
        json.dumps(
            {
                "verified_outputs": len(results),
                "checks": dict(Counter(x[2] for x in r["checks"])),
                "files": len(snap["files"]),
            }
        )
    )
