"""Source-linked test ideas. State, expected behavior and approval must come from supported requirements."""

from ledger import fingerprint, get, serial, setmeta, writer


def patterns(kind, key, stateful, platforms):
    if kind == "requirement":
        yield "contract", "Dựng ví dụ đạt và không đạt theo điều kiện đã duyệt"
    if kind == "screen":
        yield "render", "Mở màn hình ở kích thước được hỗ trợ và đối chiếu nội dung"
        yield "navigation", "Mở, quay lại, mở lại và đối chiếu trạng thái"
        yield "accessible", "Kiểm tra tên thao tác, thứ tự focus, kích thước và che khuất"
    if kind == "feature":
        yield "normal", "Thực hiện thao tác chính với dữ liệu giả hợp lệ"
        yield "cancel", "Hủy hoặc thoát trước khi xác nhận và kiểm tra dữ liệu"
        yield "boundary", "Đối chiếu giá trị nhỏ nhất, lớn nhất và lân cận nếu có quy tắc"
        yield "repeat", "Thao tác lặp, trạng thái trung gian và kết quả sau cùng"
    if stateful:
        yield "interruption", "Gián đoạn lưu, thử lại và kiểm tra kết quả"
        yield "restart", "Khởi động lại và đối chiếu trạng thái đã lưu"
        yield "consistency", "So sánh dữ liệu liên quan giữa các màn hình, bản ghi và luồng đọc"
        if "services" in platforms or "backend" in platforms:
            yield "offline", "Mất kết nối, phản hồi chậm và khôi phục bằng dịch vụ giả"
        if len({"android", "ios", "web", "macos", "windows"} & platforms) >= 2:
            yield "sync", "Đối chiếu hai máy khách thử riêng sau khi đồng bộ"


def draft(db, run):
    policy = get(db, "policy")
    if "10C" not in policy["choice"]:
        return
    platforms = set(get(db, "platforms", []))
    total = 0
    with writer(run / "ideas.ndjson") as stream:
        for kind, key in db.execute("""SELECT kind,id FROM work
                      WHERE kind IN ('screen','feature','requirement') ORDER BY kind,id"""):
            path = key.rsplit("#", 1)[0]
            stateful = (
                db.execute(
                    """SELECT 1 FROM facts WHERE path=? AND type IN ('flow','endpoint')
                    LIMIT 1""",
                    (path,),
                ).fetchone()
                is not None
            )
            for code, title in patterns(kind, key, stateful, platforms):
                item = dict(
                    id="I" + fingerprint([kind, key, code])[:22],
                    link=dict(kind=kind, id=key),
                    revision=get(db, "rev"),
                    category=code,
                    task=title,
                    expected=None,
                    status="UNVERIFIED",
                )
                stream.write(serial(item) + "\n")
                total += 1
    with db:
        setmeta(db, idea_count=total)
