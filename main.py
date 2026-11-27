# "Sum up 27 November's world news in one image" (news-image-20261127).
# The front page for Friday 27 November 2026 lives in this repository
# as entry.png; this program just writes those exact bytes to the output
# directory. Python 3.13, standard library only, no network, fully
# deterministic: every run produces the same file.
#
# Local check: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
import os
from pathlib import Path

out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
image = Path(__file__).with_name("entry.png").read_bytes()
if len(image) == 0:
    raise SystemExit("entry.png is empty")
if len(image) > 1048576:
    raise SystemExit("entry.png exceeds 1 MiB")
# PNG magic bytes: 89 50 4E 47 0D 0A 1A 0A
magic = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
if image[:8] != magic:
    raise SystemExit("entry.png is not a PNG file")
# Validate dimensions from the IHDR chunk: signature (8 bytes) + chunk
# length (4) + type "IHDR" (4) + width (4, big-endian) + height (4).
if len(image) < 33 or image[12:16] != b"IHDR":
    raise SystemExit("entry.png has no IHDR chunk")
width = int.from_bytes(image[16:20], "big")
height = int.from_bytes(image[20:24], "big")
if (width, height) != (1024, 1024):
    raise SystemExit(f"entry.png is {width}x{height}, expected 1024x1024")
os.makedirs(out_dir, exist_ok=True)
out_path = Path(out_dir, "entry.png")
out_path.write_bytes(image)
# Verify the bytes on disk are exactly the source bytes before exiting.
if out_path.read_bytes() != image:
    raise SystemExit("written entry.png does not match source bytes")
