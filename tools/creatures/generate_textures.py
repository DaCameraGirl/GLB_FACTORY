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

# Peacock mantis shrimp: rich emerald-turquoise shell, iridescent cobalt/violet bands,
# chitinous micro-pitting, and leopard-spot carapace pattern.
u_norm = x / N
v_norm = y / N
stripe = np.sin(y * 0.022 + np.sin(x * 0.014) * 0.9)
micro_ridge = np.sin(y * 0.19 + np.cos(x * 0.05) * 0.6) * 0.5 + 0.5
# Leopard spots with pale halos
gx = (x % 96) - 48
gy = (y % 84) - 42
dist = np.sqrt((gx / 24.0) ** 2 + (gy / 20.0) ** 2)
spot_core = np.clip(1.0 - dist * 1.45, 0.0, 1.0)
spot_halo = np.exp(-((dist - 0.85) / 0.25) ** 2)

r = 0.04 + 0.14 * np.maximum(stripe, 0) + 0.10 * spot_halo - 0.03 * spot_core
g = 0.42 + 0.24 * np.maximum(-stripe, 0) + 0.18 * spot_halo - 0.22 * spot_core
b = 0.46 + 0.28 * np.maximum(stripe, 0) + 0.12 * spot_halo - 0.18 * spot_core
shell = np.stack([r, g, b], axis=-1)
shell += rng.normal(0, 0.015, (N, N))[..., None]
height = 0.45 + 0.16 * spot_core + 0.04 * micro_ridge + rng.normal(0, 0.008, (N, N))
roughness = 0.28 + 0.14 * (1.0 - micro_ridge) + 0.10 * spot_core
save_maps(ROOT / 'mantis_shrimp', shell, height, roughness)
print('Generated original creature texture maps')
