from app.pipeline.crm.duplicate_apply_check import check_already_applied, reconcile_pipeline_after_dedup
from app.utils.fingerprint import compute_canonical_fingerprint


class FakeItem:
    def __init__(self, fp, snap=None, applied=True):
        self.id = fp
        self.canonical_fingerprint = fp
        self.applied_at = True if applied else None
        self.frozen_snapshot = snap or {}


class FakeQuery:
    def __init__(self, items, applied_only=False):
        self.items = items
        self.applied_only = applied_only

    def filter(self, *args, **kwargs):
        return FakeQuery(self.items, applied_only=True)

    def all(self):
        if self.applied_only:
            return [i for i in self.items if i.applied_at]
        return self.items


class FakeDB:
    def __init__(self, items):
        self.items = items
        self.committed = False

    def query(self, model):
        return FakeQuery(self.items)

    def commit(self):
        self.committed = True


def test_duplicate_apply_check():
    fp = compute_canonical_fingerprint("Anthropic", "Account Executive", "US", "SF")
    items = [
        FakeItem(
            "existing",
            {
                "company": "Anthropic",
                "title": "Account Executive",
                "source_urls": ["https://boards.greenhouse.io/anthropic/jobs/1"],
            },
        )
    ]
    db = FakeDB(items)
    already, existing, reason = check_already_applied(
        db,
        "Anthropic",
        "Account Executive",
        ["https://boards.greenhouse.io/anthropic/jobs/1"],
    )
    assert already is True
    assert reason in ("high_confidence_title_company_match", "source_url_overlap")


def test_reconcile_preserves_item_via_fingerprint():
    # A pipeline item keeps its identity when dedup reassigns its fingerprint.
    old_fp = "old-fingerprint"
    new_fp = "new-fingerprint"
    item = FakeItem(old_fp)
    db = FakeDB([item])
    updated = reconcile_pipeline_after_dedup(db, {old_fp: new_fp})
    assert updated == 1
    assert item.canonical_fingerprint == new_fp
    assert db.committed is True


def test_reconcile_noop_when_fingerprint_stable():
    fp = "stable"
    item = FakeItem(fp)
    db = FakeDB([item])
    updated = reconcile_pipeline_after_dedup(db, {fp: fp})
    assert updated == 0
    assert item.canonical_fingerprint == fp
