# Animated creature collection

The collection is available from the GLB Factory home page through **Creature Collection** (`?collection=creatures`). It previews and downloads three original Blender authored models. Every downloadable GLB contains three named animation clips. The standalone `.blend` sources, texture maps, build scripts, and rendered portraits are committed with the GLBs.

| Creature | Animated GLB | Source | Render | Clips |
| --- | --- | --- | --- | --- |
| Komodo dragon | `public/creatures/komodo/komodo_dragon_animated.glb` | `public/creatures/komodo/komodo_dragon.blend` | `public/creatures/komodo/komodo_dragon_render.png` | idle breathing, walk, tongue flick |
| Black mamba | `public/creatures/black_mamba/black_mamba_animated.glb` | `public/creatures/black_mamba/black_mamba.blend` | `public/creatures/black_mamba/black_mamba_render.png` | alert sway, slither, defensive coil |
| Mantis shrimp | `public/creatures/mantis_shrimp/mantis_shrimp_animated.glb` | `public/creatures/mantis_shrimp/mantis_shrimp.blend` | `public/creatures/mantis_shrimp/mantis_shrimp_render.png` | idle scan, raptorial strike, swim |

Build in this order using Python with Pillow and NumPy, then Blender 5.1 or newer:

```text
py -3.11 tools/komodo/generate_textures.py
py -3.11 tools/creatures/generate_textures.py
blender -b -t 4 --python tools/komodo/build_komodo.py
blender -b -t 4 --python tools/creatures/build_black_mamba.py
blender -b -t 4 --python tools/creatures/build_mantis_shrimp.py
blender -b -t 4 --python tools/creatures/verify_exports.py
```

The verifier imports each exported GLB into a clean Blender scene, checks its armature and materials, samples poses, and inspects binary animation channels for movement. The portraits were rendered in Blender from the authored scenes. The collection currently carries **WIP** status: anatomy, materials, and motion have improved, but the mamba head and shrimp leg/shell transitions still need a detailed sculpt and visual signoff before either is presented as a finished realistic asset.
