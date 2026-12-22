import json

import pytest

from pipeline import config
from pipeline import main as main_module


class FakeConn:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


def rec(i):
    return {"id": i, "albumId": 1, "title": "t", "url": "u"}


@pytest.fixture
def pipeline_env(monkeypatch, tmp_path):
    """Fake the API and database; keep checkpoint and rejected files in a temp folder."""
    env = {
        "conn": FakeConn(),
        "pages": {1: [rec(1), rec(2)], 2: [rec(3)]},   # page 3 is empty = the end
        "requested": [],
        "loaded": [],
        "load_calls": 0,
        "fail_on_call": None,
        "checkpoint": tmp_path / "checkpoint.json",
    }

    def fake_extract(page):
        env["requested"].append(page)
        return env["pages"].get(page, [])

    def fake_load(rows, conn):
        env["load_calls"] += 1
        if env["load_calls"] == env["fail_on_call"]:
            raise RuntimeError("database down")
        env["loaded"].append(rows)

    monkeypatch.setattr(config, "CHECKPOINT_FILE", env["checkpoint"])
    monkeypatch.setattr(config, "REJECTED_FILE", tmp_path / "rejected.jsonl")
    monkeypatch.setattr(main_module, "setup_logging", lambda: None)
    monkeypatch.setattr(main_module, "create_connections", lambda: env["conn"])
    monkeypatch.setattr(main_module, "extract", fake_extract)
    monkeypatch.setattr(main_module, "load", fake_load)
    return env


def test_full_run_loads_every_page_and_clears_checkpoint(pipeline_env):
    main_module.main()

    assert pipeline_env["requested"] == [1, 2, 3]
    assert [len(rows) for rows in pipeline_env["loaded"]] == [2, 1]
    assert not pipeline_env["checkpoint"].exists()
    assert pipeline_env["conn"].closed


def test_failure_keeps_checkpoint_and_exits_with_1(pipeline_env):
    pipeline_env["fail_on_call"] = 2          # page 2's load fails

    with pytest.raises(SystemExit) as exc:
        main_module.main()

    assert exc.value.code == 1
    assert json.loads(pipeline_env["checkpoint"].read_text()) == {"last_page": 1}
    assert pipeline_env["conn"].closed


def test_resume_starts_after_checkpoint(pipeline_env):
    pipeline_env["checkpoint"].write_text(json.dumps({"last_page": 1}))

    main_module.main()

    assert pipeline_env["requested"] == [2, 3]
    assert len(pipeline_env["loaded"]) == 1