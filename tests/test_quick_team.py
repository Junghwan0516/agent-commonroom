import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from quick_team import Engine, launch
from server import Room


class QuickTests(unittest.TestCase):
    def test_cancel_during_download_and_refuse_overlap(self):
        room = Room(':memory:')
        self.addCleanup(room.db.close)
        entered = threading.Event()
        resume = threading.Event()

        class Waiting:
            def prepare(self, progress):
                entered.set()
                resume.wait(3)
                progress('verify')

        with patch('quick_team.local_team.run') as inference:
            launch(room,'test',Waiting(),False)
            self.assertTrue(entered.wait(2))
            with self.assertRaises(ValueError):
                launch(room,'overlap',Waiting(),False)
            room.cancel.set()
            resume.set()
            for _ in range(100):
                if room.state()['run']['status']=='stopped':
                    break
                threading.Event().wait(.01)
            self.assertEqual(room.state()['run']['status'],'stopped')
            inference.assert_not_called()
            self.assertFalse(room.state()['tasks'])

    def test_reject_corrupted_download(self):
        import io
        import ssl
        import sys
        with tempfile.TemporaryDirectory() as d, patch.dict(sys.modules,{'certifi':unittest.mock.Mock()}), \
                patch.object(ssl,'create_default_context'), patch('urllib.request.urlopen',return_value=io.BytesIO(b'wrong')):
            with self.assertRaises(ValueError):
                Engine(Path(d)).prepare(lambda _: None)
            self.assertEqual(list(Path(d).iterdir()),[])
