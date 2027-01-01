import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import ImageFont
import font_config


class FontConfigTests(unittest.TestCase):
    def test_explicit_font_and_invalid_path(self):
        with patch.dict('os.environ',{'NINE_FONT':'unavailable-test-font.ttf'}):
            with self.assertRaisesRegex(ValueError,'NINE_FONT'):
                font_config.default_font(30)
        font=font_config.default_font(30)
        with patch.dict('os.environ',{'NINE_FONT':str(font.path)}):
            self.assertEqual(font_config.default_font(30).path,font.path)
    def test_default_fonts_if_available(self):
        # The preflight must report the actual font, not claim that a
        # different language fallback is a Chinese font.
        results=font_config.probe()
        for name,r in results.items():
            if r['ok']:self.assertTrue(r['family'])
            else:self.assertTrue(r.get('error') or r.get('family'))


if __name__=='__main__':unittest.main()
