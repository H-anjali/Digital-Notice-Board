"""Smoke checks for the PRD QA checklist. Run against a live server:

    .venv/bin/python scripts/smoke.py http://127.0.0.1:8010
"""
from __future__ import annotations

import io
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8010"
results: list[tuple[str, bool, str]] = []


def check(label: str, ok: bool, note: str = "") -> None:
    results.append((label, ok, note))


def login(email: str, name: str | None = None) -> httpx.Client:
    client = httpx.Client(base_url=BASE, timeout=20)
    res = client.post("/api/auth/dev-login", json={"email": email, "display_name": name})
    res.raise_for_status()
    client.headers["Authorization"] = f"Bearer {res.json()['access_token']}"
    client.user = res.json()["user"]  # type: ignore[attr-defined]
    return client


def main() -> None:
    student = login("22b81a0501@rgmcet.edu.in", "Test Student")
    faculty = login("ravi.kumar@rgmcet.edu.in", "Ravi Kumar")
    faculty2 = login("sita.rao@rgmcet.edu.in", "Sita Rao")
    hod = login("hodcseds@rgmcet.edu.in", "HOD")

    check("QA-01 student role assigned", student.user["role"] == "student", student.user["role"])
    check("QA-15 new faculty waits for approval", faculty.user["status"] == "pending")

    # QA-02: student cannot create
    r = student.post("/api/posts", json={"area": "announcements", "body": "hi"})
    check("QA-02 student cannot create", r.status_code == 403, str(r.status_code))

    # QA-15: pending faculty cannot post
    r = faculty.post("/api/posts", json={"area": "announcements", "body": "hi"})
    check("QA-15 pending faculty cannot post", r.status_code == 403, str(r.status_code))

    # QA-16: HOD approves
    fid = faculty.user["id"]
    r = hod.post(f"/api/admin/faculty/{fid}/approve")
    check("QA-16 HOD approves faculty", r.status_code == 200, r.text[:60])
    me = faculty.get("/api/auth/me").json()
    check("QA-16 faculty can post after approval", me["can_post"] is True)

    # QA-03 / QA-07: create posts in each area
    created = {}
    for area in ("attendance", "exam", "opportunities", "announcements"):
        r = faculty.post("/api/posts", json={"area": area, "body": f"{area} update"})
        created[area] = r.status_code == 201
        if r.status_code == 201:
            created[area + "_id"] = r.json()["id"]
    check("QA-03 faculty can publish in all areas", all(created[a] for a in created if "id" not in a))

    # QA-13: retry with the same idempotency key makes no duplicate
    key = {"Idempotency-Key": "smoke-key-1"}
    a = faculty.post("/api/posts", json={"area": "exam", "body": "retry test"}, headers=key)
    b = faculty.post("/api/posts", json={"area": "exam", "body": "retry test"}, headers=key)
    check("QA-13 retry does not duplicate", a.json()["id"] == b.json()["id"])

    # QA-08: student sees attendance post
    r = student.get("/api/posts?area=attendance")
    check("QA-08 student sees attendance", len(r.json()) >= 1)

    # QA-11: attachment allowed
    pdf = b"%PDF-1.4 test"
    r = faculty.post(
        f"/api/posts/{created['opportunities_id']}/attachments",
        files={"files": ("notice.pdf", io.BytesIO(pdf), "application/pdf")},
    )
    check("QA-11 PDF attachment accepted", r.status_code == 201, r.text[:80])
    att_id = r.json()["attachments"][0]["id"] if r.status_code == 201 else None

    # QA-12: too large
    big = b"%PDF-1.4" + b"0" * (10 * 1024 * 1024 + 10)
    r = faculty.post(
        f"/api/posts/{created['opportunities_id']}/attachments",
        files={"files": ("big.pdf", io.BytesIO(big), "application/pdf")},
    )
    check("QA-12 big file rejected", r.status_code == 413, str(r.status_code))

    # Bad type rejected
    r = faculty.post(
        f"/api/posts/{created['opportunities_id']}/attachments",
        files={"files": ("run.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    check("TRD executable rejected", r.status_code == 422, str(r.status_code))

    # Attachment download needs a session
    r = httpx.get(f"{BASE}/api/attachments/{att_id}")
    check("Attachment is private", r.status_code == 401, str(r.status_code))
    r = student.get(f"/api/attachments/{att_id}")
    check("Student can download attachment", r.status_code == 200, str(r.status_code))

    # QA-04 / QA-05: ownership
    r = faculty.patch(f"/api/posts/{created['exam_id']}", json={"body": "edited"})
    check("QA-04 owner edits own post", r.status_code == 200)
    r = faculty2.patch(f"/api/posts/{created['exam_id']}", json={"body": "hijack"})
    check("QA-05 other faculty cannot edit", r.status_code == 403, str(r.status_code))

    # QA-06: HOD edits a faculty post
    r = hod.patch(f"/api/posts/{created['exam_id']}", json={"body": "HOD edit"})
    check("QA-06 HOD edits faculty post", r.status_code == 200)

    # QA-09 / QA-10: notifications
    r = student.get("/api/notifications")
    check("QA-09 student got notifications", len(r.json()) >= 1, str(len(r.json())))
    check("QA-10 history is available", r.json()[0].get("post_id") is not None)

    # Edit does not notify again
    before = len(student.get("/api/notifications").json())
    faculty.patch(f"/api/posts/{created['attendance_id']}", json={"body": "attendance edit"})
    after = len(student.get("/api/notifications").json())
    check("Edit sends no new notification", before == after, f"{before}->{after}")

    # QA-19: soft delete
    r = faculty.delete(f"/api/posts/{created['attendance_id']}")
    check("QA-19 owner deletes post", r.status_code == 200)
    feed = student.get("/api/posts?area=attendance").json()
    check("QA-19 deleted post leaves feed", all(p["id"] != created["attendance_id"] for p in feed))

    # QA-17 / QA-18: expiry job
    sys.path.insert(0, ".")
    from datetime import timedelta, timezone

    from app.database import SessionLocal
    from app.jobs.expiry import run_expiry
    from app.models import Post, Attachment, utcnow

    with SessionLocal() as db:
        past = utcnow() - timedelta(days=1)
        for pid in (created["exam_id"], created["opportunities_id"]):
            post = db.get(Post, pid)
            post.expires_at = past
        att = db.get(Attachment, att_id)
        att.expires_at = past
        db.commit()
        summary = run_expiry(db)
        print("expiry run:", summary)

        exam = db.get(Post, created["exam_id"])
        opp = db.get(Post, created["opportunities_id"])
        check("QA-17 exam post removed at expiry", exam.status.value == "expired", exam.status.value)
        check("QA-18 opportunity post stays", opp.status.value == "published", opp.status.value)
        check("QA-18 file marked unavailable", db.get(Attachment, att_id).removed_at is not None)

    r = student.get(f"/api/attachments/{att_id}")
    check("Expired file not downloadable", r.status_code == 404, str(r.status_code))

    failed = [row for row in results if not row[1]]
    for label, ok, note in results:
        print(("PASS " if ok else "FAIL ") + label + (f"  [{note}]" if note else ""))
    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
