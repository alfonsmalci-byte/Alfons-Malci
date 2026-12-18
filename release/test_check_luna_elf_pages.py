import pathlib
import struct
import tempfile
import unittest
import warnings
import zipfile

import check_luna_elf_pages as check


def elf(align=16384, offset=0, vaddr=0, kind=1, machine=183):
    header = struct.pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 3, machine, 1,
                         0, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    return header + struct.pack("<IIQQQQQQ", kind, 5, offset, vaddr, 0, 16, 16, align)


class CheckELF(unittest.TestCase):
    def check(self, *rows):
        with tempfile.TemporaryDirectory() as work:
            apk = pathlib.Path(work) / "unsigned.apk"
            with zipfile.ZipFile(apk, "w") as archive, warnings.catch_warnings():
                warnings.filterwarnings("ignore", "Duplicate name")
                for name, blob in rows:
                    archive.writestr(name, blob)
            return check.verify(apk, "readelf")

    def test_reads_real_elf_headers(self):
        second = "lib/arm64-v8a/libother.so"
        self.assertEqual(self.check((check.GGUF_CORE, elf()), (second, elf())),
                         [(check.GGUF_CORE, 1), (second, 1)])

    def test_native_elf_alignment_independent_of_zip(self):
        with self.assertRaisesRegex(ValueError, "16 KiB"):
            self.check((check.GGUF_CORE, elf(align=4096)))

    def test_rejects_bad_offset_address_congruence(self):
        with self.assertRaisesRegex(ValueError, "16 KiB"):
            self.check((check.GGUF_CORE, elf(vaddr=4096)))

    def test_rejects_wrong_machine_in_correct_directory(self):
        with self.assertRaisesRegex(ValueError, "not a shared ARM64 ELF"):
            self.check((check.GGUF_CORE, elf(machine=62)))

    def test_rejects_missing_load(self):
        with self.assertRaisesRegex(ValueError, "no LOAD"):
            self.check((check.GGUF_CORE, elf(kind=4)))

    def test_rejects_duplicate_and_unexpected_abi(self):
        row = (check.GGUF_CORE, elf())
        for extra in (row, ("lib/x86_64/libwrong.so", elf())):
            with self.subTest(extra=extra[0]), self.assertRaisesRegex(ValueError, "distinct ARM64"):
                self.check(row, extra)

    def test_rejects_missing_gguf_engine(self):
        with self.assertRaisesRegex(ValueError, "required engine"):
            self.check(("lib/arm64-v8a/libother.so", elf()))


if __name__ == "__main__":
    unittest.main()
