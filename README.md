# LivePBR — CC0 4K PBR Library for Blender 4.2+

![LivePBR Blender 4.2+ Extension Featured Banner](docs/images/featured-1920x1080.png)

Official open-source **Blender 4.2+ Extension** for [**LivePBR**](https://livepbr.com/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1) (by [Transpose](https://github.com/transposet)).

Search, filter by category or dominant color, download, and auto-build **870+ CC0 1.0 Public Domain procedural PBR & OpenPBR materials** (backed by **171 live parametric `.sbsar` generators**) directly inside Blender's 3D Viewport and Shader Editor — **zero account, zero paywall, zero external pip dependencies**.

- 🌐 **Website**: [English](https://livepbr.com/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1) · [简体中文](https://livepbr.com/zh/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1) · [日本語](https://livepbr.com/ja/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1) · [한국어](https://livepbr.com/ko/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1)
- 📦 **Extension Page & Checksum**: [livepbr.com/blender-addon/](https://livepbr.com/blender-addon/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1)
- 🎨 **Live 4K WebGPU Studio**: [livepbr.com/studio/](https://livepbr.com/studio/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1)
- 💬 **Material Requests & Feedback**: [livepbr.com/requests/](https://livepbr.com/requests/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1) · [GitHub Issues](https://github.com/transposet/livepbr-blender-extension/issues)

---

## Screenshots

| 3D Viewport & LivePBR N-Panel | Automatic Principled BSDF v4 / OpenPBR Nodes |
| :---: | :---: |
| ![3D Viewport Panel](docs/images/preview-1-viewport-panel.png) | ![Shader Editor Nodes](docs/images/preview-2-shader-nodes.png) |

### Blender Asset Browser & CC0 Metadata Registration
![Asset Browser Integration](docs/images/preview-3-asset-browser.png)

---

## Key Features

- **In-Viewport Library Browser**: Open `View3D / Shader Editor → Sidebar (N) → LivePBR` to search by keyword and filter across **22 material categories**, **12 perceptual dominant color families** (OKLab dual-color matching), and an **OpenPBR-only** toggle.
- **Calibrated Principled BSDF v4 & OpenPBR Node Builder**: Automatically wires calibrated sRGB / Non-Color image nodes, real-world UV scale (`physicalSizeMeters`), per-material physical relief displacement height (`displacementMeters`), Cycles OpenPBR calibrated `IOR` (`1.0–2.5`), `Thin Film` (`250–900 nm`), `Subsurface Radius`, `SSS Thickness`, and companion utility maps (`Curvature`, `EdgeMask`, `ColorID`, `HairID`, `RootTip`, `Flow`).
- **Auto-Updating Remote Repository & Offline Update Banner**: Subscribe directly via Blender 4.2+'s Remote Extension Repository (`https://livepbr.com/blender-extensions/index.json`) for native updates, plus a zero-extra-request version notice in the N-Panel & Preferences.
- **One-Click Asset Browser Integration**: Mark imported materials as native Blender Assets (on demand or automatically via Preferences) complete with CC0 1.0 license metadata, tags, and preview thumbnails.
- **Non-Blocking Async Downloads & Offline Cache**: Catalog sync, thumbnails, and 1K/2K ZIP extraction run in background threads with strict path-traversal protection; cached packs stay available offline.
- **Direct 4K WebGPU Studio Handoff**: Click **4K WebGPU Studio** on any material to tweak parameters, seeds, colors, or tiling locally on your browser GPU and export 4K 16-bit Blender PNG packs or custom `.sbsar` archives.
- **Native Multi-Language UI**: Follows Blender's interface locale automatically — **English**, **简体中文**, **繁體中文**, **日本語**, and **한국어** (using an isolated `LIVEPBR` translation context).

---

## Automatic Channel & Node Wiring

| LivePBR Maps | Color Space | Auto-Wired Blender Target |
| :--- | :--- | :--- |
| `BaseColor` + `AO` | `sRGB` / `Non-Color` | `Mix Color (Multiply 0.45)` → Principled BSDF `Base Color` |
| `NormalGL` (OpenGL Y-up) | `Non-Color` | `Normal Map (Tangent Space)` → Principled BSDF `Normal` |
| `Height` (16-bit PNG) | `Non-Color` | `Displacement (Midlevel = 0.5, calibrated physical relief height)` → `Material Output` Displacement |
| `Roughness`, `Metallic`, `Opacity` | `Non-Color` | Principled BSDF `Roughness` / `Metallic` / `Alpha` |
| `CoatWeight` / `Roughness` / `NormalGL` | `Non-Color` | Principled BSDF `Coat Weight`, `Coat Roughness` & `Coat Normal` |
| `FuzzWeight` / `Roughness` / `Color` | `Non-Color` / `sRGB` | Principled BSDF `Sheen Weight`, `Sheen Roughness` & `Sheen Tint` |
| `Anisotropy` / `Angle` / `SpecularIOR` | `Non-Color` | `Anisotropic`, `Anisotropic Rotation` & calibrated physical `IOR` (`1.0–2.5`) |
| `Transmission` / `Subsurface` / `Emissive` / `ThinFilm` | Mixed | `Transmission Weight`, `Subsurface Weight / Radius / Scale`, `Emission` & calibrated `Thin Film` (`250–900 nm`, Blender 4.3+) |
| `Curvature`, `EdgeMask`, `ColorID`, `Thickness`, `HairID`, `RootTip`, `Flow` | `Non-Color` / `sRGB` | Companion utility nodes (`SSS Thickness` → `Subsurface Scale`; wear, hair-card & masking workflows) |

---

## Installation (Blender 4.2+)

### Option A — Auto-Updating Remote Repository (Recommended)

1. Open **Edit → Preferences → Get Extensions → Repositories → + → Add Remote Repository**.
2. Enter URL: `https://livepbr.com/blender-extensions/index.json` (enable **Check for Updates on Startup**).
3. Search for **LivePBR** in **Get Extensions** and click **Install**. Future updates appear natively inside Blender.
4. Enable **Edit → Preferences → System → Network → Allow Online Access**, then press **`N`** in the 3D Viewport or Shader Editor → **LivePBR** → **Sync Catalog**.

### Option B — Manual Install from Disk

1. Download **`livepbr-blender-extension.zip`** from the [Latest Release](https://github.com/transposet/livepbr-blender-extension/releases/latest) (or [livepbr.com/blender-addon/](https://livepbr.com/blender-addon/?utm_source=github&utm_medium=readme&utm_campaign=blender_ext_v1)). Do **not** unzip it.
2. **Drag and drop** the `.zip` directly onto your Blender 4.2+ window — or go to **Edit → Preferences → Get Extensions → ▾ → Install from Disk…** and select the archive.
3. Enable **Edit → Preferences → System → Network → Allow Online Access** so Blender can fetch the public catalog JSON and CC0 texture ZIP packs on demand.
4. Press **`N`** in the 3D Viewport or Shader Editor, switch to the **LivePBR** tab, and click **Sync Catalog**.

> **Blender Extensions Platform**: This add-on has been submitted to [extensions.blender.org](https://extensions.blender.org/approval-queue/livepbr-materials/) for native one-click installation inside Blender's *Get Extensions* browser.

---

## Repository Structure

```text
livepbr-blender-extension/
├── livepbr_materials/           # Blender 4.2+ Extension package source (GPL-3.0-or-later)
│   ├── __init__.py              # N-Panel UI, async download managers, Asset Browser hooks
│   ├── blender_manifest.toml    # Official Blender 4.2+ extension manifest
│   ├── catalog_client.py        # Public JSON catalog fetcher, thumbnail & safe ZIP cache
│   ├── shader_builder.py        # Principled BSDF v4 & OpenPBR automatic shader graph builder
│   ├── translations.py          # Isolated LIVEPBR i18n dictionary (en / zh-Hans / zh-Hant / ja / ko)
│   ├── LICENSE                  # GNU GPL v3.0
│   └── README.md                # Bundled extension readme
└── docs/images/                 # Extension banner & Blender 5.2 interface screenshots
```

---

## Open Public Catalog JSON (For Community Engine Plugins)

Building an asset importer for **Godot 4**, **Unreal Engine 5**, **Unity**, or **Houdini**? This extension consumes LivePBR's open, CORS-enabled, zero-API-key catalog index:

```text
https://livepbr.com/data/blender-catalog.json
```

It exposes all 870+ CC0 materials with physical dimensions (`physicalSizeMeters`), calibrated relief heights (`displacementMeters`), perceptual dominant color families, channel lists, OpenPBR flags, and direct 1K/2K ZIP URLs.

---

## Privacy & Licensing

- **Zero Telemetry / Zero Login**: The extension only connects to `livepbr.com` and `cdn.livepbr.com` to fetch the read-only catalog JSON, thumbnails, and requested CC0 texture ZIP packs. No accounts, cookies, or personal data are collected.
- **Extension Code License**: Licensed under **`GPL-3.0-or-later`** (GNU General Public License v3.0 or later — see [`LICENSE`](LICENSE)).
- **Downloaded Material Assets**: Dedicated to the Public Domain under [**CC0 1.0 Universal**](https://creativecommons.org/publicdomain/zero/1.0/) — free for commercial and personal projects with zero attribution or seat limits.

---

## Disclaimer

*Blender, Unreal Engine, Unity, Godot, Three.js, glTF, OpenUSD, MaterialX, OpenPBR, Adobe, and Substance are trademarks or registered trademarks of their respective owners. LivePBR and Transpose are independent projects and are not affiliated with, endorsed by, or sponsored by any listed third-party vendor.*
