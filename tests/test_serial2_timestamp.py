"""Serial2 parser must not report the 1970 epoch placeholder as a timestamp."""
import sqlite3

from src.serial2.parser import Serial2LogParser, valid_datetime


def _make_db(path):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE LogEntry (id INTEGER PRIMARY KEY, pcDateTime DATETIME, targetDateTime DATETIME, "
        "channel INTEGER, logLevel VARCHAR, module VARCHAR, message VARCHAR, originalData BLOB, "
        "comment VARCHAR, utcDateTime DATETIME, lineNumber INTEGER)")
    rows = [
        (1, '2026-11-17T16:44:46.519', '1970-01-01T00:49:37.927', 'udc order_request', '1970-01-01T00:00:00.000'),
        (2, '2026-11-17T16:45:39.294', '1970-01-01T00:50:30.775', 'udc order_response', '1970-01-01T01:00:00.000'),
        (3, '2026-11-17T16:46:00.000', '2026-11-17T15:46:00.000', 'udc synced', '2026-11-17T15:46:00.000'),
    ]
    conn.executemany(
        "INSERT INTO LogEntry (id, pcDateTime, targetDateTime, channel, logLevel, module, message, utcDateTime, lineNumber) "
        "VALUES (?, ?, ?, 0, 'INFO', 'UDC', ?, ?, 0)",
        [(i, pc, tgt, msg, utc) for i, pc, tgt, msg, utc in rows])
    conn.commit()
    conn.close()


def test_valid_datetime_rejects_epoch_placeholder():
    assert valid_datetime('1970-01-01T00:00:00.000') is None
    assert valid_datetime('1970-01-01T01:00:00.000') is None
    assert valid_datetime(0) is None
    assert valid_datetime(None) is None
    assert valid_datetime('2026-11-17T16:44:46.519') == '2026-11-17T16:44:46.519'


def test_filter_logs_falls_back_to_pc_time_and_keeps_reception_order(tmp_path):
    db = tmp_path / 'log.s2db'
    _make_db(str(db))
    parser = Serial2LogParser(str(db))
    try:
        entries = parser.filter_logs('*')
    finally:
        parser.conn.close()

    assert [e['id'] for e in entries] == [1, 2, 3]
    assert entries[0]['utc_datetime'] is None
    assert entries[0]['timestamp'] == '2026-11-17T16:44:46.519'
    assert entries[1]['timestamp'] == '2026-11-17T16:45:39.294'
    assert entries[2]['timestamp'] == '2026-11-17T15:46:00.000'
