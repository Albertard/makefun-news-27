# "Sum up 27 November's world news in one image" (news-image-20261127).
# The front page for Friday 27 November 2026 lives in this repository
# as entry.png; this program just writes those exact bytes to the output
# directory. Python 3.13, standard library only, no network, fully
# deterministic: every run produces the same file.
#
# Local check: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
import os
import zlib
from pathlib import Path


def _check_chunk_chain(image):
    """Walk the PNG chunk chain and confirm the file is exactly the
    chain it claims to be: 8-byte signature, then length+type+data+CRC
    per chunk until the IEND chunk, with the total consumed bytes equal
    to the file size. Raises SystemExit on any inconsistency."""
    pos = 8  # past the 8-byte PNG signature
    seen_iend = False
    while pos < len(image):
        if pos + 8 > len(image):
            raise SystemExit("entry.png has a truncated chunk header")
        length = int.from_bytes(image[pos:pos + 4], "big")
        chunk_type = image[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(image):
            raise SystemExit(
                f"entry.png chunk {chunk_type.decode('latin-1')} overruns the file"
            )
        data = image[pos + 8:pos + 8 + length]
        crc = int.from_bytes(image[end - 4:end], "big")
        if zlib.crc32(chunk_type + data) & 0xFFFFFFFF != crc:
            raise SystemExit(
                f"entry.png chunk {chunk_type.decode('latin-1')} has a bad CRC"
            )
        pos = end
        if chunk_type == b"IEND":
            seen_iend = True
            break
    if not seen_iend:
        raise SystemExit("entry.png has no IEND chunk")
    if pos != len(image):
        raise SystemExit("entry.png has trailing bytes after the IEND chunk")


def main():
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
    # Validate dimensions from the IHDR chunk: signature (8 bytes) +
    # chunk length (4) + type "IHDR" (4) + width (4, big-endian) +
    # height (4).
    if len(image) < 33 or image[12:16] != b"IHDR":
        raise SystemExit("entry.png has no IHDR chunk")
    width = int.from_bytes(image[16:20], "big")
    height = int.from_bytes(image[20:24], "big")
    if (width, height) != (1024, 1024):
        raise SystemExit(f"entry.png is {width}x{height}, expected 1024x1024")
    # IHDR format bytes: bit depth must be 8 and the color type must be
    # 2 (truecolor RGB) or 6 (truecolor RGBA).
    bit_depth = image[24]
    color_type = image[25]
    if bit_depth != 8:
        raise SystemExit(f"entry.png has bit depth {bit_depth}, expected 8")
    if color_type not in (2, 6):
        raise SystemExit(f"entry.png has color type {color_type}, expected 2 or 6")
    # IHDR CRC32 check: the CRC covers the chunk type plus its 13 data
    # bytes and must match the 4 CRC bytes that follow the data.
    ihdr_data = image[16:29]
    ihdr_crc = int.from_bytes(image[29:33], "big")
    if zlib.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF != ihdr_crc:
        raise SystemExit("entry.png has a corrupt IHDR chunk (bad CRC)")
    # IEND trailer: the file must end with a 12-byte IEND chunk whose
    # length is 0, type is "IEND", and CRC matches the standard value.
    if len(image) < 45 or image[-12:-8] != b"\x00\x00\x00\x00" or image[-8:-4] != b"IEND":
        raise SystemExit("entry.png has no valid IEND trailer")
    if int.from_bytes(image[-4:], "big") != zlib.crc32(b"IEND") & 0xFFFFFFFF:
        raise SystemExit("entry.png has a corrupt IEND trailer (bad CRC)")
    # Full chunk-chain walk: every chunk's length, CRC and extent must
    # line up, and the chain must end exactly at the end of the file.
    _check_chunk_chain(image)
    os.makedirs(out_dir, exist_ok=True)
    out_path = Path(out_dir, "entry.png")
    out_path.write_bytes(image)
    # Verify the bytes on disk are exactly the source bytes before exiting.
    if out_path.read_bytes() != image:
        raise SystemExit("written entry.png does not match source bytes")


if __name__ == "__main__":
    main()
