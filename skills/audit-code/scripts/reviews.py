"""Evidence entry, manual reviews and an independent completeness gate."""

from choices import GROUPS, RUNTIME_GROUPS
from ledger import event, get, one, setmeta, tally
from scan import clean

KINDS = (
    "check",
    "host",
    "screen",
    "feature",
    "finding",
    "plan",
    "cleanup",
    "requirement",
    "module",
    "manual-test",
)
RESOLVED = ("PASS", "N/A")
EVIDENCE_STATES = {"PASS", "FAIL", "PARTIAL", "BLOCKED", "UNVERIFIED", "N/A", "NOT_FOUND"}


def apply(db, item):
    p = get(db, "policy")
    v = p["choice"]
    if set(item) - {"kind", "id", "status", "evidence"}:
        raise ValueError("Chỉ dùng kind, id, status, evidence")
    kind, key, status, note = [item[k] for k in ("kind", "id", "status", "evidence")]
    if not all(
        isinstance(s, str) and clean(s) == s and s.strip() and not any(ord(c) < 32 for c in s)
        for s in (key, note)
    ):
        raise ValueError("Không đưa dữ liệu riêng hay nhật ký vào báo cáo")
    if kind not in KINDS or status not in EVIDENCE_STATES or len(note.strip()) < 12:
        raise ValueError("Cần loại, trạng thái và căn cứ cụ thể")
    row = db.execute("SELECT status,detail FROM work WHERE kind=? AND id=?", (kind, key)).fetchone()
    if kind in {"check", "host"} and not row:
        raise ValueError("Mã không có trong lượt kiểm tra này")
    if kind == "check":
        i = int(key.split("-")[1])
        if i == 25:
            raise ValueError("AUD-25 được tính từ bằng chứng")
        if i in {1, 2, 4, 8} and status == "N/A":
            raise ValueError("Hạng mục nền tảng cần đối chiếu")
        if (i in RUNTIME_GROUPS and "2A" in v or i == 16 and "5A" in v) and status in ("PASS", "FAIL"):
            raise ValueError("Không có quyền ghi kết quả thử hành vi")
        if (
            i == 16
            and "5B" in v
            and status == "PASS"
            and not (
                one(db, "SELECT count(*) FROM cases WHERE engine='web' AND state='PASS'")
                or one(db, "SELECT count(*) FROM work WHERE kind='manual-test' AND status='PASS'")
            )
        ):
            raise ValueError("Cần kết quả thử giao diện")
    if kind in {"feature", "manual-test"} and "2A" in v and status in {"PASS", "FAIL"}:
        raise ValueError("2A không xác nhận hành vi")
    if kind == "plan" and "1A" in v:
        raise ValueError("1A chỉ báo cáo")
    if (
        kind == "cleanup"
        and not db.execute("SELECT 1 FROM files WHERE path=? AND origin=''", (key,)).fetchone()
    ):
        raise ValueError("Tệp dọn ngoài phạm vi")
    if kind == "module" and not db.execute("SELECT 1 FROM files WHERE module=?", (key,)).fetchone():
        raise ValueError("Mô-đun không có trong kiểm kê")
    db.execute("REPLACE INTO work VALUES(?,?,?,?,?)", (kind, key, status, note, get(db, "rev")))
    event(db, kind, key, status, note)


def record(db, items):
    if not isinstance(items, list) or not items:
        raise ValueError("Cần danh sách bằng chứng")
    with db:
        for item in items:
            apply(db, item)
        setmeta(db, generation=get(db, "generation") + 1)
    return {"recorded": len(items)}


