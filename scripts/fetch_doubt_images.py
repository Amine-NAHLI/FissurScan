"""Download and curate 20 diverse, verified doubt-test images:
- 7 floues (diverse out-of-focus & motion-blur photos from Wikimedia Commons)
- 7 sans_beton (Poly Haven CC0 asphalt, ceramic/brick tiles, wood, bark, metal, grass/terrain — zero concrete!)
- 6 hors_sujet (diverse indoor/outdoor/nature/vehicles/objects from Wikimedia Commons)
"""

from __future__ import annotations

import csv
import json
import shutil
import subprocess
import urllib.parse
from pathlib import Path

from PIL import Image

UA = "FissurScanDatasetBuilder/1.0 (https://github.com/fissurscan-student-project)"


def curl_json(url: str) -> dict:
    out = subprocess.check_output(
        ["curl.exe", "-sSL", "-A", UA, "--max-time", "20", url]
    ).decode("utf-8")
    return json.loads(out)


def download_file(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.check_call(
            ["curl.exe", "-fsSL", "-A", UA, "--retry", "3", "--max-time", "30", "-o", str(dest), url]
        )
        with Image.open(dest) as im:
            im.verify()
        return True
    except Exception as exc:
        print(f"  WARN failed {url}: {exc}")
        if dest.exists():
            dest.unlink()
        return False


def fetch_wikimedia_from_category(category: str, limit: int = 30) -> list[dict]:
    cat_enc = urllib.parse.quote(category)
    url = (
        f"https://commons.wikimedia.org/w/api.php?action=query&generator=categorymembers"
        f"&gcmtitle={cat_enc}&gcmtype=file&gcmlimit={limit}"
        f"&prop=imageinfo&iiprop=url|extmetadata|mime|size&iiurlwidth=1280&format=json"
    )
    data = curl_json(url)
    pages = data.get("query", {}).get("pages", {})
    results = []
    seen_prefixes = set()
    for p in pages.values():
        title = p.get("title", "")
        prefix = title[:25]
        if prefix in seen_prefixes:
            continue
        infos = p.get("imageinfo", [])
        if not infos:
            continue
        info = infos[0]
        if info.get("mime", "") not in {"image/jpeg", "image/png"}:
            continue
        meta = info.get("extmetadata", {})
        lic = meta.get("LicenseShortName", {}).get("value", "Unknown")
        if not any(ok in lic.upper() for ok in ("CC0", "CC BY", "CC-BY", "PUBLIC DOMAIN")):
            continue
        dl_url = info.get("thumburl") or info.get("url")
        if not dl_url:
            continue
        seen_prefixes.add(prefix)
        results.append(
            {
                "title": title,
                "url": dl_url,
                "source_page": info.get("descriptionurl", ""),
                "license": lic,
            }
        )
    return results


def fetch_polyhaven_textures(category: str, count: int = 1) -> list[dict]:
    assets = curl_json(f"https://api.polyhaven.com/assets?t=textures&c={category}")
    picked = []
    for slug, meta in assets.items():
        cats = [c.lower() for c in meta.get("categories", [])]
        tags = [t.lower() for t in meta.get("tags", [])]
        if any("concrete" in x or "cement" in x or "plaster" in x for x in cats + tags):
            continue
        files = curl_json(f"https://api.polyhaven.com/files/{slug}")
        diff = files.get("Diffuse") or files.get("albedo") or {}
        one_k = diff.get("1k", {})
        fmt = one_k.get("jpg") or one_k.get("png")
        if not fmt:
            continue
        picked.append(
            {
                "title": f"PolyHaven_{slug}",
                "url": fmt["url"],
                "source_page": f"https://polyhaven.com/a/{slug}",
                "license": "CC0 1.0",
            }
        )
        if len(picked) >= count:
            break
    return picked


def main() -> None:
    out_root = Path("data/processed/doubt_20")
    if out_root.exists():
        shutil.rmtree(out_root)
    manifest_path = Path("data/manifests/doubt_20_manifest.csv")
    rows: list[dict[str, str]] = []

    # 1. Floues (7 diverse images: out-of-focus + motion blur)
    blur_candidates = fetch_wikimedia_from_category("Category:Out-of-focus_photography", limit=20)[:4]
    blur_candidates += fetch_wikimedia_from_category("Category:Bokeh", limit=20)[:4]
    blur_candidates += fetch_wikimedia_from_category("Category:Motion_blur", limit=40)[:8]
    saved = 0
    for item in blur_candidates:
        if saved >= 7:
            break
        ext = ".png" if item["url"].lower().endswith(".png") else ".jpg"
        dest = out_root / "floues" / f"floue_{saved+1:02d}{ext}"
        if download_file(item["url"], dest):
            saved += 1
            rows.append(
                {
                    "category": "floues",
                    "filename": dest.name,
                    "source": "Wikimedia Commons",
                    "source_url": item["source_page"],
                    "license": item["license"],
                    "rel_path": str(dest).replace("\\", "/"),
                }
            )
    print(f"Saved floues: {saved}/7")

    # 2. Sans beton (7 diverse CC0 materials: asphalt, wood, fabric, bark, metal, grass/terrain)
    sans_candidates = []
    for cat, n in [("asphalt", 2), ("wood", 1), ("fabric", 1), ("bark", 1), ("metal", 1), ("terrain", 1)]:
        sans_candidates.extend(fetch_polyhaven_textures(cat, count=n))

    saved = 0
    for item in sans_candidates:
        if saved >= 7:
            break
        ext = ".png" if item["url"].lower().endswith(".png") else ".jpg"
        dest = out_root / "sans_beton" / f"sans_beton_{saved+1:02d}{ext}"
        if download_file(item["url"], dest):
            saved += 1
            rows.append(
                {
                    "category": "sans_beton",
                    "filename": dest.name,
                    "source": "Poly Haven",
                    "source_url": item["source_page"],
                    "license": item["license"],
                    "rel_path": str(dest).replace("\\", "/"),
                }
            )
    print(f"Saved sans_beton: {saved}/7")

    # 3. Hors sujet (6 diverse real scenes: trees, office desks, cats, cars)
    ood_candidates = []
    for cat in ("Category:Trees", "Category:Office_desks", "Category:Cats", "Category:Cars"):
        ood_candidates.extend(fetch_wikimedia_from_category(cat, limit=8)[:2])

    saved = 0
    for item in ood_candidates:
        if saved >= 6:
            break
        ext = ".png" if item["url"].lower().endswith(".png") else ".jpg"
        dest = out_root / "hors_sujet" / f"hors_sujet_{saved+1:02d}{ext}"
        if download_file(item["url"], dest):
            saved += 1
            rows.append(
                {
                    "category": "hors_sujet",
                    "filename": dest.name,
                    "source": "Wikimedia Commons",
                    "source_url": item["source_page"],
                    "license": item["license"],
                    "rel_path": str(dest).replace("\\", "/"),
                }
            )
    print(f"Saved hors_sujet: {saved}/6")

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["category", "filename", "source", "source_url", "license", "rel_path"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"Total doubt_20 images saved: {len(rows)} -> {manifest_path}")


if __name__ == "__main__":
    main()
