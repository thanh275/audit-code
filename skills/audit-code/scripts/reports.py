"""Streaming CSVs and a bounded, accessible local dashboard."""

import csv
import html
from datetime import datetime
from pathlib import Path
from string import Template

from choices import TABLE, VERSION
from dispatch import summary
from inventory import drift
from ledger import digest, get, put, setmeta, writer
from reviews import evaluation, review_rows
from scan import clean

HTML = "00_TONG_QUAN.html"
MD = "01_BAO_CAO_CHI_TIET.md"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
STATUS = {
    "PASS",
    "FAIL",
    "PARTIAL",
    "BLOCKED",
    "N/A",
    "PENDING",
    "RAN",
    "SUBMITTED",
    "NOT_RUN",
    "UNVERIFIED",
    "NOT_FOUND",
    "READ",
    "ERROR",
}
TABLES = [
    ("02_HANG_MUC", "25 hạng mục", "Mã|Hạng mục|Kết quả|Căn cứ", None),
    (
        "03_KIEM_KE",
        "Kiểm kê từng tệp",
        "Tệp|Loại|Module|Byte|Đã sửa UTC|Trạng thái|Lý do|Dòng|Cách đọc|SHA-256|Git blob",
        "SELECT path,kind,module,size,modified,status,reason,lines,analysis,digest,origin FROM files ORDER BY path",
    ),
    (
        "04_DO_BAO_PHU",
        "Độ phủ mô-đun",
        "Mô-đun|Kiểm kê|Đủ điều kiện|Đã đọc|Có ký hiệu|Có ca thử trực tiếp",
        """SELECT module,count(*),sum(eligible),sum(status='READ'),sum(EXISTS(
       SELECT 1 FROM facts WHERE facts.path=f.path AND type='symbol')),
       sum(EXISTS(SELECT 1 FROM cases WHERE target=f.path AND state IN ('PASS','FAIL')))
       FROM files f GROUP BY module ORDER BY module""",
    ),
    (
        "05_BAN_DO",
        "Bản đồ mã",
        "Tệp|Dòng|Loại|Dữ kiện",
        "SELECT path,line,type,value FROM facts ORDER BY path,type,line,value",
    ),
    (
        "06_THAY_DOI",
        "Lịch sử mã",
        "Mốc|Tệp|Thay đổi|Hash cũ|Hash mới",
        "SELECT rev,path,change,oldhash,newhash FROM changes ORDER BY rev,path",
    ),
    ("07_KHO", "Kho Git", "Phạm vi|HEAD|Ghi chú", "SELECT path,head,detail FROM repo ORDER BY path"),
    ("08_GIT", "Thay đổi Git", "Tệp|Trạng thái", "SELECT path,status FROM versions ORDER BY path"),
    (
        "09_CONG_CU",
        "Độ phủ công cụ",
        "Công cụ|Ngôn ngữ|Kết quả|Số đầu vào",
        "SELECT tool,lang,state,count(*) FROM jobs GROUP BY tool,lang,state ORDER BY tool,lang,state",
    ),
    (
        "10_LO",
        "Kết quả từng lô",
        "Lô|Mốc|Công cụ|Nhóm|Đầu vào|Trạng thái|Mã thoát|Kết quả|Giây|UTC",
        "SELECT * FROM batches ORDER BY id",
    ),
    (
        "11_TEP_CONG_CU",
        "Đối chiếu công cụ theo tệp",
        "Công cụ|Tệp|Trạng thái|Lô|Chi tiết",
        "SELECT tool,path,state,batch,detail FROM jobs ORDER BY tool,path",
    ),
    (
        "12_THU_NGHIEM",
        "Kịch bản kiểm thử",
        "Mã|Nhóm|Tệp|Bộ chạy|Kết quả|Chi tiết|Mốc|Giây|Căn cứ|Số bước|Liên kết đã duyệt",
        """SELECT id,category,target,engine,state,note,rev,seconds,json_extract(spec,'$.basis'),
      coalesce(json_array_length(spec,'$.steps'),1),
      (SELECT group_concat(kind||' '||item,' · ') FROM coverage WHERE id=c.id)
      FROM cases c ORDER BY state='FAIL' DESC,state='BLOCKED' DESC,id""",
    ),
    (
        "13_DOI_CHIEU",
        "Đối chiếu và việc còn lại",
        "Loại|Mã|Trạng thái|Căn cứ|Mốc",
        "SELECT kind,id,status,detail,rev FROM work WHERE kind!='check' ORDER BY status='FAIL' DESC,kind,id",
    ),
    (
        "14_TRUNG",
        "Ứng viên trùng nội dung",
        "Tệp|SHA-256|Số bản",
        """SELECT f.path,f.digest,d.c FROM files f JOIN
         (SELECT digest,count(*) c FROM files WHERE status='READ' AND size>0 GROUP BY digest HAVING count(*)>1) d
         ON f.digest=d.digest ORDER BY f.path""",
    ),
    (
        "15_NHAT_KY",
        "Lịch sử bằng chứng",
        "Số|Mốc|UTC|Loại|Mục|Kết quả|Căn cứ",
        "SELECT * FROM history ORDER BY id",
    ),
    (
        "16_TINH_NANG",
        "Tính năng và màn hình",
        "Loại|Vị trí hoặc mã|Trạng thái|Căn cứ",
        """SELECT kind,id,status,detail FROM work WHERE kind IN ('feature','screen','requirement') ORDER BY kind,id""",
    ),
    (
        "17_DON_DEP",
        "Phân loại tệp",
        "Tệp|Byte|Ngày sửa|Nguồn|Kết luận",
        """SELECT f.path,f.size,f.modified,coalesce(a.value,'manual'),coalesce(w.detail,'Xem lại, chưa cho phép xóa')
    FROM files f LEFT JOIN facts a ON a.path=f.path AND a.type='cleanup'
    LEFT JOIN work w ON w.kind='cleanup' AND w.id=f.path WHERE a.path IS NOT NULL OR w.id IS NOT NULL ORDER BY f.path""",
    ),
    (
        "18_PHAT_HIEN",
        "Phát hiện và kế hoạch",
        "Loại|Mã|Trạng thái|Căn cứ",
        "SELECT kind,id,status,detail FROM work WHERE kind IN ('finding','plan') ORDER BY kind,id",
    ),
    (
        "19_DAU_HIEU",
        "Dấu hiệu cần đối chiếu",
        "Tệp|Dòng|Loại|Dữ kiện",
        """SELECT path,line,type,value FROM facts WHERE type IN ('masked','marker','segmented','unreferenced-candidate')
     OR (type='link' AND NOT EXISTS(SELECT 1 FROM files WHERE files.path=facts.value
       OR (files.path>=facts.value||'/' AND files.path<facts.value||'0')))
     ORDER BY path,line""",
    ),
    (
        "20_PHU_THUOC",
        "Khai báo và vị trí gọi",
        "Tệp|Dòng|Loại|Đối tượng|Đích cục bộ|Cách ghép",
        """SELECT f.path,f.line,f.type,f.value,e.target,e.confidence FROM facts f LEFT JOIN edges e
       ON (e.path,e.line,e.kind,e.label)=(f.path,f.line,f.type,f.value)
       WHERE type IN ('import','package','flow','call','manifest','endpoint','link') ORDER BY f.path,f.line""",
    ),
    (
        "21_BO_QUA",
        "Phạm vi loại trừ",
        "Lý do|Số mục ở ranh giới",
        "SELECT reason,n FROM omissions ORDER BY reason",
    ),
]
VIEWS = ("18", "12", "09", "02", "13", "04", "19", "17")