def evaluation(db):
    """A checksum only validates files. It cannot by itself certify an audit."""
    p = get(db, "policy")
    v = p["choice"]
    stats = tally(db)
    reasons = []
    if stats["phase"] != "review":
        reasons.append("Chưa xử lý xong hàng đợi tĩnh")
    if not stats["files"]["read"]:
        reasons.append("Chưa đọc được nội dung")
    if stats["file_status"].get("ERROR") or stats["omitted"].get("inaccessible"):
        reasons.append("Có tệp không đọc được")
    if stats["omitted"].get("nested"):
        reasons.append("Còn kho lồng nhau chưa được duyệt")
    if one(db, "SELECT count(*) FROM files WHERE kind='code' AND status='BINARY'"):
        reasons.append("Nguồn không đọc được theo UTF-8")
    if one(db, "SELECT count(*) FROM files WHERE analysis='parse-failed'"):
        reasons.append("Còn lỗi phân tích cú pháp")
    if one(db, "SELECT count(*) FROM jobs WHERE state NOT IN ('RAN','SUBMITTED')"):
        reasons.append("Còn công cụ chưa trả đủ kết quả")
    pending = one(
        db,
        """SELECT count(*) FROM work WHERE kind IN
         ('check','host','manual-test','feature','screen','requirement','finding','module','external')
         AND NOT (kind='check' AND id='AUD-25') AND status NOT IN ('PASS','N/A')""",
    )
    if pending:
        reasons.append(f"{pending} mục còn thiếu bằng chứng hoặc chưa đạt")
    if one(db, "SELECT count(*) FROM work WHERE kind='check'") != len(GROUPS):
        reasons.append("Chưa lập đủ bảng nghiệm thu")
    if one(db, "SELECT count(*) FROM cases WHERE state!='PASS'"):
        reasons.append("Còn bài thử chưa đạt")
    manual = one(db, "SELECT count(*) FROM work WHERE kind='manual-test' AND status='PASS'")
    if "2A" not in v:
        tested = one(
            db,
            "SELECT count(*) FROM cases WHERE state='PASS' AND engine NOT IN ('python-check','node-check')",
        )
        if (
            not tested
            and not manual
            and not one(db, "SELECT count(*) FROM work WHERE kind='external' AND status='PASS'")
        ):
            reasons.append("Chưa xác minh hành vi thực tế")
        if "5C" in v and not one(
            db, "SELECT count(*) FROM work WHERE kind='host' AND id='approved-device' AND status='PASS'"
        ):
            reasons.append("Chưa xác minh thiết bị được duyệt")
        if (
            "10C" in v
            and not manual
            and not one(
                db,
                """SELECT count(*) FROM cases WHERE state='PASS'
                AND (engine IN ('python','python-cli','state','javascript','sqlite')
                    OR (engine='web' AND EXISTS(SELECT 1 FROM json_each(cases.spec,'$.steps')
                    WHERE json_extract(value,'$.action') IN ('text','value','count','visible','hidden','route','enabled','disabled'))))""",
            )
        ):
            reasons.append("Thiếu ca thử mới")
    if stats["files"]["unread_eligible"]:
        reasons.append("Còn đầu vào đủ điều kiện chưa đọc xong")
    if "2C" in v and not one(
        db, "SELECT count(*) FROM work WHERE kind='requirement' AND status='PASS'"
    ):
        reasons.append("Chưa đối chiếu yêu cầu đã duyệt")
    if "9A" in v:
        reasons.append("Chỉ khảo sát mẫu")
    fail = one(db, "SELECT count(*) FROM cases WHERE state='FAIL'") + one(
        db, "SELECT count(*) FROM work WHERE status='FAIL'"
    )
    status = "FAIL" if fail else "PARTIAL" if reasons else "PASS"
    return {
        "status": status,
        "limits": reasons,
        "scope": "static" if "2A" in v else "runtime",
        "checks": stats,
    }


def review_rows(db):
    gate = evaluation(db)
    for k, label in enumerate(GROUPS, 1):
        key = f"AUD-{k:02}"
        row = db.execute(
            "SELECT status,detail FROM work WHERE kind='check' AND id=?", (key,)
        ).fetchone()
        status, note = row or ("NOT_RUN", "Chưa đánh giá")
        if k == 25:
            status = gate["status"]
            note = " · ".join(gate["limits"]) or "Đạt trong phạm vi và quyền đã chọn"
        yield key, label, status, note
