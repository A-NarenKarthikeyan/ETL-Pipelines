import pytest

from pipeline.load import load


class FakeCursor:
    def __init__(self, fail=False):
        self.fail = fail
        self.executed = []        # (sql, params) for each execute call
        self.closed = False

    def execute(self, sql, params=None):
        if self.fail:
            raise RuntimeError("database down")
        self.executed.append((sql, params))

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, fail=False):
        self.cursor_obj = FakeCursor(fail)
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return self.cursor_obj

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def test_load_commits_once_and_flattens_values():
    conn = FakeConnection()
    rows = [(1, 10, "a", "u1"), (2, 10, "b", "u2")]

    load(rows, conn)

    sql, params = conn.cursor_obj.executed[0]
    assert params == [1, 10, "a", "u1", 2, 10, "b", "u2"]
    assert sql.count("%s") == 8            # 2 rows x 4 columns
    assert conn.commits == 1
    assert conn.rollbacks == 0
    assert conn.cursor_obj.closed


def test_load_keeps_last_row_for_duplicate_id():
    conn = FakeConnection()
    rows = [(1, 10, "first", "u"), (1, 10, "second", "u")]

    load(rows, conn)

    _, params = conn.cursor_obj.executed[0]
    assert params == [1, 10, "second", "u"]


def test_load_rolls_back_and_reraises_on_failure():
    conn = FakeConnection(fail=True)

    with pytest.raises(RuntimeError):
        load([(1, 10, "a", "u")], conn)

    assert conn.rollbacks == 1
    assert conn.commits == 0
    assert conn.cursor_obj.closed