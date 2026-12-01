"""Generate original tileable Komodo skin maps. Run with Python/Pillow/Numpy."""
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "public" / "creatures" / "komodo"
OUT.mkdir(parents=True, exist_ok=True)
N = 1024
rng = np.random.default_rng(73021)
y, x = np.mgrid[:N, :N].astype(np.float32)
cols, rows = 72, 56
sx = x / N * cols
sy = y / N * rows
ix = np.floor(sx + (np.floor(sy) % 2) * .5)
iy = np.floor(sy)
fx = (sx + (np.floor(sy) % 2) * .5) % 1 - .5
fy = sy % 1 - .5
cell_noise = rng.random((rows + 2, cols + 3), dtype=np.float32)
cell = cell_noise[iy.astype(int), (ix.astype(int) % cols)]
elliptic = np.sqrt((fx / .47) ** 2 + (fy / .43) ** 2)
center = np.clip(1 - elliptic, 0, 1)
rim = np.exp(-((elliptic - .88) / .085) ** 2)
fine = (np.sin(x * .72) * np.cos(y * .65) + np.sin(x * 1.84 + y * .91)) * .008
grain = rng.normal(0, .012, (N, N)).astype(np.float32)
height = np.clip(.40 + center * .14 - rim * .035 + fine + grain, 0, 1)

# Olive charcoal skin with individual keratin plates, pale flecks and dark seams.
base = np.stack([
    .265 + center * (.022 + cell * .022),
    .255 + center * (.020 + cell * .020),
    .205 + center * (.013 + cell * .012),
], axis=-1)
base -= rim[..., None] * .027
fleck = ((cell > .73) & (elliptic < .48)).astype(np.float32)
base += fleck[..., None] * np.array([.055, .045, .027], dtype=np.float32)
base += grain[..., None] * .34
base = np.clip(base, 0, 1)
Image.fromarray((base * 255).astype(np.uint8), "RGB").save(OUT / "komodo_scales_base.png")

dy, dx = np.gradient(height)
strength = 4.0
nx, ny, nz = -dx * strength, -dy * strength, np.ones_like(dx)
length = np.sqrt(nx * nx + ny * ny + nz * nz)
normal = np.stack([nx / length, ny / length, nz / length], axis=-1)
Image.fromarray(((normal * .5 + .5) * 255).astype(np.uint8), "RGB").save(OUT / "komodo_scales_normal.png")

rough = np.clip(.83 - center * .05 + rim * .025 + grain * .35, 0, 1)
Image.fromarray((rough * 255).astype(np.uint8), "L").save(OUT / "komodo_scales_roughness.png")
print(OUT)
