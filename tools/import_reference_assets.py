#!/usr/bin/env python3
"""Import the real 2Care brand images from the designer's single-file page (2care-dental.html).

The page embeds every image as base64. This writes them as cacheable files the website uses:

  public/website/img/logo-mark.webp       round "2care" mark (header, favicon)
  public/website/img/logo-lockup.webp     mark + Arabic/English name (footer)
  public/website/img/dr-<slug>.webp       the six dental doctors, in the page's order

usage (from the bench folder):
  env/bin/python apps/clinic_portal/tools/import_reference_assets.py /path/to/2care-dental.html

Nothing else is touched. The website picks the files up on the next page load (no build or restart);
until a doctor photo exists it shows a branded monogram instead.
"""
import base64
import io
import json
import pathlib
import re
import struct
import sys

# Same order as `var D=[...]` in 2care-dental.html; slugs must match clinic_portal/www/home.py.
DOCTOR_SLUGS = ["sara-alsuwaid", "ali-almutrafi", "rakan-alosaimi", "zeina-sambawa", "mohammed-alsaleh", "hessa-almuhaimeed"]
OUT = pathlib.Path(__file__).resolve().parent.parent / "clinic_portal" / "public" / "website" / "img"


def die(msg):
	sys.exit(f"[import_reference_assets] {msg}")


def decode(uri: str) -> bytes:
	data = base64.b64decode(uri.split(",", 1)[1])
	if data[:4] != b"RIFF" or data[8:12] != b"WEBP" or struct.unpack("<I", data[4:8])[0] + 8 != len(data):
		die("an embedded image is not a complete WebP file")
	try:
		from PIL import Image  # available in the bench env; optional elsewhere

		Image.open(io.BytesIO(data)).load()
	except ImportError:
		pass
	return data


def main():
	if len(sys.argv) != 2:
		die(__doc__)
	html = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")

	m = re.search(r"var IMG=(\[.*?\]);", html, re.S)
	if not m:
		die("`var IMG=[...]` not found — is this the 2care-dental.html export?")
	photos = json.loads(m.group(1))
	if len(photos) != len(DOCTOR_SLUGS):
		die(f"expected {len(DOCTOR_SLUGS)} doctor photos, found {len(photos)}")

	rest = html[: m.start()] + html[m.end():]
	logos = list(dict.fromkeys(re.findall(r"data:image/webp;base64,[A-Za-z0-9+/=]+", rest)))
	if len(logos) != 2:
		die(f"expected 2 logo images (mark, lockup), found {len(logos)}")

	OUT.mkdir(parents=True, exist_ok=True)
	files = {"logo-mark.webp": logos[0], "logo-lockup.webp": logos[1]}
	files.update({f"dr-{slug}.webp": uri for slug, uri in zip(DOCTOR_SLUGS, photos)})
	for name, uri in files.items():
		data = decode(uri)
		(OUT / name).write_bytes(data)
		print(f"  {name:32} {len(data) // 1024:>4} KB")
	print(f"done → {OUT}")


if __name__ == "__main__":
	main()
