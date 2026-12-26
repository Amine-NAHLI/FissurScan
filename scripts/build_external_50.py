"""Assemble and curate the 50 external test images across all 6 FissurScan classes:
- tablier_fissure (9)
- tablier_non_fissure (9)
- mur_fissure (8)
- mur_non_fissure (8)
- chaussee_fissuree (8)
- chaussee_non_fissuree (8)
Total = 50 full-scene images (distinct from SDNET2018, <= 10 MB each per F1).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import subprocess
import urllib.parse
import zipfile
from pathlib import Path

from PIL import Image

UA = "FissurScanDatasetBuilder/1.0 (https://github.com/fissurscan-student-project)"

WIKIMEDIA_PICKS = {
    "mur_non_fissure": [
        "File:Beilstein - Billensbach - Friedhof - Aussegnungshalle - Betontextur (RQCE7722).jpg",
        "File:Beilstein - Billensbach - Friedhof - Aussegnungshalle - Eckdetail (RQCE7724).jpg",
        "File:Béton01.JPG",
        "File:Béton02.JPG",
        "File:Conference Pavilion Ando Tadao Vitra Campus Spring 2023 07.jpg",
        "File:Concrete texture.jpg",
        "File:Concrete surface.jpg",
        "File:Concrete shadow (17388255682).jpg",
    ],
    "chaussee_fissuree": [
        "File:2017-09-05 10 53 35 Large crack in very old concrete sidewalk along Theresa Street in Ewing Township, Mercer County, New Jersey.jpg",
        "File:Acera quebrada de concreto no reparada en Maracay, Venezuela.jpg",
        "File:2017-09-05 18 22 55 Concrete driveway severely cracked and buckled by tree roots along Glen Mawr Drive in Ewing Township, Mercer County, New Jersey.jpg",
        "File:2017-09-05 18 23 12 Concrete driveway severely cracked and buckled by tree roots along Glen Mawr Drive in Ewing Township, Mercer County, New Jersey.jpg",
        "File:2023-04-26 14 26 46 60-year old concrete driveway severely cracked and buckled along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2026-03-30 15 27 54 Recently buckled concrete sidewalk (likely due to heavy equipment) along Lochatong Road in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2026-03-30 15 28 08 Recently buckled concrete sidewalk (likely due to heavy equipment) along Lochatong Road in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:Concrete agrigate path detail, Wanstead & Snaresbrook CC, London 01.jpg",
    ],
    "chaussee_non_fissuree": [
        "File:2022-08-12 19 04 22 A cement driveway after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-12 19 04 36 A cement driveway after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-12 19 05 12 A cement driveway after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-12 19 05 58 A cement sidewalk after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-12 19 06 18 A cement sidewalk after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-21 11 27 14 A cement sidewalk after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:2022-08-21 11 27 52 A cement sidewalk after being edged along Aquetong Lane in the Mountainview section of Ewing Township, Mercer County, New Jersey.jpg",
        "File:Concrete agrigate path detail, Wanstead & Snaresbrook CC, London 02.jpg",
    ],
}


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def fetch_wikimedia_file(title: str, dest: Path) -> dict[str, str]:
    url = (
        "https://commons.wikimedia.org/w/api.php?action=query"
        f"&titles={urllib.parse.quote(title)}"
        "&prop=imageinfo&iiprop=url|extmetadata|mime|size&iiurlwidth=1600&format=json"
    )
    data = json.loads(
        subprocess.check_output(["curl.exe", "-sSL", "-A", UA, "--max-time", "20", url]).decode("utf-8")
    )
    pages = list(data.get("query", {}).get("pages", {}).values())
    if not pages or "imageinfo" not in pages[0]:
        raise RuntimeError(f"Wikimedia metadata missing for {title}")
    info = pages[0]["imageinfo"][0]
    dl_url = info.get("thumburl") or info["url"]
    lic = info.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "Unknown")
    src_page = info.get("descriptionurl", "")
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(
        ["curl.exe", "-fsSL", "-A", UA, "--retry", "3", "--max-time", "30", "-o", str(dest), dl_url]
    )
    with Image.open(dest) as im:
        w, h = im.size
    return {
        "source": "Wikimedia Commons",
        "source_url": src_page,
        "license": lic,
        "resolution": f"{w}x{h}",
    }


def save_image_bytes(raw_bytes: bytes, dest: Path, max_bytes: int = 9_500_000) -> str:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if len(raw_bytes) <= max_bytes:
        dest.write_bytes(raw_bytes)
        with Image.open(dest) as im:
            return f"{im.width}x{im.height}"
    # Downscale gently only if exceeding F1 10 MB cap
    with Image.open(io.BytesIO(raw_bytes)) as im:
        im = im.convert("RGB")
        im.thumbnail((2560, 2560))
        im.save(dest, format="JPEG", quality=92)
        return f"{im.width}x{im.height}"


def main() -> None:
    out_root = Path("data/processed/external_50")
    if out_root.exists():
        shutil.rmtree(out_root)

    rows: list[dict[str, str]] = []

    # 1. Wikimedia Commons curated sets
    for cls_label, titles in WIKIMEDIA_PICKS.items():
        for idx, title in enumerate(titles, start=1):
            dest = out_root / cls_label / f"{cls_label}_{idx:02d}.jpg"
            meta = fetch_wikimedia_file(title, dest)
            raw = dest.read_bytes()
            rows.append(
                {
                    "class_label": cls_label,
                    "filename": dest.name,
                    "source": meta["source"],
                    "source_url": meta["source_url"],
                    "license": meta["license"],
                    "resolution": meta["resolution"],
                    "size_kb": f"{len(raw)/1024:.1f}",
                    "md5": md5_bytes(raw),
                    "rel_path": str(dest).replace("\\", "/"),
                }
            )
        print(f"Populated Wikimedia {cls_label}: {len(titles)}")

    # 2. HU_InfraCracks_v4 -> mur_fissure (8 distinct wall crack records CR0129..CR0136)
    hu_zip = zipfile.ZipFile("data/raw/external/HU_InfraCracks_v4.zip")
    hu_records = [n for n in sorted(hu_zip.namelist()) if n.endswith(".zip")]
    for idx, rec_zip_name in enumerate(hu_records[:8], start=1):
        inner = zipfile.ZipFile(io.BytesIO(hu_zip.read(rec_zip_name)))
        jpgs = sorted(n for n in inner.namelist() if n.lower().endswith(".jpg"))
        preferred = [n for n in jpgs if "Medium_1m_0deg" in n] or [n for n in jpgs if "Close_30cm_0deg" in n] or jpgs
        raw = inner.read(preferred[0])
        dest = out_root / "mur_fissure" / f"mur_fissure_{idx:02d}.jpg"
        res = save_image_bytes(raw, dest)
        rows.append(
            {
                "class_label": "mur_fissure",
                "filename": dest.name,
                "source": "HU Infrastructure Cracks v4.0",
                "source_url": "https://doi.org/10.5281/zenodo.23000217",
                "license": "CC BY 4.0",
                "resolution": res,
                "size_kb": f"{dest.stat().st_size/1024:.1f}",
                "md5": md5_bytes(dest.read_bytes()),
                "rel_path": str(dest).replace("\\", "/"),
            }
        )
    print("Populated HU_InfraCracks_v4 mur_fissure: 8")

    # 3. BD5_det_test -> tablier_fissure (9) + tablier_non_fissure (6)
    bd5_zip = zipfile.ZipFile("data/raw/external/BD5_det_test.zip")
    crack_stems = []
    uncracked_stems = []
    for n in sorted(bd5_zip.namelist()):
        if not (n.startswith("det/labels/test/") and n.endswith(".txt")):
            continue
        stem = Path(n).stem
        txt = bd5_zip.read(n).decode("utf-8").strip()
        cls_ids = {int(line.split()[0]) for line in txt.splitlines() if line.strip()}
        if cls_ids == {0}:
            crack_stems.append(stem)
        elif cls_ids == set() or cls_ids == {4}:
            uncracked_stems.append((stem, "empty" if not cls_ids else "weathering"))

    # Pick 9 high-res tablier_fissure
    picked_cracked = 0
    for stem in crack_stems:
        if picked_cracked >= 9:
            break
        raw = bd5_zip.read(f"det/images/test/{stem}.jpg")
        with Image.open(io.BytesIO(raw)) as im:
            if min(im.size) < 512:
                continue
        picked_cracked += 1
        dest = out_root / "tablier_fissure" / f"tablier_fissure_{picked_cracked:02d}.jpg"
        res = save_image_bytes(raw, dest)
        rows.append(
            {
                "class_label": "tablier_fissure",
                "filename": dest.name,
                "source": "BD5 (Zenodo 22929277 / dacl10k)",
                "source_url": "https://doi.org/10.5281/zenodo.22929277",
                "license": "CC BY 4.0",
                "resolution": res,
                "size_kb": f"{dest.stat().st_size/1024:.1f}",
                "md5": md5_bytes(dest.read_bytes()),
                "rel_path": str(dest).replace("\\", "/"),
            }
        )
    print(f"Populated BD5 tablier_fissure: {picked_cracked}")

    # Pick 9 visually verified clean concrete bridge decks/undersides from BD5_det_test
    verified_uncracked_stems = [
        "dacl10k_v2_validation_0010",
        "dacl10k_v2_validation_0027",
        "dacl10k_v2_validation_0032",
        "dacl10k_v2_validation_0033",
        "dacl10k_v2_validation_0043",
        "dacl10k_v2_validation_0147",
        "dacl10k_v2_validation_0155",
        "dacl10k_v2_validation_0157",
        "dacl10k_v2_validation_0161",
    ]
    for idx, stem in enumerate(verified_uncracked_stems, start=1):
        raw = bd5_zip.read(f"det/images/test/{stem}.jpg")
        dest = out_root / "tablier_non_fissure" / f"tablier_non_fissure_{idx:02d}.jpg"
        res = save_image_bytes(raw, dest)
        rows.append(
            {
                "class_label": "tablier_non_fissure",
                "filename": dest.name,
                "source": "BD5 (verified clean concrete bridge, Zenodo 22929277)",
                "source_url": "https://doi.org/10.5281/zenodo.22929277",
                "license": "CC BY 4.0",
                "resolution": res,
                "size_kb": f"{dest.stat().st_size/1024:.1f}",
                "md5": md5_bytes(dest.read_bytes()),
                "rel_path": str(dest).replace("\\", "/"),
            }
        )
    print(f"Populated BD5 tablier_non_fissure: {len(verified_uncracked_stems)}")

    manifest_path = Path("data/manifests/external_50_manifest.csv")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "class_label",
                "filename",
                "source",
                "source_url",
                "license",
                "resolution",
                "size_kb",
                "md5",
                "rel_path",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"Total external_50 images saved: {len(rows)} -> {manifest_path}")


if __name__ == "__main__":
    main()
