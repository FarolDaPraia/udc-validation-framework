"""Every match references its Serial2 entry; the evidence file is never modified."""
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest

from src.serial2.parser import Serial2LogParser

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_platform_test_case', ROOT / 'scripts' / 'run_platform_test_case.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TEST = json.loads((ROOT / 'config/test_cases/TC_80153350.json').read_text(encoding='utf-8'))
PLATFORM = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
REQUEST = PLATFORM['log_events']['order_request']
RESPONSE = PLATFORM['log_events']['order_response']


def test_matches_reference_their_entry(make_s2db):
    db = make_s2db([('2026-11-17T10:00:00.000', 'boot'),
                    ('2026-11-17T10:00:01.000', REQUEST),
                    ('2026-11-17T10:00:05.000', RESPONSE)], name='2026-11-17-10_00_00.s2db')
    r = runner.validate_manual_evidence(TEST, PLATFORM, db)
    assert r['test_result'] == 'PASS'
    assert [m['evidence'] for m in r['history'][0]['validation']['matches']] == [
        'serial2://2026-11-17-10_00_00.s2db/entry/2', 'serial2://2026-11-17-10_00_00.s2db/entry/3']


def test_missing_event_references_last_match(make_s2db):
    db = make_s2db([('2026-11-17T10:00:01.000', REQUEST)])
    r = runner.validate_manual_evidence(TEST, PLATFORM, db)
    assert r['failure']['code'] == 'ORDER_RESPONSE_MISSING'
    assert r['failure']['evidence'] == 'serial2://session.s2db/entry/1'


def test_timeout_references_late_entry(make_s2db):
    db = make_s2db([('2026-11-17T10:00:00.000', REQUEST), ('2026-11-17T10:05:00.000', RESPONSE)])
    r = runner.validate_manual_evidence(TEST, PLATFORM, db)
    assert r['failure']['code'] == 'ORDER_RESPONSE_TIMEOUT'
    assert r['failure']['evidence'] == 'serial2://session.s2db/entry/2'


def test_database_is_opened_read_only(make_s2db):
    parser = Serial2LogParser(str(make_s2db([('2026-11-17T10:00:00.000', REQUEST)])))
    with pytest.raises(sqlite3.OperationalError, match='readonly'):
        parser.conn.execute("DELETE FROM LogEntry")
    parser.conn.close()


def test_evidence_file_is_unchanged(make_s2db):
    db = make_s2db([('2026-11-17T10:00:00.000', REQUEST), ('2026-11-17T10:00:05.000', RESPONSE)])
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    runner.validate_manual_evidence(TEST, PLATFORM, db)
    assert hashlib.sha256(db.read_bytes()).hexdigest() == before


def test_path_with_spaces(tmp_path, make_s2db):
    # Real session folders contain spaces, e.g. "upload_1Gb_successful 2".
    folder = tmp_path / 'upload 1Gb successful 2'
    folder.mkdir()
    db = make_s2db([('2026-11-17T10:00:00.000', REQUEST)])
    target = db.rename(folder / db.name)
    assert len(Serial2LogParser(str(target)).filter_logs('*')) == 1
