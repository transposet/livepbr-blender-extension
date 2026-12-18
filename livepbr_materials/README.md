# LivePBR — CC0 4K PBR Library for Blender 4.2+

Official open-source Blender 4.2+ Extension for [LivePBR](https://livepbr.com).

## Features

- **855+ CC0 1.0 Public Domain procedural PBR materials** (backed by **168 parametric `.sbsar` generators**) synced live from `https://livepbr.com/data/blender-catalog.json` with offline disk caching and native multi-language UI (English, Simplified/Traditional Chinese, Japanese, Korean).
- **Instant search & filters** right inside the 3D Viewport and Shader Editor N-Panel (`View3D / Shader Editor → Sidebar (N) → LivePBR`): keyword search, 22 material categories, 10 perceptual dominant color families, and OpenPBR-only toggle.
- **Full Principled BSDF v4 + OpenPBR node builder**: wires `BaseColor`, `AO` multiply, OpenGL `NormalGL`, calibrated 16-bit `Height` displacement (`Midlevel = 0.5`), `Roughness`, `Metallic`, `Opacity`, `Emissive`, `Coat`, `Sheen` (`Fuzz`), `Anisotropy`, `Transmission`, `Subsurface`, `Specular IOR`, `Thin Film`, and utility maps (`Curvature`, `EdgeMask`, `MaterialID`, `Thickness`, `HairID`, `RootTip`, `Flow`), plus real-world `physicalSizeMeters` UV mapping scale.
- **Blender Asset Browser integration**: optionally marks imported materials as Asset Browser assets with tags, CC0 attribution metadata, and preview thumbnails.
- **Live WebGPU 4K handoff**: one-click launch into LivePBR WebGPU Studio to tweak sliders/seeds and export 4K 16-bit packs or custom `.sbsar` archives.

## Installation (Blender 4.2+)

### Option A — Auto-Updating Remote Repository (Recommended)

1. Open **Edit → Preferences → Get Extensions → Repositories → + → Add Remote Repository**.
2. Enter URL: `https://livepbr.com/blender-extensions/index.json` (enable **Check for Updates on Startup**).
3. Search for **LivePBR** in **Get Extensions** and click **Install**. Future updates appear natively inside Blender.

### Option B — Manual Install from Disk

1. Download `livepbr-blender-extension.zip` from [https://livepbr.com/blender-addon/](https://livepbr.com/blender-addon/).
2. Drag and drop the `.zip` directly onto the Blender window (or go to **Edit → Preferences → Get Extensions → ▾ → Install from Disk...**).
3. Ensure **Edit → Preferences → System → Network → Allow Online Access** is enabled so Blender can fetch the catalog and texture ZIP packs.

## License

- **Extension Python code**: Licensed under `SPDX:GPL-3.0-or-later` (GNU General Public License v3.0 or later; see the bundled `LICENSE` file or https://www.gnu.org/licenses/gpl-3.0.en.html).
- **Downloaded LivePBR texture packs**: Dedicated to the Public Domain under **CC0 1.0 Universal** (https://creativecommons.org/publicdomain/zero/1.0/).
