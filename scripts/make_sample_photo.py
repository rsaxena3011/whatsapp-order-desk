"""Render the case-03 handwritten list as a sample photo.

The list is Roman Hindi, the way these orders actually arrive on
WhatsApp. This image is synthetic (clean rendered text, not a real
handwritten note): it exists so the OCR path runs end to end before
the demo video. Replace it with a real photo of a handwritten list
for the video; the ground-truth text lives in orderdesk/cases.py.
"""

import os

from PIL import Image, ImageDraw, ImageFont

LINES = [
    "Maggi 12 box - 5",
    "Cheeni - 5",
    "Surf 1 kilo - 2",
]

FONT_PATHS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
]


def load_font(size):
    for path in FONT_PATHS:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main():
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(base, "data", "handwritten_list.png")
    img = Image.new("RGB", (900, 560), (250, 246, 235))
    draw = ImageDraw.Draw(img)
    font = load_font(64)
    small = load_font(34)
    draw.text((60, 30), "Sharma Traders - Order List", fill=(60, 60, 60), font=small)
    y = 130
    for line in LINES:
        draw.text((80, y), line, fill=(30, 30, 30), font=font)
        y += 110
    draw.text((60, 490), "Ramesh Kirana Store - 7 Dec", fill=(90, 90, 90), font=small)
    img.save(out_path)
    print("wrote %s (%d bytes)" % (out_path, os.path.getsize(out_path)))


if __name__ == "__main__":
    main()
