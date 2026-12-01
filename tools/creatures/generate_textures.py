"""Original image textures for the black mamba and peacock mantis shrimp."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2] / 'public' / 'creatures'
N = 1024
y, x = np.mgrid[:N, :N].astype(np.float32)
rng = np.random.default_rng(211204)

def save_maps(folder, base, height, roughness):
    folder.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.uint8(np.clip(base, 0, 1) * 255), 'RGB').save(folder / 'skin_base.png')
    dy, dx = np.gradient(height)
    normal = np.stack([-dx*5, -dy*5, np.ones_like(dx)], axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    Image.fromarray(np.uint8((normal*.5+.5)*255), 'RGB').save(folder / 'skin_normal.png')
    Image.fromarray(np.uint8(np.clip(roughness, 0, 1)*255), 'L').save(folder / 'skin_roughness.png')

# Black mambas are olive/charcoal, with narrow pale-edged scales; the mouth is dark.
row = np.floor(y / 13)
u = ((x / 18 + (row % 2)*.5) % 1) - .5
v = ((y / 13) % 1) - .5
edge = np.sqrt((u/.48)**2 + (v/.47)**2)
plate = np.clip(1-edge, 0, 1)
grain = rng.normal(0, .012, (N,N)).astype(np.float32)
fleck = np.sin(x*.11+y*.021)*.012 + np.cos(y*.09)*.01
base = np.stack([.215+plate*.043+fleck, .235+plate*.046+fleck, .185+plate*.029+fleck], axis=-1)
base += grain[...,None]
base -= np.exp(-((edge-.94)/.07)**2)[...,None]*.025
save_maps(ROOT/'black_mamba',base, .39+plate*.18+grain*.5, .76-plate*.045+grain*.3)

# Peacock mantis shrimp: teal to cobalt shell with warm coral segment bands.
stripe = np.sin(y*.025 + np.sin(x*.016)*.8)
spot = np.exp(-(((x%88)-44)**2/210 + ((y%76)-38)**2/170))
shell = np.stack([.075+.25*np.maximum(stripe,0)+spot*.09,
                  .39+.20*np.maximum(-stripe,0)+spot*.13,
                  .43+.25*np.maximum(-stripe,0)+spot*.07],axis=-1)
shell += rng.normal(0,.018,(N,N))[...,None]
save_maps(ROOT/'mantis_shrimp',shell,.42+spot*.20+np.sin(x*.2)*.012,.58+spot*.06)
print('Generated original creature texture maps')
