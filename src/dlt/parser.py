"""Offline AUTOSAR DLT reader backed by the maintained pydlt library.

This module does not implement binary DLT framing or argument decoding.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


class DLTReadError(RuntimeError):
    """A DLT file could not be read or decoded."""


@dataclass(frozen=True)
class DLTEvent:
    timestamp: str
    ecu: str
    application_id: str
    context_id: str
    message: str
    raw_payload_hex: str
    verbose: bool
    message_type: str
    offset: int
    source: str
    storage_timestamp: str
    device_timestamp: int | None


def _field(obj, *names, default=None):
    if obj is None:
        return default
    for name in names:
        value = getattr(obj, name, None)
        if value is not None:
            return value
    return default


def _timestamp(header):
    if header is None:
        return ''
    seconds = _field(header, 'seconds', 'timestamp_seconds', default=None)
    micros = _field(header, 'microseconds', 'timestamp_microseconds', default=0)
    if seconds is None:
        return ''
    try:
        return datetime.fromtimestamp(int(seconds) + int(micros) / 1_000_000, tz=timezone.utc).isoformat()
    except (ValueError, OverflowError, TypeError):
        return ''


class DLTParser:
    def __init__(self, file_path, *, encoding=None, reader_factory=None):
        self.file_path = Path(file_path)
        self.encoding = encoding
        self._reader_factory = reader_factory

    def iter_events(self, *, limit=None):
        if limit is not None and limit < 0:
            raise ValueError('limit must be nonnegative')
        if limit == 0:
            return
        if self._reader_factory is None:
            try:
                from pydlt import DltFileReader
            except ImportError as exc:
                raise DLTReadError('pydlt is required. Install pydlt==0.3.5') from exc
            reader_factory = DltFileReader
        else:
            reader_factory = self._reader_factory
        try:
            with reader_factory(self.file_path, encoding=self.encoding) as reader:
                for index, msg in enumerate(reader):
                    if limit is not None and index >= limit:
                        break
                    storage = _field(msg, 'str_header', 'storage_header')
                    standard = _field(msg, 'std_header', 'standard_header')
                    extended = _field(msg, 'ext_header', 'extended_header')
                    payload = _field(msg, 'payload')
                    # str(payload) is pydlt's decoder for verbose arguments.
                    # For non-verbose messages it may be a message ID plus hex,
                    # not a human-readable application log line.
                    message = str(payload) if payload is not None else ''
                    try:
                        raw = payload.to_bytes(_field(standard, 'msb_first', default=False)) if payload is not None else b''
                    except (ValueError, TypeError, AttributeError):
                        raw = b''
                    timestamp = _timestamp(storage)
                    yield DLTEvent(
                        timestamp=timestamp,
                        ecu=str(_field(standard, 'ecu_id', default=_field(storage, 'ecu_id', default=''))),
                        application_id=str(_field(extended, 'application_id', 'apid', default='')),
                        context_id=str(_field(extended, 'context_id', 'ctid', default='')),
                        message=message,
                        raw_payload_hex=raw.hex(),
                        verbose=bool(_field(extended, 'verbose', 'verbose_mode', default=False)),
                        message_type=str(_field(extended, 'message_type', default='')),
                        offset=index,  # Record index, not byte offset.
                        source=str(self.file_path),
                        storage_timestamp=timestamp,
                        device_timestamp=_field(standard, 'timestamp'),
                    )
        except (OSError, ValueError, EOFError, UnicodeError) as exc:
            raise DLTReadError(f'Cannot decode DLT file {self.file_path}: {exc}') from exc
