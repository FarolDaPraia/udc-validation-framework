"""Shared fixtures: synthetic Serial2 sessions, so no real log is needed."""
import sqlite3

import pytest

EPOCH = '1970-01-01T00:00:00.000'


@pytest.fixture
def make_s2db(tmp_path):
    """Create a minimal .s2db file.

    rows: (pc_datetime, message) or (pc_datetime, message, utc_datetime);
    ids are assigned in row order, utc defaults to the epoch placeholder.
    """
    def make(rows, name='session.s2db'):
        path = tmp_path / name
        conn = sqlite3.connect(path)
        conn.execute(
            "CREATE TABLE LogEntry (id INTEGER PRIMARY KEY, pcDateTime DATETIME, targetDateTime DATETIME, "
            "channel INTEGER, logLevel VARCHAR, module VARCHAR, message VARCHAR, originalData BLOB, "
            "comment VARCHAR, utcDateTime DATETIME, lineNumber INTEGER)")
        conn.executemany(
            "INSERT INTO LogEntry (id, pcDateTime, targetDateTime, channel, logLevel, module, message, utcDateTime, lineNumber) "
            "VALUES (?, ?, ?, 0, 'INFO', 'UDC', ?, ?, 0)",
            [(i, row[0], EPOCH, row[1], row[2] if len(row) > 2 else EPOCH) for i, row in enumerate(rows, 1)])
        conn.commit()
        conn.close()
        return path
    return make
