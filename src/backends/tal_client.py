"""Shared TAL REST transport. No UDC validation logic."""
import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


@dataclass
class TalResult:
    ok: bool
    status: str
    http_status: int | None = None
    data: object = None
    error: str | None = None


class TalClient:
    def __init__(self, base_url: str, timeout: float = 10, headers=None, opener=None):
        if not base_url.startswith(('http://', 'https://')):
            raise ValueError('TAL base URL must be HTTP(S)')
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.headers = {'Accept': 'application/json', **(headers or {})}
        self.opener = opener or urlopen

    def request(self, method: str, endpoint: str, *, params=None, body=None):
        if method not in ('GET', 'POST') or not endpoint.startswith('/') or '://' in endpoint:
            raise ValueError('Unsupported TAL method or endpoint')
        for key, value in (params or {}).items():
            endpoint = endpoint.replace('{' + key + '}', quote(str(value), safe=''))
        if '{' in endpoint or '}' in endpoint:
            raise ValueError('Unresolved TAL path parameter')
        payload = json.dumps(body).encode('utf-8') if body is not None else None
        headers = dict(self.headers)
        if payload is not None:
            headers['Content-Type'] = 'application/json'
        req = Request(self.base_url + endpoint, data=payload, headers=headers, method=method)
        try:
            with self.opener(req, timeout=self.timeout) as response:
                code = response.status
                raw = response.read()
            try:
                data = json.loads(raw) if raw else None
            except (ValueError, UnicodeDecodeError):
                data = raw.decode('utf-8', errors='replace')
            # The exact TAL application status contract must be confirmed on the bench.
            # Never treat explicit failure indicators as success.
            app = data.get('status') if isinstance(data, dict) else None
            failure = app is False or (isinstance(app, str) and app.lower() in
                     {'error', 'failed', 'failure', 'nok', 'not_ok'})
            ok = 200 <= code < 300 and not failure
            return TalResult(ok, 'success' if ok else 'failed', code, data,
                             'TAL application-level failure' if failure else None)
        except HTTPError as exc:
            return TalResult(False, 'http_error', exc.code, error=str(exc))
        except (URLError, TimeoutError, OSError) as exc:
            return TalResult(False, 'transport_error', error=str(exc))
