"""Interpretable, no-reference image diagnostics (not a calibrated quality score)."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from io import BytesIO
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

MAX_PIXELS = 32_000_000
MAX_SIDE = 1600
SUPPORTED = {"JPEG", "PNG", "WEBP", "BMP", "TIFF"}

@dataclass(frozen=True)
class Metrics:
    width: int
    height: int
    analyzed_width: int
    analyzed_height: int
    format: str
    brightness: float
    contrast: float
    dark_clipping_pct: float
    bright_clipping_pct: float
    sharpness: float
    high_frequency_mad: float
    jpeg_block_ratio: float | None
    entropy_bits: float
    warnings: tuple[str, ...]

    def to_dict(self):
        return asdict(self)

def load_image(raw: bytes) -> tuple[Image.Image, str]:
    with Image.open(BytesIO(raw)) as opened:
        if opened.format not in SUPPORTED:
            raise ValueError(f"Unsupported image format: {opened.format}")
        if opened.width * opened.height > MAX_PIXELS:
            raise ValueError("Image exceeds the 32-megapixel limit.")
        fmt = opened.format
        image = ImageOps.exif_transpose(opened)
        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            background = Image.new("RGBA", rgba.size, "white")
            image = Image.alpha_composite(background, rgba)
        return image.convert("RGB"), fmt

def gray_array(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("L"), dtype=np.float64)

def laplacian(gray: np.ndarray) -> np.ndarray:
    p = np.pad(gray, 1, mode="edge")
    return p[:-2,1:-1] + p[2:,1:-1] + p[1:-1,:-2] + p[1:-1,2:] - 4*gray

def block_ratio(g: np.ndarray) -> float | None:
    if min(g.shape) < 24:
        return None
    # Compare gradients across 8-pixel boundaries with gradients elsewhere.
    # This is sensitive to cropping, textures and non-JPEG codecs.
    dx, dy = np.abs(np.diff(g, axis=1)), np.abs(np.diff(g, axis=0))
    mx, my = np.arange(dx.shape[1]) % 8 == 7, np.arange(dy.shape[0]) % 8 == 7
    edge = (float(dx[:, mx].mean()) + float(dy[my, :].mean())) / 2
    other = (float(dx[:, ~mx].mean()) + float(dy[~my, :].mean())) / 2
    return round(edge / other, 3) if other > 1e-8 else None

def analyze(image: Image.Image, fmt: str = "RGB") -> Metrics:
    width, height = image.size
    if width < 3 or height < 3:
        raise ValueError("Image must be at least 3 × 3 pixels.")
    preview = image.copy()
    preview.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    g = gray_array(preview)
    lap = laplacian(g)[1:-1, 1:-1]
    hist = np.bincount(g.astype(np.uint8).ravel(), minlength=256)
    p = hist[hist > 0] / g.size
    values = dict(brightness=round(float(g.mean()),3), contrast=round(float(g.std()),3),
                  dark_clipping_pct=round(float((g <= 5).mean()*100),3),
                  bright_clipping_pct=round(float((g >= 250).mean()*100),3),
                  sharpness=round(float(lap.var()),3),
                  high_frequency_mad=round(float(np.median(np.abs(lap-np.median(lap)))),3),
                  entropy_bits=round(float(-(p*np.log2(p)).sum()),3))
    # Preserve the original pixel grid for JPEG block boundaries. Use a central crop
    # aligned to multiples of 8 to limit memory usage; do not resize for this metric.
    box_w, box_h = min(width, 1600), min(height, 1600)
    x, y = ((width-box_w)//16)*8, ((height-box_h)//16)*8
    block = block_ratio(gray_array(image.crop((x,y,x+box_w,y+box_h)))) if fmt == "JPEG" else None
    warnings = []
    if values["dark_clipping_pct"] > 15: warnings.append("Substantial near-black pixels; consider scene context.")
    if values["bright_clipping_pct"] > 15: warnings.append("Substantial near-white pixels; consider scene context.")
    if values["contrast"] < 15: warnings.append("Low global contrast; this may be intentional.")
    if block is not None and block > 1.6: warnings.append("Elevated 8-pixel boundary ratio; possible block artifacts.")
    if preview.size != image.size: warnings.append("Most metrics computed on a downscaled preview; compare similar resolutions.")
    return Metrics(width,height,*preview.size,fmt,**values,jpeg_block_ratio=block,warnings=tuple(warnings))

def analyze_bytes(raw: bytes) -> Metrics:
    return analyze(*load_image(raw))

def histogram(image: Image.Image) -> list[int]:
    preview = image.copy()
    preview.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    return np.bincount(np.asarray(preview.convert("L")).ravel(), minlength=256).tolist()
