"""
=====================================================================
Purpose: Unit tests for src/api_client.py (issue #3) - no network needed.
         The HTTP call is replaced by a fake server, so the tests check the
         client's own logic: auth header, key masking, paging, resume from
         cached pages, sort/timeout parameters, error handling, retry setup
         and throttling.
Input:   none (fake responses built in this file)
Output:  pytest results
Run:     pytest -v          (from the repo root)
=====================================================================
"""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))   # import src/api_client.py
import api_client
from api_client import DataGovClient

TOTAL = 2_350
ROWS = [{'_id': i + 1, 'month': '2017-01', 'resale_price': str(300_000 + i)} for i in range(TOTAL)]


class FakeResponse:
    """Minimal stand-in for requests.Response."""
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        pass
    def json(self):
        return self.payload


def make_fake_get(calls, server_cap=1_000, success=True):
    """Fake data.gov.sg: returns at most `server_cap` rows per call, records every call."""
    def fake_get(url, params=None, timeout=None):
        calls.append({'url': url, 'params': dict(params), 'timeout': timeout})
        if not success:
            return FakeResponse({'success': False, 'error': {'message': 'bad resource'}})
        limit = min(int(params['limit']), server_cap)
        offset = int(params['offset'])
        return FakeResponse({'success': True, 'result': {
            'resource_id': params['resource_id'],
            'fields': [{'type': 'int', 'id': '_id'}, {'type': 'text', 'id': 'month'}, {'type': 'text', 'id': 'resale_price'}],
            'records': ROWS[offset:offset + limit], 'total': TOTAL, 'limit': limit}})
    return fake_get


@pytest.fixture
def client(monkeypatch, tmp_path):
    """Client with a test key, no throttle delay, run from an empty folder (no real .env)."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('DATA_GOV_SG_API_KEY', raising=False)
    return DataGovClient(api_key='TEST-KEY', min_interval=0)


# ---------------- authentication ----------------
def test_key_sent_in_x_api_key_header(client):
    assert client.authenticated
    assert client.session.headers['x-api-key'] == 'TEST-KEY'


def test_key_is_masked_for_docs(client):
    assert client.headers_for_docs()['x-api-key'] == '***hidden***'
    assert 'TEST-KEY' not in str(client.headers_for_docs())


def test_key_read_from_env_file(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('DATA_GOV_SG_API_KEY', raising=False)
    (tmp_path / '.env').write_text('DATA_GOV_SG_API_KEY=FROM-DOTENV\n')
    c = DataGovClient(min_interval=0)
    assert c.session.headers['x-api-key'] == 'FROM-DOTENV'


def test_no_key_means_no_header(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('DATA_GOV_SG_API_KEY', raising=False)
    c = DataGovClient(min_interval=0)
    assert not c.authenticated
    assert 'x-api-key' not in c.session.headers


# ---------------- paging ----------------
def test_fetch_all_gets_every_row_once_even_if_server_caps_page_size(client, monkeypatch):
    calls = []
    monkeypatch.setattr(client.session, 'get', make_fake_get(calls, server_cap=1_000))
    records = client.fetch_all('d_test', page_size=10_000, verbose=False)
    assert len(records) == TOTAL
    assert len({r['_id'] for r in records}) == TOTAL               # no overlap, no gaps
    assert [c['params']['offset'] for c in calls] == [0, 1_000, 2_000]   # moves by rows actually returned


def test_sort_and_timeout_are_sent(client, monkeypatch):
    calls = []
    monkeypatch.setattr(client.session, 'get', make_fake_get(calls))
    client.fetch_all('d_test', page_size=1_000, max_pages=1, verbose=False)
    assert calls[0]['params']['sort'] == '_id asc'                   # stable order between pages
    assert calls[0]['timeout'] == client.timeout


# ---------------- resume from cached raw pages ----------------
def test_resume_reads_saved_pages_without_calling_api(client, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(client.session, 'get', make_fake_get(calls))
    raw = tmp_path / 'pages'
    first = client.fetch_all('d_test', page_size=1_000, raw_dir=raw, verbose=False)
    n_calls = len(calls)
    assert len(list(raw.glob('*.json'))) == 3                       # every raw page saved
    second = client.fetch_all('d_test', page_size=1_000, raw_dir=raw, verbose=False)
    assert len(calls) == n_calls                                    # no new API calls
    assert second == first


def test_resume_only_fetches_missing_pages(client, monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(client.session, 'get', make_fake_get(calls))
    raw = tmp_path / 'pages'
    client.fetch_all('d_test', page_size=1_000, raw_dir=raw, verbose=False)
    last_page = sorted(raw.glob('*.json'))[-1]
    last_page.unlink()                                               # simulate an interrupted run
    calls.clear()
    records = client.fetch_all('d_test', page_size=1_000, raw_dir=raw, verbose=False)
    assert len(calls) == 1 and len(records) == TOTAL


# ---------------- errors and retries ----------------
def test_success_false_raises(client, monkeypatch):
    monkeypatch.setattr(client.session, 'get', make_fake_get([], success=False))
    with pytest.raises(RuntimeError):
        client.get_page('d_bad')


def test_retry_configured_for_rate_limit_and_server_errors(client):
    retry = client.session.get_adapter('https://data.gov.sg').max_retries
    assert retry.total == 5
    assert {429, 500, 502, 503, 504} <= set(retry.status_forcelist)
    assert retry.respect_retry_after_header
    assert retry.backoff_factor == 2


def test_schema_returns_fields_and_total(client, monkeypatch):
    monkeypatch.setattr(client.session, 'get', make_fake_get([]))
    fields, total = client.schema('d_test')
    assert list(fields['id']) == ['_id', 'month', 'resale_price']
    assert total == TOTAL


# ---------------- throttling ----------------
def test_throttle_spaces_calls(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    c = DataGovClient(api_key='K', min_interval=0.2)
    monkeypatch.setattr(c.session, 'get', make_fake_get([]))
    start = time.time()
    for _ in range(3):
        c.get_page('d_test', limit=1)
    assert time.time() - start >= 0.38                              # 2 waits of ~0.2 s between 3 calls
