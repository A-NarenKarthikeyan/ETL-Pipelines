import pytest
import requests

from pipeline import extract as extract_module
from pipeline.extract import extract


class FakeResponse:
    """Stands in for requests.Response: just the parts extract() uses."""

    def __init__(self, status_code=200, json_data=None, headers=None):
        self.status_code = status_code
        self._json = [] if json_data is None else json_data
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._json


def install_fake(monkeypatch, outcomes):
    """Fake requests.get and time.sleep.

    outcomes: one item per expected call. A FakeResponse is returned,
    an exception is raised. Returns (calls, sleeps) so tests can inspect them.
    """
    queue = list(outcomes)
    calls = []
    sleeps = []

    def fake_get(url, params=None, timeout=None):
        calls.append(params)
        outcome = queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(extract_module.requests, "get", fake_get)
    monkeypatch.setattr(extract_module.time, "sleep", sleeps.append)
    return calls, sleeps


PAGE = [{"id": 1, "albumId": 1, "title": "t", "url": "u"}]


def test_normal_page_returns_data_without_retry(monkeypatch):
    calls, sleeps = install_fake(monkeypatch, [FakeResponse(200, PAGE)])

    assert extract(1) == PAGE
    assert len(calls) == 1
    assert sleeps == []


def test_503_is_retried_then_succeeds(monkeypatch):
    calls, sleeps = install_fake(
        monkeypatch, [FakeResponse(503), FakeResponse(200, PAGE)]
    )

    assert extract(1) == PAGE
    assert len(calls) == 2
    assert sleeps == [1]                 # first backoff delay


def test_429_waits_for_retry_after_header(monkeypatch):
    calls, sleeps = install_fake(
        monkeypatch,
        [FakeResponse(429, headers={"Retry-After": "7"}), FakeResponse(200, PAGE)],
    )

    assert extract(1) == PAGE
    assert sleeps == [7]                 # the server's number, not our backoff


def test_404_is_not_retried(monkeypatch):
    calls, sleeps = install_fake(monkeypatch, [FakeResponse(404)])

    with pytest.raises(requests.HTTPError):
        extract(1)

    assert len(calls) == 1
    assert sleeps == []


def test_timeout_retries_with_backoff_then_gives_up(monkeypatch):
    calls, sleeps = install_fake(monkeypatch, [requests.Timeout()] * 4)

    with pytest.raises(requests.Timeout):
        extract(1)

    assert len(calls) == 4
    assert sleeps == [1, 2, 4]