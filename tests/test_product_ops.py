import pytest

from startup_hq.product_ops import ProductOps


def test_product_pilot_feedback_backlog_and_release_gates(tmp_path):
    ops = ProductOps(tmp_path)
    product_id = ops.create_product(
        "Pilot CRM", "A small workflow tool",
        "https://github.com/example/pilot-crm", "https://preview.example.test"
    )

    invite_id = ops.add_invitation(
        product_id, "Example Clinic", "https://example.test",
        "Publicly listed clinic; workflow fit is unverified.",
        "Would you like to try the free pilot?"
    )
    assert ops.invitations()[0]["status"] == "pending"
    assert ops.review_invitation(invite_id, "approved_for_manual_send") == "approved_for_manual_send"
    assert ops.invitations()[0]["status"] == "approved_for_manual_send"

    feedback_id = ops.add_feedback(
        product_id, "The export button is hard to find.", "Pilot tester",
        source="founder-entered", rating=3
    )
    assert ops.feedback(product_id)[0]["rating"] == 3

    backlog_id = ops.add_backlog_item(
        product_id, "Improve export discoverability", "high", feedback_id
    )
    assert ops.backlog(product_id)[0]["id"] == backlog_id
    assert ops.backlog(product_id)[0]["status"] == "proposed"

    release_id = ops.request_release(
        product_id, "https://github.com/example/pilot-crm/commit/abc",
        "https://preview.example.test", "QA evidence attached separately."
    )
    assert ops.releases()[0]["status"] == "pending"
    assert ops.review_release(release_id, "approved_for_manual_deploy") == "approved_for_manual_deploy"
    assert ops.releases()[0]["status"] == "approved_for_manual_deploy"


def test_invalid_ratings_and_duplicate_reviews_are_rejected(tmp_path):
    ops = ProductOps(tmp_path)
    product_id = ops.create_product("Test product")
    with pytest.raises(ValueError):
        ops.add_feedback(product_id, "Bad rating", rating=6)

    invite_id = ops.add_invitation(product_id, "Prospect")
    ops.review_invitation(invite_id, "rejected")
    with pytest.raises(ValueError):
        ops.review_invitation(invite_id, "approved_for_manual_send")


def test_feedback_and_backlog_require_known_product(tmp_path):
    ops = ProductOps(tmp_path)
    with pytest.raises(ValueError):
        ops.add_feedback("missing", "Some feedback")
    with pytest.raises(ValueError):
        ops.add_backlog_item("missing", "A task")
