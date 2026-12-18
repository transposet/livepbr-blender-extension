# SPDX-License-Identifier: GPL-3.0-or-later
"""HTTP catalog client, safe ZIP extractor, and channel map discovery for LivePBR."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

DEFAULT_CATALOG_URL = "https://livepbr.com/data/blender-catalog.json"
DEFAULT_ADDON_PAGE_URL = "https://livepbr.com/blender-addon/"
ALLOWED_DOWNLOAD_HOSTS = frozenset({"livepbr.com", "www.livepbr.com", "cdn.livepbr.com"})


def get_installed_version() -> str:
    """Read the extension version from blender_manifest.toml (single source of truth)."""
    manifest_path = Path(__file__).resolve().parent / "blender_manifest.toml"
    try:
        raw = manifest_path.read_text(encoding="utf-8")
        m = re.search(r'^version\s*=\s*"([^"]+)"', raw, re.MULTILINE)
        if m:
            return m.group(1).strip()
    except OSError:
        pass
    return "1.1.0"


EXTENSION_VERSION = get_installed_version()
USER_AGENT = f"LivePBR-Blender-Extension/{EXTENSION_VERSION} (+{DEFAULT_ADDON_PAGE_URL})"

CATALOG_CACHE_TTL_SEC = 86_400  # 24 hours
MAX_ZIP_ENTRIES = 64
MAX_ZIP_TOTAL_BYTES = 256 * 1024 * 1024  # 256 MB uncompressed safety cap
SAFE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,119}$")

# Exact suffix -> canonical PBR channel key matching LivePBR's 23 baked PNG outputs
CHANNEL_SUFFIX_MAP: dict[str, str] = {
    "basecolor": "base_color",
    "albedo": "base_color",
    "diffuse": "base_color",
    "ao": "ao",
    "ambientocclusion": "ao",
    "metallic": "metallic",
    "metalness": "metallic",
    "roughness": "roughness",
    "normalgl": "normal",
    "normal": "normal",
    "height": "height",
    "displacement": "height",
    "opacity": "opacity",
    "alpha": "opacity",
    "emissive": "emissive",
    "emission": "emissive",
    "coatweight": "coat_weight",
    "coatroughness": "coat_roughness",
    "coatnormalgl": "coat_normal",
    "coatnormal": "coat_normal",
    "coatcolor": "coat_color",
    "fuzzweight": "fuzz_weight",
    "sheenweight": "fuzz_weight",
    "fuzzroughness": "fuzz_roughness",
    "sheenroughness": "fuzz_roughness",
    "fuzzcolor": "fuzz_color",
    "sheencolor": "fuzz_color",
    "anisotropy": "anisotropy",
    "anisotropyangle": "anisotropy_angle",
    "subsurfaceweight": "subsurface_weight",
    "subsurfacecolor": "subsurface_color",
    "transmissionweight": "transmission_weight",
    "transmissioncolor": "transmission_color",
    "specularior": "specular_ior",
    "thinfilmweight": "thin_film_weight",
    "thinfilmthickness": "thin_film_thickness",
    "curvature": "curvature",
    "edgemask": "edge_mask",
    "lineart": "edge_mask",
    "thickness": "thickness",
    "colorid": "material_id",
    "materialid": "material_id",
    "hairid": "hair_id",
    "hair_id": "hair_id",
    "roottip": "root_tip",
    "root_tip": "root_tip",
    "flow": "flow",
    "flowmap": "flow",
}

VALID_IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".webp", ".exr", ".tif", ".tiff"})


def is_allowed_url(url: str, extra_hosts: frozenset[str] = frozenset()) -> bool:
    """Ensure every fetched URL uses HTTPS on an allowed LivePBR host."""
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return False
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    return host in ALLOWED_DOWNLOAD_HOSTS or host in extra_hosts


def parse_semver(version: str) -> tuple[int, int, int]:
    """Parse a semantic version string such as '1.1.0' into a comparable (major, minor, patch) tuple."""
    clean = (version or "").strip().lstrip("vV")
    m = re.match(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?", clean)
    if not m:
        return (0, 0, 0)
    return (
        int(m.group(1) or 0),
        int(m.group(2) or 0),
        int(m.group(3) or 0),
    )


def check_catalog_extension_update(
    catalog: dict[str, Any] | None,
    installed_version: str = EXTENSION_VERSION,
) -> dict[str, str] | None:
    """Check optional `extension` metadata inside blender-catalog.json for a newer release.

    Strictly offline comparison on the already-fetched catalog payload (zero extra network requests).
    """
    if not isinstance(catalog, dict):
        return None
    ext = catalog.get("extension")
    if not isinstance(ext, dict):
        return None
    latest_ver = str(ext.get("version") or "").strip()
    if not latest_ver:
        return None
    if parse_semver(latest_ver) <= parse_semver(installed_version):
        return None
    raw_url = str(ext.get("downloadPageUrl") or DEFAULT_ADDON_PAGE_URL).strip()
    page_url = raw_url if is_allowed_url(raw_url) else DEFAULT_ADDON_PAGE_URL
    return {
        "version": latest_ver,
        "downloadPageUrl": page_url,
    }


def sanitize_slug(slug: str) -> str:
    """Validate and return a safe material slug suitable for local cache folders."""
    clean = (slug or "").strip().lower()
    if not SAFE_SLUG_RE.match(clean):
        raise ValueError(f"Unsafe material slug: {slug!r}")
    return clean


class _AllowedHostRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Allow HTTP redirects only to trusted LivePBR HTTPS hosts."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        if not is_allowed_url(resolved):
            raise ValueError(f"Blocked untrusted redirect URL: {resolved}")
        return super().redirect_request(req, fp, code, msg, headers, resolved)


_HTTP_OPENER = urllib.request.build_opener(_AllowedHostRedirectHandler())


def _http_get_bytes(url: str, timeout: float = 30.0) -> bytes:
    if not is_allowed_url(url):
        raise ValueError(f"Blocked untrusted URL: {url}")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, application/zip, image/*, */*",
        },
        method="GET",
    )
    with _HTTP_OPENER.open(req, timeout=timeout) as resp:
        return resp.read()


def load_cached_catalog(cache_root: Path) -> dict[str, Any] | None:
    """Load the previously cached LivePBR catalog JSON from disk, if present."""
    catalog_file = cache_root / "blender-catalog.json"
    if not catalog_file.is_file():
        return None
    try:
        data = json.loads(catalog_file.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("materials"), list):
            return data
    except (OSError, json.JSONDecodeError):
        return None
    return None


def is_catalog_cache_fresh(cache_root: Path, ttl_sec: int = CATALOG_CACHE_TTL_SEC) -> bool:
    catalog_file = cache_root / "blender-catalog.json"
    if not catalog_file.is_file():
        return False
    age = time.time() - catalog_file.stat().st_mtime
    return 0 <= age < ttl_sec


def fetch_catalog(
    cache_root: Path,
    catalog_url: str = DEFAULT_CATALOG_URL,
    force_refresh: bool = False,
    allow_online: bool = True,
) -> dict[str, Any]:
    """Return LivePBR catalog JSON, using disk cache when fresh or offline."""
    cache_root.mkdir(parents=True, exist_ok=True)
    cached = load_cached_catalog(cache_root)

    if cached is not None and (not force_refresh and is_catalog_cache_fresh(cache_root)):
        return cached

    if not allow_online:
        if cached is not None:
            return cached
        raise RuntimeError(
            "Online access is disabled in Blender Preferences (System -> Network -> Allow Online Access) "
            "and no offline LivePBR catalog cache was found."
        )

    try:
        raw = _http_get_bytes(catalog_url, timeout=25.0)
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict) or not isinstance(parsed.get("materials"), list):
            raise ValueError("Invalid LivePBR catalog payload")
        tmp_path = cache_root / "blender-catalog.json.tmp"
        target_path = cache_root / "blender-catalog.json"
        tmp_path.write_bytes(raw)
        os.replace(tmp_path, target_path)
        return parsed
    except Exception:
        if cached is not None:
            return cached
        raise


def get_material_cache_dir(cache_root: Path, slug: str, resolution: str) -> Path:
    safe_slug = sanitize_slug(slug)
    res_clean = "2k" if str(resolution).lower() == "2k" else "1k"
    return cache_root / "materials" / safe_slug / res_clean


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Extract a ZIP archive while strictly rejecting path traversal, symlinks, or zip bombs."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    extracted: list[Path] = []
    total_bytes = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise ValueError(f"Archive contains too many entries ({len(infos)} > {MAX_ZIP_ENTRIES})")

        for info in infos:
            if info.is_dir():
                continue
            # Reject Unix symlink entries (mode 0o120000)
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode == 0o120000:
                raise ValueError(f"Refusing symlink inside archive: {info.filename}")

            normalized = info.filename.replace("\\", "/").lstrip("/")
            if not normalized or normalized.startswith("../") or "/../" in normalized:
                raise ValueError(f"Refusing unsafe archive path: {info.filename}")

            # Flatten nested subdirs safely to basename while checking resolved target
            target_name = Path(normalized).name
            if not target_name or target_name in (".", ".."):
                continue

            total_bytes += max(0, info.file_size)
            if total_bytes > MAX_ZIP_TOTAL_BYTES:
                raise ValueError("Archive exceeds maximum uncompressed size safety limit")

            target_path = (dest_dir / target_name).resolve()
            if dest_resolved not in target_path.parents:
                raise ValueError(f"Archive entry escapes target directory: {info.filename}")

            with zf.open(info, "r") as src, target_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(target_path)

    return extracted


def download_and_extract_material(
    cache_root: Path,
    material: dict[str, Any],
    resolution: str = "2k",
    allow_online: bool = True,
    force_redownload: bool = False,
) -> Path:
    """Ensure the requested 1K/2K LivePBR texture pack is extracted on disk and return its folder."""
    slug = sanitize_slug(str(material.get("slug", "")))
    downloads = material.get("downloads") or {}
    res_key = "2k" if str(resolution).lower() == "2k" else "1k"
    if res_key not in downloads:
        res_key = "1k" if "1k" in downloads else "2k"

    entry = downloads.get(res_key)
    if not isinstance(entry, dict) or not entry.get("url"):
        raise ValueError(f"No pre-baked {res_key.upper()} download available for {slug}")

    target_dir = get_material_cache_dir(cache_root, slug, res_key)
    if not force_redownload and target_dir.is_dir():
        existing_maps = discover_texture_maps(target_dir)
        if existing_maps:
            return target_dir

    if not allow_online:
        raise RuntimeError(
            f"Material '{slug}' is not cached locally and Blender Online Access is disabled."
        )

    url = str(entry["url"])
    raw_zip = _http_get_bytes(url, timeout=60.0)

    tmp_dir = cache_root / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_zip = tmp_dir / f"{slug}_{res_key}.zip.part"
    try:
        tmp_zip.write_bytes(raw_zip)
        safe_extract_zip(tmp_zip, target_dir)
    finally:
        if tmp_zip.exists():
            try:
                tmp_zip.unlink()
            except OSError:
                pass

    return target_dir


def ensure_thumbnail_cached(
    cache_root: Path,
    slug: str,
    thumb_url: str | None,
    allow_online: bool = True,
) -> Path | None:
    """Download and cache a material thumbnail locally for Asset Browser / UI previews."""
    if not thumb_url or not is_allowed_url(thumb_url):
        return None
    safe_slug = sanitize_slug(slug)
    ext = Path(urllib.parse.urlparse(thumb_url).path).suffix.lower()
    if ext not in VALID_IMAGE_EXTS:
        ext = ".webp"
    thumb_dir = cache_root / "thumbs"
    thumb_dir.mkdir(parents=True, exist_ok=True)
    dest = thumb_dir / f"{safe_slug}{ext}"
    if dest.is_file() and dest.stat().st_size > 128:
        return dest
    if not allow_online:
        return None
    try:
        raw = _http_get_bytes(thumb_url, timeout=15.0)
        tmp = thumb_dir / f"{safe_slug}{ext}.tmp"
        tmp.write_bytes(raw)
        os.replace(tmp, dest)
        return dest
    except Exception:
        return None


def discover_texture_maps(material_dir: Path) -> dict[str, Path]:
    """Inspect an extracted LivePBR texture folder and map canonical PBR channels to PNG paths."""
    maps: dict[str, Path] = {}
    if not material_dir.is_dir():
        return maps

    for path in sorted(material_dir.iterdir()):
        if not path.is_file() or path.suffix.lower() not in VALID_IMAGE_EXTS:
            continue
        stem = path.stem
        token = stem.rsplit("_", 1)[-1] if "_" in stem else stem
        norm_token = re.sub(r"[^a-z0-9]+", "", token.lower())
        channel = CHANNEL_SUFFIX_MAP.get(norm_token)
        if channel and channel not in maps:
            maps[channel] = path

    return maps


def filter_materials(
    materials: list[dict[str, Any]],
    query: str = "",
    category: str = "all",
    color_family: str = "all",
    openpbr_only: bool = False,
) -> list[dict[str, Any]]:
    """Filter LivePBR catalog entries by search tokens, category, perceptual color, and OpenPBR flag."""
    tokens = [t for t in re.split(r"[\s,/_-]+", (query or "").strip().lower()) if t]
    cat_clean = (category or "all").strip().lower()
    col_clean = (color_family or "all").strip().lower()

    results: list[dict[str, Any]] = []
    for item in materials:
        if cat_clean != "all" and str(item.get("category", "")).lower() != cat_clean:
            continue
        if col_clean != "all":
            prim = str(item.get("colorFamily", "")).lower()
            sec = str(item.get("secondaryColorFamily", "")).lower()
            if prim != col_clean and sec != col_clean:
                continue
        if openpbr_only and not bool(item.get("hasOpenPbr")):
            continue
        if tokens:
            tags = " ".join(str(t) for t in (item.get("tags") or []))
            hay = " ".join(
                [
                    str(item.get("title", "")),
                    str(item.get("slug", "")),
                    str(item.get("category", "")),
                    str(item.get("subCategory", "")),
                    str(item.get("style", "")),
                    str(item.get("colorFamily", "")),
                    str(item.get("secondaryColorFamily", "")),
                    tags,
                ]
            ).lower()
            if not all(tok in hay for tok in tokens):
                continue
        results.append(item)

    return results
