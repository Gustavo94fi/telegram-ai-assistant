"""Memory persistence: history survives across calls, /reset clears it, cap holds."""

import db


def test_memory_persists_between_messages(tmp_path):
    path = str(tmp_path / "test.db")
    db.add_message(1, "user", "hello", path)
    db.add_message(1, "assistant", "hi there", path)

    history = db.get_history(1, path)

    assert history == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi there"},
    ]


def test_history_is_per_chat(tmp_path):
    path = str(tmp_path / "test.db")
    db.add_message(1, "user", "chat one", path)
    db.add_message(2, "user", "chat two", path)

    assert db.get_history(1, path) == [{"role": "user", "content": "chat one"}]
    assert db.get_history(2, path) == [{"role": "user", "content": "chat two"}]


def test_history_capped_at_max(tmp_path):
    path = str(tmp_path / "test.db")
    for i in range(db.MAX_HISTORY + 15):
        db.add_message(1, "user", f"msg {i}", path)

    history = db.get_history(1, path)

    assert len(history) == db.MAX_HISTORY
    # Oldest messages were dropped; the most recent ones remain in order.
    assert history[0]["content"] == "msg 15"
    assert history[-1]["content"] == f"msg {db.MAX_HISTORY + 14}"


def test_clear_history(tmp_path):
    path = str(tmp_path / "test.db")
    db.add_message(1, "user", "hello", path)
    db.add_message(2, "user", "other chat", path)

    removed = db.clear_history(1, path)

    assert removed == 1
    assert db.get_history(1, path) == []
    # Other chats are untouched.
    assert len(db.get_history(2, path)) == 1
