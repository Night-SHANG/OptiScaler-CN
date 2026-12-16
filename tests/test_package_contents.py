import io
import struct
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from verify_package import verify_archive


class ArchiveTests(unittest.TestCase):
    table = {'ui.example': '开关'}

    def package(self, value='开关', language='zh-CN', machine=0x8664):
        binary = bytearray(128)
        binary[:2] = b'MZ'
        struct.pack_into('<I', binary, 60, 80)
        struct.pack_into('<4sH', binary, 80, b'PE\0\0', machine)
        binary += b'ui.example\0' + value.encode('utf-8') + b'\0'
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z:
            z.writestr('OptiScaler.dll', binary)
            z.writestr('OptiScaler.ini', '[Upscalers]')
            z.writestr('OptiScalerCN.ini', '[Localization]\nLanguage=' + language + '\n')
        return stream

    def test_embedded_utf8_dictionary_and_default_locale(self):
        verify_archive(self.package(), self.table)
        for options in (dict(value='Original English'), dict(machine=0x14c), dict(language='en-US')):
            with self.subTest(options=options), self.assertRaises(ValueError):
                verify_archive(self.package(**options), self.table)
