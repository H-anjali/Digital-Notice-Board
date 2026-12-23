"""Add sample department data to the database.

Run once from the backend folder:

    .venv/bin/python scripts/seed_data.py

The script is safe to run again: a post with the same title is skipped.
"""
from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

from dateutil.relativedelta import relativedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.models import AccountStatus, Area, Notification, Post, PostStatus, Role, User, utcnow

settings = get_settings()

USERS = [
    ("hodcseds@rgmcet.edu.in", "Dr. K. Srinivas Rao", Role.hod),
    ("ravi.kumar@rgmcet.edu.in", "Ravi Kumar", Role.faculty),
    ("sita.rao@rgmcet.edu.in", "Sita Rao", Role.faculty),
]

# (days ago, area, author email, title, body, link, pinned)
POSTS = [
    (
        1,
        Area.exam,
        "hodcseds@rgmcet.edu.in",
        "Mid-semester exam timetable released",
        "The mid-semester exam timetable for II, III and IV B.Tech CSE is now on the board. "
        "Exams start on 5 January 2027. Check your hall and seat number with your class "
        "advisor. Bring your college ID card to every exam.",
        None,
        True,
    ),
    (
        2,
        Area.attendance,
        "ravi.kumar@rgmcet.edu.in",
        "Minimum attendance for exam eligibility",
        "Keep at least 75% attendance in each subject to write the semester exam. "
        "Students below 65% will get a warning letter from the department. "
        "Condonation is allowed only for medical reasons with a doctor's certificate.",
        None,
        True,
    ),
    (
        3,
        Area.opportunities,
        "hodcseds@rgmcet.edu.in",
        "Infosys campus drive for 2027 batch",
        "Infosys will visit RGMCET on 10 January 2027 for the CSE 2027 batch. "
        "Eligibility: 60% in 10th, 12th and B.Tech, with no active backlogs. "
        "Register with your placement coordinator before 5 January 2027.",
        "https://www.infosys.com/careers/",
        True,
    ),
    (
        4,
        Area.announcements,
        "sita.rao@rgmcet.edu.in",
        "Workshop on Python and FastAPI",
        "A two-day hands-on workshop on Python and FastAPI will be held on 3 and 4 January 2027 "
        "in the CSE seminar hall. Bring your laptop. Limited seats: 60. "
        "Register at the department office.",
        None,
        False,
    ),
    (
        5,
        Area.exam,
        "sita.rao@rgmcet.edu.in",
        "Hall tickets open for download",
        "Hall tickets for the semester end exams are available in the student portal. "
        "Download and print your hall ticket. Clear all fee dues before you download.",
        None,
        False,
    ),
    (
        6,
        Area.opportunities,
        "ravi.kumar@rgmcet.edu.in",
        "Smart India Hackathon 2027 registration",
        "Registration for Smart India Hackathon 2027 is open. Teams of 6 students can submit "
        "their idea on the SIH portal. The department will hold a mock review on 8 January 2027.",
        "https://sih.gov.in",
        False,
    ),
    (
        7,
        Area.attendance,
        "hodcseds@rgmcet.edu.in",
        "Attendance for the week 16 to 21 December",
        "CSE-A: 92%, CSE-B: 88%, CSE-C: 85%. Students with attendance below 75% must meet "
        "their class advisor this week.",
        None,
        False,
    ),
    (
        8,
        Area.announcements,
        "hodcseds@rgmcet.edu.in",
        "New lab timings for III CSE",
        "From 2 January 2027, the AI and Data Science lab will stay open from 9:00 AM to 5:00 PM "
        "on weekdays. Lab access after 5:00 PM needs written permission from the lab in-charge.",
        None,
        False,
    ),
    (
        9,
        Area.exam,
        "ravi.kumar@rgmcet.edu.in",
        "Last date for exam fee payment",
        "The last date to pay the semester exam fee is 31 December 2026. "
        "Pay online through the college fee portal. Late payment needs HOD approval.",
        None,
        False,
    ),
    (
        10,
        Area.announcements,
        "sita.rao@rgmcet.edu.in",
        "Tech fest Codestorm 2027",
        "The CSE department tech fest Codestorm 2027 will be held on 20 and 21 February 2027. "
        "Events: coding contest, paper presentation, project expo and quiz. "
        "Contact your class representative to join the organizing team.",
        None,
        False,
    ),
]


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        now = utcnow()

        # Make sure the authors exist.
        for email, name, role in USERS:
            user = db.query(User).filter(User.email == email).first()
            if user is None:
                user = User(
                    external_id=email,
                    email=email,
                    display_name=name,
                    role=role,
                    status=AccountStatus.active,
                    email_verified=True,
                )
                db.add(user)
            else:
                if not user.display_name:
                    user.display_name = name
                if role == Role.faculty and user.status != AccountStatus.active:
                    user.status = AccountStatus.active
        db.commit()

        authors = {u.email: u for u in db.query(User).all()}
        students = db.query(User).filter(User.role == Role.student).all()

        added = 0
        for days_ago, area, email, title, body, link, pinned in POSTS:
            if db.query(Post).filter(Post.title == title).first() is not None:
                continue
            author = authors[email]
            created = now - timedelta(days=days_ago, hours=2)
            post = Post(
                area=area,
                title=title,
                body=body,
                link_url=link,
                author_id=author.id,
                status=PostStatus.published,
                pinned=pinned,
                pinned_at=created if pinned else None,
                created_at=created,
                updated_at=created,
                expires_at=created + relativedelta(months=settings.attachment_lifetime_months),
            )
            db.add(post)
            db.flush()

            label = area.value.replace("_", " ").title()
            message = f"New {label} post from {author.display_name or author.email}"
            for student in students:
                db.add(
                    Notification(
                        user_id=student.id,
                        post_id=post.id,
                        area=area,
                        message=message,
                        created_at=created,
                    )
                )
            added += 1

        db.commit()
        print(f"Seed done. Added {added} posts.")
        print("Pinned posts:")
        for post in db.query(Post).filter(Post.pinned.is_(True), Post.status == PostStatus.published):
            print(f"  - {post.title}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
