"""Make upright cover candidates for a sideways walker Reel.

    python neverplaces/tools/covers.py neverplaces/reels/01 [world-name]

Without a world name: writes covers/<world>.jpg for every image in
<reel>/worlds/ plus covers/sheet.jpg to pick from. With one (e.g.
03-underwater): writes <reel>/cover.jpg from that world. Each cover is the
center 9:16 crop of the 16:9 world image (the walker sits in the middle),
1080x1920, JPEG q95. TikTok's profile grid shows the middle 3:4 of it.
"""
import sys
from pathlib import Path

from PIL import Image


def cover(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    cw = int(h * 9 / 16)
    x0 = (w - cw) // 2
    return im.crop((x0, 0, x0 + cw, h)).resize((1080, 1920), Image.LANCZOS)


def main(reel: Path, world: str | None) -> None:
    if world:
        cover(reel / "worlds" / f"{world}.jpg").save(reel / "cover.jpg", quality=95)
        print(reel / "cover.jpg")
        return
    out = reel / "covers"
    out.mkdir(exist_ok=True)
    worlds = sorted((reel / "worlds").glob("*.jpg"))
    sheet = Image.new("RGB", (270 * len(worlds), 480))
    for i, path in enumerate(worlds):
        c = cover(path)
        c.save(out / path.name, quality=95)
        sheet.paste(c.resize((270, 480)), (i * 270, 0))
    sheet.save(out / "sheet.jpg")
    print(out / "sheet.jpg")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
