"""Generate original synthetic fixtures. No third-party image assets."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter,ImageEnhance
here=Path(__file__).parent
y,x=np.indices((360,480))
base=np.stack([((x//24+y//24)%2)*150+50, np.clip(x*.4+40,0,255), np.clip(y*.6+20,0,255)],axis=-1).astype("uint8")
img=Image.fromarray(base)
img.save(here/"reference.png")
img.filter(ImageFilter.GaussianBlur(4)).save(here/"blurred.png")
ImageEnhance.Brightness(img).enhance(.25).save(here/"dark.png")
noise=np.random.default_rng(42).normal(0,18,base.shape)
Image.fromarray(np.clip(base.astype(float)+noise,0,255).astype("uint8")).save(here/"noisy.png")
img.save(here/"compressed.jpg",quality=12)
