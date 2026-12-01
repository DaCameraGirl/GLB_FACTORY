# Animated creature collection: source blockers

Development branch: `feat/animated-creature-collection` (2026-12-01).

No creature has been added or represented as complete. The existing working-tree changes to `src/App.tsx`, `src/components/ThreeCanvas.tsx`, `src/types.ts`, `src/utils/exportFormats.ts`, and `src/utils/mutationDiff.ts` predate this branch and were left untouched.

## Komodo dragon

- An animated, textured, 44k-triangle model exists from Nyilonelycompany on Sketchfab, but the public Sketchfab download API returned HTTP 401. The available browser access host was unavailable, so the model could not be downloaded, inspected, or licensed for redistribution in this repository.
- A directly accessible CC0 Komodo model from 3DAssets.dev is a low detail pack asset and does not satisfy the requested realistic game character standard.
- A production rigged model on Renderhub is paid, which the task excludes.
- No GLB, screenshot, animation validation, or commit for a creature was produced.

## Black mamba

- [Animal Animator's black mamba](https://sketchfab.com/3d-models/black-mamba-rigged-snake-6-science-anims-7427c67d7c954cb3a05c0830a8de8da6) is CC BY and describes a 35.5k-triangle, 104-bone rig with six clips. Its download API returned HTTP 401, and browser access was unavailable. Without the file, none of the mesh, embedded texture, GLB, or animation claims can be independently checked.
- No GLB, screenshot, animation validation, or commit for a creature was produced.

## Mantis shrimp

- [Smithsonian's CC0 scan](https://www.si.edu/object/3d/mantis-shrimp%3A62040f38-ba84-413b-9a24-5b9054e64759) is detailed but static; the download page returned HTTP 403 with a Cloudflare challenge. It also needs segmented retopology and a new rig to animate swimming and the striking appendages.
- [Polyfork's directly downloadable model](https://polyfork.dev/asset/mantis-shrimp-base) has articulated parts, but at 2,977 triangles with a flat shaded low poly finish it does not meet the requested anatomical and visual quality. Its GLB was therefore not substituted for a finished creature.
- No GLB, screenshot, animation validation, or commit for a creature was produced.

## Integration prerequisite

The current `src/utils/glbExporter.ts` explicitly passes `animations: []` to `GLTFExporter`. Any future integrated creature export must instead preserve its clips and verify the resulting GLB in an independent viewer. No interface integration was made while no qualifying creature asset was available.
