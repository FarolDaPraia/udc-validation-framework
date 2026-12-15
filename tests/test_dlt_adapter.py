import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from src.dlt.parser import DLTParser
from src.dlt.adapter import DLTEvidenceAdapter

class FakePayload:
    def __str__(self): return 'Order Request'
    def to_bytes(self, msb_first=False): return b'Order Request'

class FakeReader:
    def __init__(self, path, encoding=None): self.path=path
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def __iter__(self):
        yield NS(str_header=NS(seconds=100, microseconds=500, ecu_id='ECU1'),
                 std_header=NS(ecu_id='ECU1', timestamp=1234, msb_first=False),
                 ext_header=NS(application_id='UDC', context_id='CTRL', verbose=True, message_type=0),
                 payload=FakePayload())

class Tests(unittest.TestCase):
    def test_parser(self):
        events=list(DLTParser('example.dlt',reader_factory=FakeReader).iter_events())
        self.assertEqual(len(events),1)
        self.assertEqual(events[0].application_id,'UDC')
        self.assertEqual(events[0].message,'Order Request')
        self.assertEqual(events[0].raw_payload_hex,b'Order Request'.hex())
    def test_normalized_adapter(self):
        events=list(DLTEvidenceAdapter('example.dlt',reader_factory=FakeReader).iter_events())
        self.assertEqual(events[0].module,'UDC')
        self.assertIn('record=0',events[0].raw_reference)
    def test_limit(self):
        self.assertEqual(list(DLTParser('example.dlt',reader_factory=FakeReader).iter_events(limit=0)),[])
    def test_bad_limit(self):
        with self.assertRaises(ValueError): list(DLTParser('example.dlt',reader_factory=FakeReader).iter_events(limit=-1))

if __name__=='__main__': unittest.main()
