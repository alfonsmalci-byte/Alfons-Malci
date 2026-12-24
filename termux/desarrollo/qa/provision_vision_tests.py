"""One real public static download, plus isolated atomic/race tests. No phone."""
from pathlib import Path
import tempfile,unittest,os,io,unittest.mock as mock
import provision_vision_qa as p
here=Path(__file__).parent
worker=(here/"worker-encoded-arm64").read_bytes()
fixtures={p.MODEL:here/"model.onnx",p.AAR:here/"ort.aar",p.CARD:here/"model-card.md",
          p.LICENSE:here/"ort-LICENSE",p.THIRDPARTY:here/"ort-ThirdPartyNotices.txt"}
def fixture(pin,dest):
    with fixtures[pin].open("rb") as f:p.transfer(f,dest,pin)
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.target=self.root/p.TARGET
        (self.root/"datos").write_bytes(b"synthetic preserve")
    def check_root(self):
        self.assertEqual((self.root/"datos").read_bytes(),b"synthetic preserve")
        self.assertFalse(list(self.root.glob(".luna-vision-stage-*")))
    def test_exact_atomic_publish_reuse(self):
        self.assertEqual(p.provision(self.root,worker,fetch=fixture),"prepared_verified")
        self.assertTrue(p.verify_directory(self.target))
        inode=self.target.stat().st_ino
        def not_called(*a):self.fail("download on already verified")
        self.assertEqual(p.provision(self.root,worker,fetch=not_called),"already_verified")
        self.assertEqual(self.target.stat().st_ino,inode);self.check_root()
    def test_preserve_existing_unknown(self):
        self.target.mkdir();(self.target/"keep").write_bytes(b"old")
        self.assertEqual(p.provision(self.root,worker,fetch=lambda *a:self.fail("download")),"existing_assets_preserved")
        self.assertEqual((self.target/"keep").read_bytes(),b"old");self.check_root()
    def test_preserve_symlink_even_dangling(self):
        self.target.symlink_to(self.root/"missing",target_is_directory=True)
        self.assertEqual(p.provision(self.root,worker,fetch=lambda *a:self.fail("download")),"existing_assets_preserved")
        self.assertTrue(self.target.is_symlink());self.check_root()
    def test_corrupt_worker_nothing_downloaded(self):
        with self.assertRaises(ValueError):p.provision(self.root,b"different",fetch=lambda *a:self.fail("download"))
        self.assertFalse(self.target.exists());self.check_root()
    def test_corrupt_model_no_publication(self):
        def bad(pin,dest):
            if pin==p.MODEL:dest.write_bytes(b"invalid")
            else:self.fail("follow-up download")
        with self.assertRaises(ValueError):p.provision(self.root,worker,fetch=bad)
        self.assertFalse(self.target.exists());self.check_root()
    def test_interrupt_staging_cleaned(self):
        def fail(pin,dest):
            fixture(pin,dest)
            if pin==p.AAR:raise RuntimeError("QA interruption")
        with self.assertRaisesRegex(RuntimeError,"QA interruption"):p.provision(self.root,worker,fetch=fail)
        self.assertFalse(self.target.exists());self.check_root()
    def test_race_empty_directory_never_replaced(self):
        original=p.publish_no_replace
        def race(src,dest):
            dest.mkdir(mode=0o700);self.inode=dest.stat().st_ino
            return original(src,dest)
        with mock.patch.object(p,"publish_no_replace",side_effect=race):
            self.assertEqual(p.provision(self.root,worker,fetch=fixture),"existing_assets_preserved")
        self.assertEqual(self.target.stat().st_ino,self.inode);self.assertEqual(list(self.target.iterdir()),[]);self.check_root()
    def test_cached_corruption_no_overwrite(self):
        self.assertEqual(p.provision(self.root,worker,fetch=fixture),"prepared_verified")
        (self.target/"model.onnx").write_bytes(b"altered")
        self.assertEqual(p.provision(self.root,worker,fetch=lambda *a:self.fail("unexpected download")),"existing_assets_preserved")
        self.assertEqual((self.target/"model.onnx").read_bytes(),b"altered");self.check_root()
    def test_bad_redirects(self):
        for url in ("http://huggingface.co/foo","https://huggingface.co.evil.example/a","https://evil@huggingface.co/a","https://huggingface.co:123/a","https://127.0.0.1/a"):
            self.assertFalse(p.trusted(url))
        self.assertTrue(p.trusted("https://us.aws.cdn.hf.co/a"))
    def test_bound_transfer(self):
        d=self.root/"short"
        with self.assertRaises(ValueError):p.transfer(io.BytesIO(b"0"*20),d,p.Pin("",5,"0"*64))
        self.assertEqual(d.stat().st_size,0)
    def test_root_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            link=Path(t)/"link";link.symlink_to(self.root,target_is_directory=True)
            with self.assertRaises(ValueError):p.provision(link,worker,fetch=lambda *a:self.fail("download"))
        self.check_root()
    def test_fifo_existing_asset_refused_without_waiting(self):
        import subprocess,sys
        fifo=self.root/"fifo"
        os.mkfifo(fifo,0o600)
        script="from pathlib import Path;import sys;import provision_vision_qa as p;assert not p.verified(Path(sys.argv[1]),p.WORKER,0o600)"
        result=subprocess.run([sys.executable,"-c",script,str(fifo)],capture_output=True,timeout=3)
        self.assertEqual(result.returncode,0,result.stderr[-200:])
if __name__=="__main__":
    unittest.main()
