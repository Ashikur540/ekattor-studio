"""
product_photo.py — prepares the customer's photo for the AI.

Two jobs:
  1. cut_out()     : remove the white background around the product.
  2. start_frame() : put the product on a dark, styled background.

The AI video model starts from this "start frame" and adds motion.
So the real product stays in the video.
"""
import random

from PIL import Image, ImageDraw, ImageFilter

from app.config import VIDEO_HEIGHT as H, VIDEO_WIDTH as W

# Background colors for each theme: (top color, bottom color, glow color)
THEMES = {
    "black_gold": ((14, 18, 32), (6, 8, 14), (70, 52, 22)),
    "navy": ((16, 26, 52), (6, 10, 24), (40, 60, 100)),
    "maroon": ((48, 12, 18), (16, 4, 8), (90, 40, 30)),
}


class ProductPhoto:
    def __init__(self, photo_path):
        self.product = self.cut_out(photo_path)  # RGBA image, background is transparent

    # -----------------------------------------------------------
    # Step 1: remove the background
    # -----------------------------------------------------------
    def cut_out(self, photo_path):
        """Return the product with a transparent background.

        If the photo already has a transparent background, we use it.
        If not, we remove a WHITE background (most shop photos have one).
        A photo with a busy background will not cut out well.
        """
        img = Image.open(photo_path).convert("RGBA")
        if img.getextrema()[3][0] < 250:  # some pixels already transparent
            return img

        # Paint the white background magenta, starting from the 4 corners.
        marked = img.convert("RGB")
        for corner in [(0, 0), (marked.width - 1, 0), (0, marked.height - 1), (marked.width - 1, marked.height - 1)]:
            ImageDraw.floodfill(marked, corner, (255, 0, 255), thresh=40)

        # Build the "alpha" (see-through) mask: magenta = see-through.
        alpha = Image.new("L", img.size, 255)
        px, ap = marked.load(), alpha.load()
        for y in range(img.height):
            for x in range(img.width):
                r, g, b = px[x, y]
                # also remove the light grey shadow at the bottom of the photo
                grey_shadow = y > img.height * 0.85 and max(r, g, b) - min(r, g, b) < 30 and r > 90
                if (r, g, b) == (255, 0, 255) or grey_shadow:
                    ap[x, y] = 0

        # Make the edge a little smaller and softer, so no white line is left.
        alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
        img.putalpha(alpha)
        return img

    # -----------------------------------------------------------
    # Step 2: make the start frame
    # -----------------------------------------------------------
    def start_frame(self, kind, theme, out_path):
        """Save a start frame image.

        kind  = "hero"    -> the full product in the center
                "closeup" -> the product bigger (we see the top part)
        theme = a key of THEMES, like "black_gold"
        """
        frame = self.background(theme)

        if kind == "closeup":
            height, top = int(H * 1.5), int(H * -0.05)
        else:
            height, top = int(H * 0.82), int(H * 0.10)
        width = int(self.product.width * height / self.product.height)
        product = self.product.resize((width, height), Image.LANCZOS)

        frame.alpha_composite(product, ((W - width) // 2, top))
        frame.convert("RGB").save(out_path)
        return out_path

    def background(self, theme):
        """A dark gradient + a soft glow in the middle + small gold dots."""
        top, bottom, glow_color = THEMES.get(theme, THEMES["black_gold"])

        bg = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(bg)
        for y in range(H):  # gradient: top color -> bottom color
            k = y / H
            color = tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3))
            draw.line([(0, y), (W, y)], fill=color)

        glow = Image.new("RGB", (W, H))
        ImageDraw.Draw(glow).ellipse([W / 2 - 220, H / 2 - 200, W / 2 + 220, H / 2 + 200], fill=glow_color)
        bg = Image.blend(bg, glow.filter(ImageFilter.GaussianBlur(90)), 0.5)

        dots = Image.new("RGBA", (W, H))
        dot_draw = ImageDraw.Draw(dots)
        rng = random.Random(7)  # fixed seed = same dots every time
        for _ in range(140):
            x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.choice([1, 1, 1.5, 2])
            dot_draw.ellipse([x - r, y - r, x + r, y + r], fill=(255, 205, 120, rng.randint(80, 220)))

        return Image.alpha_composite(bg.convert("RGBA"), dots.filter(ImageFilter.GaussianBlur(0.6)))
