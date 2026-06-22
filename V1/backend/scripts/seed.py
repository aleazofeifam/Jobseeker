import uuid

from app.db.models import KanbanStage
from app.db.session import SessionLocal
from scripts.validate_slugs import seed_companies, validate_all

KANBAN_STAGES = [
    ("Saved", "saved", 0, False),
    ("Interested", "interested", 1, False),
    ("Applied", "applied", 2, False),
    ("Recruiter contacted", "recruiter-contacted", 3, False),
    ("Interviewing", "interviewing", 4, False),
    ("Take-home/Assessment", "take-home-assessment", 5, False),
    ("Offer", "offer", 6, False),
    ("Rejected", "rejected", 7, True),
    ("Not relevant", "not-relevant", 8, True),
    ("Archived", "archived", 9, True),
]


def seed_kanban(db) -> None:
    for name, slug, position, is_terminal in KANBAN_STAGES:
        if db.query(KanbanStage).filter(KanbanStage.slug == slug).first():
            continue
        db.add(KanbanStage(id=uuid.uuid4(), name=name, slug=slug, position=position, is_terminal=is_terminal))
    db.commit()


def main() -> None:
    db = SessionLocal()
    try:
        seed_kanban(db)
        added = seed_companies(db)
        print(f"Seeded {added} target companies")
        result = validate_all(db, limit=20)
        print(f"Validated sample: {result['validated']} ok, {result['failed']} failed")
    finally:
        db.close()


if __name__ == "__main__":
    main()
