from pathlib import Path
from PIL import Image
from io import BytesIO

# Preserve original pixels, including QR modules and transparency.
for name in ("gym-log-logo.png", "assets-gymlog247-qr.png", "doblejota-logo.png"):
    path = Path(name)
    old = path.read_bytes()
    with Image.open(BytesIO(old)) as original:
        original.load()
        buf = BytesIO()
        original.save(buf, format="PNG", optimize=True, compress_level=9)
        candidate = buf.getvalue()
        with Image.open(BytesIO(candidate)) as result:
            assert original.size == result.size
            assert original.convert("RGBA").tobytes() == result.convert("RGBA").tobytes()
        if len(candidate) < len(old):
            path.write_bytes(candidate)
        print(f"{name}: {len(old)} -> {path.stat().st_size} bytes")
