"""QA only: real Tesseract, exact 8.0.43 fixture, verified alternative model."""
import hashlib
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import luna_ocr as o

MODEL=Path(os.environ['LUNA_QA_FAST_MODEL'])
FIXTURE=Path(os.environ['LUNA_QA_OCR_FIXTURE']).read_bytes()

class FastModel(unittest.TestCase):
    def setUp(self):
        self.assertEqual(hashlib.sha256(FIXTURE).hexdigest(),
                         'a4403c41d1f94f4767a50bea834da2ca15e522b83f744986c4eac4e23735b1a4')
        self.assertEqual(hashlib.sha256(MODEL.read_bytes()).hexdigest(),o._FAST_ENG_SHA256)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.source=self.root/'ocr-data'/'eng.traineddata'
        self.source.parent.mkdir()
        for p in (patch.object(o,'_FAST_ENG_PATH',self.source),patch.dict(o._CACHE_IDIOMAS,{},clear=True)):
            p.start(); self.addCleanup(p.stop)

    def test_exact_real_auto_and_line(self):
        shutil.copyfile(MODEL,self.source)
        with patch.object(o.subprocess,'run',wraps=o.subprocess.run) as called:
            for modo in ('auto','linea'):
                with self.subTest(modo=modo):
                    got=o.ocr_imagen(FIXTURE,modo=modo,idioma='eng')
                    self.assertEqual(got.split('\n',1)[1],'LUNA')
            commands=[c.args[0] for c in called.call_args_list if '--psm' in c.args[0]]
            self.assertEqual(len(commands),2)
            for cmd in commands:
                data=Path(cmd[cmd.index('--tessdata-dir')+1])
                self.assertEqual(cmd[-2:],['--oem','1'])
                self.assertFalse(data.exists(),'Temporary data should be cleaned')
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),o._FAST_ENG_SHA256)

    def test_missing_preserves_old_route(self):
        self.assertEqual(o._fast_eng_args(self.root),[])
        self.assertFalse(self.source.exists())

    def test_corrupt_same_size_preserved(self):
        raw=b'X'*o._FAST_ENG_SIZE
        self.source.write_bytes(raw)
        self.assertEqual(o._fast_eng_args(self.root),[])
        self.assertEqual(self.source.read_bytes(),raw)

    def test_wrong_size_preserved(self):
        self.source.write_bytes(b'bad')
        self.assertEqual(o._fast_eng_args(self.root),[])
        self.assertEqual(self.source.read_bytes(),b'bad')

    def test_symlink_rejected(self):
        self.source.symlink_to(MODEL)
        self.assertEqual(o._fast_eng_args(self.root),[])
        self.assertTrue(self.source.is_symlink())

    def test_fifo_rejected_without_blocking(self):
        os.mkfifo(self.source)
        self.assertEqual(o._fast_eng_args(self.root),[])

    def test_multilingual_not_overridden(self):
        with patch.object(o,'_fast_eng_args') as helper,patch.object(o.shutil,'which',return_value='tesseract'),patch.object(o.subprocess,'run',side_effect=[Mock(stdout='spa\neng\n',returncode=0),Mock(stdout='texto',returncode=0)]) as run:
            self.assertIn('texto',o.ocr_imagen(b'x'))
            helper.assert_not_called()
            self.assertIn('spa+eng',run.call_args.args[0])
            self.assertNotIn('--tessdata-dir',run.call_args.args[0])

if __name__=='__main__':unittest.main(verbosity=2)
