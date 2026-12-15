"""Serial2 parser must not report the 1970 epoch placeholder as a timestamp."""
from src.serial2.parser import Serial2LogParser, valid_datetime


def test_valid_datetime_rejects_epoch_placeholder():
    assert valid_datetime('1970-01-01T00:00:00.000') is None
    assert valid_datetime('1970-01-01T01:00:00.000') is None
    assert valid_datetime(0) is None
    assert valid_datetime(None) is None
    assert valid_datetime('2026-11-17T16:44:46.519') == '2026-11-17T16:44:46.519'


def test_filter_logs_falls_back_to_pc_time_and_keeps_reception_order(make_s2db):
    db = make_s2db([
        ('2026-11-17T16:44:46.519', 'udc order_request'),
        ('2026-11-17T16:45:39.294', 'udc order_response', '1970-01-01T01:00:00.000'),
        ('2026-11-17T16:46:00.000', 'udc synced', '2026-11-17T15:46:00.000'),
    ])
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
