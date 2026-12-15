"""Normalized DLT evidence adapter, using pydlt for all binary decoding."""
from dataclasses import dataclass
from .parser import DLTParser


@dataclass(frozen=True)
class LogEvent:
    timestamp: str
    source: str
    module: str
    context: str
    message: str
    raw_reference: str
    payload_hex: str


class DLTEvidenceAdapter:
    provider = 'dlt'

    def __init__(self, file_path, *, encoding=None, reader_factory=None):
        self.parser = DLTParser(file_path, encoding=encoding, reader_factory=reader_factory)

    def iter_events(self, *, limit=None):
        for entry in self.parser.iter_events(limit=limit):
            yield LogEvent(entry.timestamp, entry.ecu, entry.application_id, entry.context_id,
                           entry.message, f'{entry.source}#record={entry.offset}', entry.raw_payload_hex)
