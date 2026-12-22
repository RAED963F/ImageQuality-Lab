from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .metrics import analyze, load_image, histogram

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="ImageQuality Lab",version="0.1.0")
app.mount("/static", StaticFiles(directory=ROOT/"static"),name="static")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT/"static"/"index.html")

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/api/analyze")
def diagnostics(files: list[UploadFile] = File(...)):
    if not 1 <= len(files) <= 8:
        raise HTTPException(400,"Upload between 1 and 8 images.")
    rows=[]
    for f in files:
        name=Path(f.filename or "image").name
        try:
            raw=f.file.read(20*1024*1024+1)
            if len(raw)>20*1024*1024:
                raise ValueError("File exceeds the 20 MiB limit.")
            image,fmt=load_image(raw)
            rows.append({"filename":name,"metrics":analyze(image,fmt).to_dict(),"histogram":histogram(image)})
        except Exception as exc:
            rows.append({"filename":name,"error":str(exc)[:250]})
        finally:
            f.file.close()
    return {"results":rows}
