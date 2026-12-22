import json
from startup_hq.runtime_store import RuntimeStore


def test_queue_claim_finish_and_events(tmp_path):
    store = RuntimeStore(tmp_path)
    task_id = store.enqueue("build_spec", {"request": "Add a settings page"})
    task = store.claim()
    assert task["id"] == task_id
    assert task["kind"] == "build_spec"
    store.finish(task_id, "draft.json")
    assert store.tasks()[0]["status"] == "completed"
    assert any(e["event"] == "task_completed" for e in store.events())


def test_approval_review_is_explicit(tmp_path):
    store = RuntimeStore(tmp_path)
    approval_id = store.add_approval("outreach", "Review email", {"draft": "Hello"})
    assert store.approvals("pending")[0]["id"] == approval_id
    store.review_approval(approval_id, "rejected", "Needs factual verification")
    item = store.approvals()[0]
    assert item["status"] == "rejected"
    assert item["reviewer_note"] == "Needs factual verification"


def test_prospect_deduplication_and_metrics(tmp_path):
    store = RuntimeStore(tmp_path)
    store.add_prospect("Example Co", "https://example.com", "search", "Pain hypothesis")
    store.add_prospect("Example Co duplicate", "https://example.com", "search", "")
    assert len(store.prospects()) == 1
    store.add_metric("interviews", 3, "count", "manual")
    assert store.metrics()[0]["value"] == 3.0


def test_unsupported_task_rejected(tmp_path):
    store = RuntimeStore(tmp_path)
    try:
        store.enqueue("send_email", {})
    except ValueError:
        pass
    else:
        raise AssertionError("External send task must not be supported")


def test_autonomous_venture_cycle_can_be_queued(tmp_path):
    store = RuntimeStore(tmp_path)
    task_id = store.enqueue("venture_cycle", {
        "budget": 0, "product_category": "any", "decision_mode": "autonomous"
    })
    task = store.claim()
    assert task["id"] == task_id
    assert task["kind"] == "venture_cycle"
    assert json.loads(task["payload"])["budget"] == 0
