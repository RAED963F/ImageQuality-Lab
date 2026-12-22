import io,unittest
from PIL import Image
from fastapi.testclient import TestClient
from iq_lab.api import app
class ApiTests(unittest.TestCase):
    def setUp(self): self.client=TestClient(app)
    def test_home(self): self.assertIn("ImageQuality Lab",self.client.get("/").text)
    def test_health(self): self.assertEqual(self.client.get("/health").json(),{"status":"ok"})
    def test_multipart(self):
        image=io.BytesIO();Image.new("RGB",(32,32),"white").save(image,"PNG")
        response=self.client.post("/api/analyze",files=[("files",("white.png",image.getvalue(),"image/png")),("files",("bad.png",b"bad","image/png"))])
        self.assertEqual(response.status_code,200)
        results=response.json()["results"]
        self.assertEqual(results[0]["metrics"]["bright_clipping_pct"],100)
        self.assertEqual(sum(results[0]["histogram"]),1024)
        self.assertIn("error",results[1])
if __name__=="__main__": unittest.main()
