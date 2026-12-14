# Recover legacy Factory humanoid skins

Older Factory exports could contain `null` entries in `skins[].joints` even though the limb bones were present in the scene. The current exporter clones the skeleton alongside the mesh. For older exports, the recovery script follows each skinned limb's named bone chain in the same order as the Factory builder. It preserves all other glTF data and copies the binary chunks byte for byte.

Run from the Factory checkout with Python 3 and a fresh review directory outside the production asset folders.

```powershell
$review = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ('factory-review-' + (Get-Date -Format yyyyMMdd-HHmmss)))
python scripts/repair-legacy-skins.py qa-results/downloads/voxel_zone.glb (Join-Path $review.FullName 'voxel_zone-repaired.glb')
```

The command creates a new file exclusively and reports the joint indices it recovered. If the limb hierarchy or existing references conflict with the Factory rig, export again from the original project in the current app.

In Blender, import the repaired copy, check each limb's skin deformation in Pose Mode, and inspect materials and images. Export to a second review GLB and re-import it into a clean scene. If the source includes animation, verify clip names, playback and durations after re-import. Choose a scene frame rate that represents the source clip durations before importing. For review renders on the studio workstation, use Cycles with OptiX and GPU Compute.

## Verified review exports

Blender 5.3.1 retained four three-bone limb chains and their mesh bindings in both `pico_vibe.glb` and `voxel_zone.glb`. Each limb deformed when its middle bone was posed. The round-trips retained nine and thirteen assigned materials respectively and had no missing image dependencies. Both models rendered with Cycles on the RTX 5060 through OptiX.

The two legacy humanoid sources contain zero animation clips. A separate animated Factory gator export retained its `Idle` and `Walk` clips, playback, and durations of 3.2 and 1.6 seconds in a 30 fps Blender round-trip. The source GLBs were checked by SHA-256 before and after review.
