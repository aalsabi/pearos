import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest
import uuid
ROOT=Path(__file__).resolve().parents[1]

class EfiExtractionTests(unittest.TestCase):
    def test_extracts_only_bounded_efi_partition(self):
        path=ROOT/'scripts/efi_boot.py'
        self.assertTrue(path.is_file(),'EFI extraction helper is missing')
        spec=importlib.util.spec_from_file_location('efi_boot',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw); image=bytearray(4096)
            image[512:520]=b'EFI PART'
            struct.pack_into('<Q',image,512+72,2)
            struct.pack_into('<II',image,512+80,1,128)
            image[1024:1040]=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le
            struct.pack_into('<QQ',image,1024+32,4,5)
            image[2048:3072]=b'X'*1024
            iso=root/'test.iso';iso.write_bytes(image)
            result=module.extract_efi_image(iso,root/'efi.img')
            self.assertEqual(result.read_bytes(),b'X'*1024)
            struct.pack_into('<Q',image,1024+40,99999);iso.write_bytes(image)
            with self.assertRaises(ValueError): module.extract_efi_image(iso,root/'bad.img')
            self.assertFalse((root/'bad.img').exists())

if __name__=='__main__': unittest.main()