def quote(x):
    return html.escape(str(x), quote=True)


def badge(status):
    return '<span class="state ' + quote(status) + '">' + quote(status) + "</span>"


def safe(x):
    s = "" if x is None else clean(x)
    return "'" + s if s.lstrip().startswith(("=", "-", "+", "@")) else s


def markdown(s):
    return quote(s).replace("|", r"\|").replace("[", r"\[").replace(chr(96), "&#96;").replace("\n", " ")


def card(label, n, total, description):
    num = f"{n:,}"
    if total is None:
        line = ""
    else:
        line = f'<progress aria-label="{quote(label)}" max="{max(total, 1)}" value="{n}"></progress>'
        num += f" <small>/ {total:,}</small>"
    return f'<div class="metric"><span>{quote(label)}</span><strong>{num}</strong>{line}<small>{quote(description)}</small></div>'


def overview(report):
    g = report["gate"]
    stats = g["checks"]
    f = stats["files"]
    t = stats["cases"]
    actual = sum(t.get(k, 0) for k in ("PASS", "FAIL", "PARTIAL"))
    modules = report["modules"]
    progress = report["progress"]
    metrics = card("Tệp đã đọc", f["read"], f["eligible"], f"{f['inventory']:,} tệp kiểm kê")
    metrics += card("Mô-đun", modules[0], modules[1], "đã đọc đủ đầu vào")
    metrics += card(
        "Kịch bản đã chạy",
        actual,
        sum(t.values()),
        f"{t.get('PASS', 0)} đạt · {t.get('FAIL', 0)} lỗi · {t.get('BLOCKED', 0)} bị chặn",
    )
    metrics += card("Ký hiệu", stats["facts"].get("symbol", 0), None, "khai báo đã lập bản đồ")
    label = "Đọc tĩnh" if g["scope"] == "static" else "Có yêu cầu kiểm thử hành vi"
    stamp = datetime.strptime(report["started"], "%Y%m%dT%H%M%S.%fZ")
    detail = f"{label} · {report['preset']} · Mốc {stats['revision']} · {stamp:%d/%m/%Y %H:%M} UTC"
    notes = list(g["limits"]) or [
        "Đủ bằng chứng trong phạm vi đã chọn. Không suy rộng ra ngoài phạm vi."
    ]
    if g["scope"] == "static":
        notes.append("Không chạy ứng dụng. Chưa xác nhận hành vi.")
    notes.append("RAN có kết quả theo tệp. SUBMITTED chỉ xác nhận có phản hồi chung cho lô.")
    notes.append(
        "Phân tích theo lô có thể thiếu quan hệ xuyên lô. Ký hiệu, liên kết và tính năng tự tìm cần đối chiếu."
    )
    notes.append("Các mục loại trừ đếm tại ranh giới thư mục. Tệp ngoài phạm vi không thuộc mẫu số.")
    intro = "<ul>" + "".join("<li>" + quote(line) + "</li>" for line in notes) + "</ul>"
    if stats["ideas"]:
        intro += f"<p>{stats['ideas']:,} gợi ý từ mã và yêu cầu. Xem ideas.ndjson để đặt kỳ vọng trước khi thử.</p>"
    intro += '<div class="checks">'
    for key, (ok, n) in progress.items():
        confirmed = f"{ok:,} / {n:,} đã xác nhận" if n else "Chưa ghi nhận"
        intro += f"<p>{quote(key)}<strong>{confirmed}</strong></p>"
    intro += "</div>"
    next_action = (
        "Tiếp tục từ mốc đã lưu bằng resume."
        if stats["phase"] != "review"
        else "Xem các ca lỗi và căn cứ trong bảng kịch bản trước khi sửa."
        if t.get("FAIL")
        else "Đối chiếu các đầu vào bị chặn trong 11_TEP_CONG_CU.csv."
        if stats["tool_files"].get("BLOCKED")
        else "Dùng pending để xem từng việc chưa đủ căn cứ."
        if g["status"] != "PASS"
        else "Chạy validate và accept để đối chiếu nguồn với hồ sơ này."
    )
    intro += f'<p class="next"><b>Tiếp theo</b> {quote(next_action)}</p>'
    chosen = [
        f"{code} · {t[0]} — {t[ord(code[-1]) - 64]}"
        for code, t in zip(report["choice"], TABLE, strict=True)
    ]
    chosen.append("Nền tảng · " + (", ".join(report["platforms"]) or "Chưa xác định"))
    reasons = {
        "outside": "ngoài phạm vi",
        "private": "dữ liệu riêng",
        "system": "hệ thống",
        "excluded": "được loại trừ",
        "dependency": "phụ thuộc",
        "nested": "kho lồng",
        "symlink": "liên kết",
        "mount": "ổ khác",
        "special": "tệp đặc biệt",
        "inaccessible": "không truy cập được",
        "invalid-path": "đường dẫn không phù hợp",
        "git-excluded": "bỏ qua trong Git",
    }
    excluded = ", ".join(
        f"{n:,} {reasons.get(reason, reason)}" for reason, n in stats["omitted"].items()
    )
    chosen.append("Bỏ qua · " + (excluded or "Không ghi nhận"))
    scope = "<ul>" + "".join("<li>" + quote(s) + "</li>" for s in chosen) + "</ul>"
    md = [
        "# " + markdown(report["name"]),
        detail,
        "**" + g["status"] + "**",
        *("- " + markdown(s) for s in notes),
        "**Tiếp theo** " + markdown(next_action),
        *("- " + markdown(k) + f" · {a} / {n}" for k, (a, n) in progress.items()),
        "## Phạm vi",
        *("- " + markdown(s) for s in chosen),
    ]
    return dict(
        metrics=metrics, metadata=quote(detail), conclusion=intro, scope=scope, badge=badge(g["status"])
    ), md


