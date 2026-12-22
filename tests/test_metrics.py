import io, unittest
import numpy as np
from PIL import Image, ImageFilter
from iq_lab.metrics import analyze, analyze_bytes, histogram
class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        y,x=np.indices((240,320))
        self.base=Image.fromarray(((x//12+y//12)%2*180+30).astype("uint8")).convert("RGB")
    def test_blurring_reduces_laplacian_on_test_pattern(self):
        self.assertGreater(analyze(self.base).sharpness,analyze(self.base.filter(ImageFilter.GaussianBlur(3))).sharpness)
    def test_black_clipping(self):
        m=analyze(Image.new("RGB",(32,32),"black"))
        self.assertEqual(m.dark_clipping_pct,100)
        self.assertEqual(m.sharpness,0)
    def test_white_clipping(self):
        self.assertEqual(analyze(Image.new("RGB",(32,32),"white")).bright_clipping_pct,100)
    def test_histogram_count(self):
        self.assertEqual(sum(histogram(self.base)),320*240)
    def test_jpeg_and_png_formats(self):
        for fmt in ["JPEG","PNG"]:
            out=io.BytesIO();self.base.save(out,fmt)
            m=analyze_bytes(out.getvalue());self.assertEqual(m.format,fmt)
            self.assertEqual(m.width,320)
            if fmt=="PNG": self.assertIsNone(m.jpeg_block_ratio)
    def test_small_input_rejected(self):
        with self.assertRaises(ValueError): analyze(Image.new("RGB",(2,2)))
    def test_invalid_input_rejected(self):
        with self.assertRaises(OSError): analyze_bytes(b"not an image")
if __name__=="__main__": unittest.main()