def snapshot(db):
    def progress(kind):
        return list(
            db.execute(
                """SELECT coalesce(sum(status='PASS'),0),count(*) FROM work
                  WHERE kind=? AND status!='N/A'""",
                (kind,),
            ).fetchone()
        )

    return dict(
        name=Path(get(db, "root")).name,
        version=VERSION,
        started=get(db, "started"),
        choice=get(db, "policy")["choice"],
        preset=get(db, "policy").get("preset", "CUSTOM"),
        generation=get(db, "generation"),
        platforms=get(db, "platforms", []),
        gate=evaluation(db),
        tools=summary(db),
        progress={
            label: progress(k)
            for label, k in (
                ("Màn hình", "screen"),
                ("Tính năng", "feature"),
                ("Yêu cầu", "requirement"),
                ("Công việc của AI", "host"),
            )
        },
        modules=list(
            db.execute("""SELECT coalesce(sum(n>0 AND n=m),0),count(*) FROM (
                    SELECT sum(eligible) n,sum(status='READ') m FROM files GROUP BY module)""").fetchone()
        ),
    )


def render(db, run):
    report = snapshot(db)
    context, md = overview(report)
    files, sections, links, nav = [], {}, [], []
    # Preview depth only. All three handoff styles keep the complete machine-readable evidence.
    depth = report["choice"][7]
    preview_limit = {"8A": 6, "8B": 30, "8C": 60}[depth]
    views = (
        ("18", "12", "02")
        if depth == "8A"
        else VIEWS
        if depth == "8B"
        else (*VIEWS, "16", "10", "20", "21")
    )
    for stem, title, header, sql in TABLES:
        number = stem[:2]
        name = stem + ".csv"
        files.append(name)
        columns = header.split("|")
        preview = []
        n = 0
        with writer(run / name) as f:
            f.write("\ufeff")
            out = csv.writer(f, lineterminator="\n")
            out.writerow(columns)
            for row in review_rows(db) if sql is None else db.execute(sql):
                line = [safe(x) for x in row]
                if len(line) != len(columns):
                    raise ValueError("Sai số cột ở " + stem)
                out.writerow(line)
                n += 1
                if number in views and n <= preview_limit:
                    preview.append(line)
        link = f'<a href="{name}">{quote(title)} · {n:,}</a>'
        links.append(link)
        if number not in views:
            continue
        rows = []
        md.extend(["", "## " + title, f"[{n} dòng]({name})", ""])
        if preview:
            md.extend(
                ["| " + " | ".join(columns) + " |", "| " + " | ".join(["---"] * len(columns)) + " |"]
            )
        for line in preview:
            rows.append(
                "<tr>"
                + "".join("<td>" + (badge(x) if x in STATUS else quote(x)) + "</td>" for x in line)
                + "</tr>"
            )
            md.append("| " + " | ".join(markdown(x) for x in line) + " |")
        table = (
            (
                '<div tabindex="0" class="scroll"><table><thead><tr>'
                + "".join('<th scope="col">' + quote(c) + "</th>" for c in columns)
                + "</tr></thead><tbody>"
                + "".join(rows)
                + "</tbody></table></div>"
            )
            if rows
            else "<p>Chưa ghi nhận.</p>"
        )
        extra = (
            f'<p class="hint">Hiển thị {len(preview)} dòng đầu. {link}</p>' if n > len(preview) else ""
        )
        sections[number] = (
            title,
            f'<section id="sec{number}"><h2>{title} <small>· {n:,}</small></h2>{extra}{table}</section>',
        )
    blocks = []
    for number in views:
        title, block = sections[number]
        nav.append(f'<a href="#sec{number}">{title}</a>')
        blocks.append(block)
    md.extend(["## Đầu ra đầy đủ", *(f"- [{title}]({stem}.csv)" for stem, title, *_ in TABLES)])
    template = Template((ASSETS / "v3.html").read_text(encoding="utf-8"))
    with writer(run / HTML) as f:
        f.write(
            template.substitute(
                name=quote(report["name"]),
                version=VERSION,
                navigation="".join(nav),
                links="".join(links),
                sections="".join(blocks),
                **context,
            )
        )
    with writer(run / MD) as f:
        f.write("\n".join(md) + "\n")
    put(run / "summary.json", report)
    files.extend([HTML, MD, "summary.json"])
    hashes = {name: digest(run / name) for name in files}
    with writer(run / "SHA256SUMS") as f:
        for name, h in sorted(hashes.items()):
            f.write(f"{h}  {name}\n")
    hashes["SHA256SUMS"] = digest(run / "SHA256SUMS")
    with db:
        db.execute("DELETE FROM assets")
        db.executemany("INSERT INTO assets VALUES(?,?)", hashes.items())
        setmeta(db, rendered=get(db, "generation"))
    return run / HTML


def validate(db, run, strict=False):
    if get(db, "rendered") != get(db, "generation") or get(db, "phase") != "review":
        raise ValueError("Hồ sơ thiếu hoặc đã thay đổi. Hoàn tất hàng đợi và render lại")
    expected = {stem + ".csv" for stem, *_ in TABLES} | {HTML, MD, "summary.json", "SHA256SUMS"}
    assets = dict(db.execute("SELECT name,digest FROM assets"))
    if set(assets) != expected or any(digest(run / n) != h for n, h in assets.items()):
        raise ValueError("Báo cáo khác bản đã xuất")
    if drift(db):
        raise ValueError("Đầu vào đã thay đổi sau kiểm kê")
    g = evaluation(db)
    from ledger import read

    if read(run / "summary.json") != snapshot(db):
        raise ValueError("Kết luận hoặc thống kê đã thay đổi. Cần xuất lại báo cáo")
    return dict(
        verified_outputs=len(assets),
        audit=g["status"],
        limits=g["limits"],
        scope=g["scope"],
        accepted=(g["status"] == "PASS" if strict else None),
    )
