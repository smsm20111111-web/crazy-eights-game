"""
Crazy Eights (الثمانية المجنونة) - High-DPI Anti-Aliased Card & Table Renderer
Generates crisp playing cards, ornate card backs, vector suit emblems, and casino felt.
"""

from __future__ import annotations

import math
import os
from typing import Dict, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageTk

from game_logic import Card, SUIT_INFO

FONT_DIR = r"C:\Windows\Fonts"

RED_COLOR = (204, 34, 43, 255)
BLACK_COLOR = (28, 32, 40, 255)
GOLD_COLOR = (218, 165, 32, 255)
GOLD_BRIGHT = (248, 205, 70, 255)
IVORY_BG = (253, 251, 246, 255)
CARD_BORDER = (198, 192, 178, 255)
ROYAL_NAVY = (20, 46, 98, 255)
ROYAL_BLUE_LIGHT = (34, 72, 142, 255)


def _load_font(filename: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = os.path.join(FONT_DIR, filename)
    if os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()


def draw_suit_shape(
    draw: ImageDraw.ImageDraw,
    suit: str,
    cx: float,
    cy: float,
    size: float,
    color: Tuple[int, int, int, int] | None = None,
    inverted: bool = False,
) -> None:
    """Draws a crisp geometric suit icon centered at (cx, cy) with bounding size."""
    if color is None:
        color = RED_COLOR if SUIT_INFO[suit]["color"] == "red" else BLACK_COLOR

    s = size * 0.5
    sign = -1.0 if inverted else 1.0

    def pt(dx: float, dy: float) -> Tuple[float, float]:
        return (cx + dx * s, cy + dy * s * sign)

    if suit == "diamonds":
        # Classic slightly concave-feeling diamond
        pts = [pt(0, -1.02), pt(0.82, 0), pt(0, 1.02), pt(-0.82, 0)]
        draw.polygon(pts, fill=color)

    elif suit == "hearts":
        # Smooth heart using two circles + lower triangle/curve polygon
        r = 0.46 * s
        left_c = pt(-0.42, -0.26)
        right_c = pt(0.42, -0.26)
        draw.ellipse((left_c[0] - r, left_c[1] - r, left_c[0] + r, left_c[1] + r), fill=color)
        draw.ellipse((right_c[0] - r, right_c[1] - r, right_c[0] + r, right_c[1] + r), fill=color)
        poly = [
            pt(-0.84, -0.10),
            pt(-0.42, -0.26),
            pt(0.0, -0.10),
            pt(0.42, -0.26),
            pt(0.84, -0.10),
            pt(0.68, 0.25),
            pt(0.0, 0.98),
            pt(-0.68, 0.25),
        ]
        draw.polygon(poly, fill=color)

    elif suit == "spades":
        # Inverted heart top + sleek stem
        r = 0.42 * s
        left_c = pt(-0.39, 0.16)
        right_c = pt(0.39, 0.16)
        draw.ellipse((left_c[0] - r, left_c[1] - r, left_c[0] + r, left_c[1] + r), fill=color)
        draw.ellipse((right_c[0] - r, right_c[1] - r, right_c[0] + r, right_c[1] + r), fill=color)
        poly = [
            pt(-0.78, 0.04),
            pt(-0.60, -0.30),
            pt(0.0, -1.00),
            pt(0.60, -0.30),
            pt(0.78, 0.04),
            pt(0.39, 0.24),
            pt(0.0, 0.05),
            pt(-0.39, 0.24),
        ]
        draw.polygon(poly, fill=color)
        stem = [
            pt(-0.10, 0.12),
            pt(0.10, 0.12),
            pt(0.28, 0.96),
            pt(-0.28, 0.96),
        ]
        draw.polygon(stem, fill=color)

    elif suit == "clubs":
        # Three symmetric lobes + center fill + sleek stem
        r = 0.40 * s
        centers = [pt(0.0, -0.45), pt(-0.46, 0.14), pt(0.46, 0.14)]
        for c in centers:
            draw.ellipse((c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=color)
        # Center connector
        rc = 0.22 * s
        cc = pt(0.0, 0.02)
        draw.ellipse((cc[0] - rc, cc[1] - rc, cc[0] + rc, cc[1] + rc), fill=color)
        stem = [
            pt(-0.10, 0.12),
            pt(0.10, 0.12),
            pt(0.28, 0.96),
            pt(-0.28, 0.96),
        ]
        draw.polygon(stem, fill=color)


# Normalized pip coordinates (x in 0..1, y in 0..1, inverted_bool) inside inner pip box
PIP_LAYOUTS = {
    "2": [(0.5, 0.14, False), (0.5, 0.86, True)],
    "3": [(0.5, 0.14, False), (0.5, 0.50, False), (0.5, 0.86, True)],
    "4": [
        (0.26, 0.15, False),
        (0.74, 0.15, False),
        (0.26, 0.85, True),
        (0.74, 0.85, True),
    ],
    "5": [
        (0.26, 0.15, False),
        (0.74, 0.15, False),
        (0.50, 0.50, False),
        (0.26, 0.85, True),
        (0.74, 0.85, True),
    ],
    "6": [
        (0.26, 0.14, False),
        (0.74, 0.14, False),
        (0.26, 0.50, False),
        (0.74, 0.50, False),
        (0.26, 0.86, True),
        (0.74, 0.86, True),
    ],
    "7": [
        (0.26, 0.14, False),
        (0.74, 0.14, False),
        (0.50, 0.32, False),
        (0.26, 0.50, False),
        (0.74, 0.50, False),
        (0.26, 0.86, True),
        (0.74, 0.86, True),
    ],
    "9": [
        (0.26, 0.13, False),
        (0.74, 0.13, False),
        (0.26, 0.37, False),
        (0.74, 0.37, False),
        (0.50, 0.50, False),
        (0.26, 0.63, True),
        (0.74, 0.63, True),
        (0.26, 0.87, True),
        (0.74, 0.87, True),
    ],
    "10": [
        (0.26, 0.13, False),
        (0.74, 0.13, False),
        (0.50, 0.25, False),
        (0.26, 0.38, False),
        (0.74, 0.38, False),
        (0.26, 0.62, True),
        (0.74, 0.62, True),
        (0.50, 0.75, True),
        (0.26, 0.87, True),
        (0.74, 0.87, True),
    ],
}


class CardAssetCache:
    """Renders and caches PhotoImage assets for cards, backs, suit icons, and felt."""

    def __init__(self) -> None:
        self._face_cache: Dict[Tuple[str, str, int, int, str], ImageTk.PhotoImage] = {}
        self._back_cache: Dict[Tuple[int, int, bool, bool], ImageTk.PhotoImage] = {}
        self._suit_cache: Dict[Tuple[str, int, str], ImageTk.PhotoImage] = {}
        self._bg_cache: Dict[Tuple[int, int], ImageTk.PhotoImage] = {}

    def get_card_face(
        self,
        card: Card,
        width: int = 104,
        height: int = 150,
        state: str = "normal",
    ) -> ImageTk.PhotoImage:
        """
        state: 'normal', 'playable', 'hover', 'dimmed'
        """
        key = (card.suit, card.rank, width, height, state)
        if key not in self._face_cache:
            img = self._render_card_face(card, width, height, state)
            self._face_cache[key] = ImageTk.PhotoImage(img)
        return self._face_cache[key]

    def get_card_back(
        self,
        width: int = 104,
        height: int = 150,
        rotated: bool = False,
        glow: bool = False,
    ) -> ImageTk.PhotoImage:
        key = (width, height, rotated, glow)
        if key not in self._back_cache:
            img = self._render_card_back(width, height, glow=glow)
            if rotated:
                img = img.rotate(90, expand=True)
            self._back_cache[key] = ImageTk.PhotoImage(img)
        return self._back_cache[key]

    def get_suit_icon(
        self, suit: str, size: int = 44, variant: str = "color"
    ) -> ImageTk.PhotoImage:
        """variant: 'color' or 'white' or 'gold'"""
        key = (suit, size, variant)
        if key not in self._suit_cache:
            scale = 3
            img = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            if variant == "white":
                col = (255, 255, 255, 255)
            elif variant == "gold":
                col = GOLD_BRIGHT
            else:
                col = RED_COLOR if SUIT_INFO[suit]["color"] == "red" else BLACK_COLOR
            draw_suit_shape(draw, suit, size * scale / 2, size * scale / 2, size * scale * 0.78, color=col)
            img = img.resize((size, size), Image.Resampling.LANCZOS)
            self._suit_cache[key] = ImageTk.PhotoImage(img)
        return self._suit_cache[key]

    def get_table_background(self, width: int, height: int) -> ImageTk.PhotoImage:
        w = max(320, width)
        h = max(240, height)
        key = (w, h)
        if key not in self._bg_cache:
            # Keep cache compact across window resizes
            if len(self._bg_cache) > 4:
                self._bg_cache.clear()
            img = self._render_felt_background(w, h)
            self._bg_cache[key] = ImageTk.PhotoImage(img)
        return self._bg_cache[key]

    def _render_card_face(
        self, card: Card, width: int, height: int, state: str
    ) -> Image.Image:
        scale = 2
        pad = 6 * scale  # space for soft shadow / glow
        cw, ch = width * scale, height * scale
        tw, th = cw + pad * 2, ch + pad * 2
        radius = int(11 * scale)

        img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Shadow or highlight glow
        if state == "hover":
            for i in range(4, 0, -1):
                alpha = int(42 * (5 - i))
                off = i * scale
                draw.rounded_rectangle(
                    (pad - off, pad - off, pad + cw + off, pad + ch + off),
                    radius=radius + off,
                    fill=(248, 205, 70, alpha),
                )
        elif state == "playable":
            # Crisp warm-gold subtle aura
            draw.rounded_rectangle(
                (pad - 2 * scale, pad - 2 * scale, pad + cw + 2 * scale, pad + ch + 2 * scale),
                radius=radius + 2 * scale,
                fill=(245, 205, 80, 95),
            )
            # Soft drop shadow
            draw.rounded_rectangle(
                (pad + 2 * scale, pad + 4 * scale, pad + cw + 2 * scale, pad + ch + 4 * scale),
                radius=radius,
                fill=(0, 0, 0, 65),
            )
        else:
            # Normal drop shadow
            draw.rounded_rectangle(
                (pad + 2 * scale, pad + 4 * scale, pad + cw + 2 * scale, pad + ch + 4 * scale),
                radius=radius,
                fill=(0, 0, 0, 75),
            )

        # Card body
        border_col = GOLD_BRIGHT if state == "hover" else (GOLD_COLOR if state == "playable" else CARD_BORDER)
        border_w = 3 * scale if state == "hover" else (2 * scale if state == "playable" else int(1.5 * scale))

        # Special subtle warm cream tint for Crazy 8
        bg_col = (255, 251, 236, 255) if card.rank == "8" else IVORY_BG
        draw.rounded_rectangle(
            (pad, pad, pad + cw, pad + ch),
            radius=radius,
            fill=bg_col,
            outline=border_col,
            width=border_w,
        )

        # Subtle inner rim for 8s
        if card.rank == "8":
            m = 7 * scale
            draw.rounded_rectangle(
                (pad + m, pad + m, pad + cw - m, pad + ch - m),
                radius=max(4, radius - m // 2),
                outline=(232, 185, 60, 140),
                width=int(1.5 * scale),
            )

        suit_color = RED_COLOR if card.color == "red" else BLACK_COLOR

        # Corner indices (top-left & rotated bottom-right)
        rank_font_size = int(cw * (0.18 if card.rank == "10" else 0.21))
        rank_font = _load_font("segoeuib.ttf", rank_font_size)

        corner_x = pad + int(cw * 0.14)
        corner_y = pad + int(ch * 0.105)
        draw.text((corner_x, corner_y), card.rank, fill=suit_color, font=rank_font, anchor="mm")
        draw_suit_shape(
            draw,
            card.suit,
            corner_x,
            pad + int(ch * 0.22),
            cw * 0.145,
            color=suit_color,
        )

        # Bottom-right corner (mirrored)
        br_x = pad + cw - int(cw * 0.14)
        br_y = pad + ch - int(ch * 0.105)
        # Render rotated rank onto tiny canvas for authentic symmetry
        rbox = int(rank_font_size * 1.8)
        r_img = Image.new("RGBA", (rbox, rbox), (0, 0, 0, 0))
        r_draw = ImageDraw.Draw(r_img)
        r_draw.text((rbox / 2, rbox / 2), card.rank, fill=suit_color, font=rank_font, anchor="mm")
        r_img = r_img.rotate(180)
        img.alpha_composite(r_img, (int(br_x - rbox / 2), int(br_y - rbox / 2)))
        draw_suit_shape(
            draw,
            card.suit,
            br_x,
            pad + ch - int(ch * 0.22),
            cw * 0.145,
            color=suit_color,
            inverted=True,
        )

        # Center artwork
        cx = pad + cw / 2
        cy = pad + ch / 2

        if card.rank == "8":
            # Special Crazy Eight Wild Emblem!
            ring_r = cw * 0.29
            draw.ellipse(
                (cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r),
                fill=(255, 244, 205, 255),
                outline=GOLD_COLOR,
                width=int(2.5 * scale),
            )
            big_font = _load_font("georgiab.ttf", int(cw * 0.44))
            draw.text((cx, cy - 2 * scale), "8", fill=(185, 118, 12, 255), font=big_font, anchor="mm")

            # Four mini suits orbiting the 8
            orbit_x = cw * 0.25
            orbit_y = ch * 0.25
            mini = cw * 0.145
            draw_suit_shape(draw, "spades", cx - orbit_x, cy - orbit_y, mini)
            draw_suit_shape(draw, "hearts", cx + orbit_x, cy - orbit_y, mini)
            draw_suit_shape(draw, "clubs", cx - orbit_x, cy + orbit_y, mini)
            draw_suit_shape(draw, "diamonds", cx + orbit_x, cy + orbit_y, mini)

        elif card.rank == "A":
            # Ornate Ace center emblem
            ring_r = cw * 0.27
            accent = (204, 34, 43, 35) if card.color == "red" else (28, 32, 40, 28)
            draw.ellipse((cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r), fill=accent)
            draw_suit_shape(draw, card.suit, cx, cy, cw * 0.44, color=suit_color)

        elif card.rank in ("J", "Q", "K"):
            # Stylish framed Royal Court card
            bx0 = pad + cw * 0.23
            by0 = pad + ch * 0.18
            bx1 = pad + cw * 0.77
            by1 = pad + ch * 0.82
            tint = (255, 242, 242, 255) if card.color == "red" else (240, 244, 250, 255)
            draw.rounded_rectangle(
                (bx0, by0, bx1, by1),
                radius=6 * scale,
                fill=tint,
                outline=GOLD_COLOR,
                width=int(1.8 * scale),
            )
            # Small crown for K / Q / J
            crown_y = by0 + (by1 - by0) * 0.20
            crown_w = (bx1 - bx0) * 0.44
            crown_h = (by1 - by0) * 0.14
            crown_pts = [
                (cx - crown_w / 2, crown_y + crown_h / 2),
                (cx - crown_w / 2, crown_y - crown_h / 2),
                (cx - crown_w / 5, crown_y),
                (cx, crown_y - crown_h * 0.75),
                (cx + crown_w / 5, crown_y),
                (cx + crown_w / 2, crown_y - crown_h / 2),
                (cx + crown_w / 2, crown_y + crown_h / 2),
            ]
            draw.polygon(crown_pts, fill=GOLD_COLOR)

            letter_font = _load_font("georgiab.ttf", int(cw * 0.34))
            draw.text((cx, cy + ch * 0.01), card.rank, fill=suit_color, font=letter_font, anchor="mm")
            draw_suit_shape(draw, card.suit, cx, by1 - (by1 - by0) * 0.20, cw * 0.20, color=suit_color)

        elif card.rank in PIP_LAYOUTS:
            # Classic playing card pips!
            px0 = pad + cw * 0.20
            py0 = pad + ch * 0.12
            pw = cw * 0.60
            ph = ch * 0.76
            pip_size = cw * (0.175 if card.rank in ("9", "10") else 0.195)
            for nx, ny, inv in PIP_LAYOUTS[card.rank]:
                draw_suit_shape(
                    draw,
                    card.suit,
                    px0 + nx * pw,
                    py0 + ny * ph,
                    pip_size,
                    color=suit_color,
                    inverted=inv,
                )

        # Dim overlay if card is currently unplayable during player's turn
        if state == "dimmed":
            overlay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            odraw.rounded_rectangle(
                (pad, pad, pad + cw, pad + ch),
                radius=radius,
                fill=(18, 30, 25, 92),
            )
            img = Image.alpha_composite(img, overlay)

        final_w = width + (pad * 2) // scale
        final_h = height + (pad * 2) // scale
        return img.resize((final_w, final_h), Image.Resampling.LANCZOS)

    def _render_card_back(
        self, width: int, height: int, glow: bool = False
    ) -> Image.Image:
        scale = 2
        pad = 6 * scale
        cw, ch = width * scale, height * scale
        tw, th = cw + pad * 2, ch + pad * 2
        radius = int(11 * scale)

        img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        if glow:
            for i in range(3, 0, -1):
                off = i * scale
                draw.rounded_rectangle(
                    (pad - off, pad - off, pad + cw + off, pad + ch + off),
                    radius=radius + off,
                    fill=(248, 205, 70, 50 * (4 - i)),
                )
        else:
            draw.rounded_rectangle(
                (pad + 2 * scale, pad + 4 * scale, pad + cw + 2 * scale, pad + ch + 4 * scale),
                radius=radius,
                fill=(0, 0, 0, 75),
            )

        # White outer border
        draw.rounded_rectangle(
            (pad, pad, pad + cw, pad + ch),
            radius=radius,
            fill=(248, 246, 240, 255),
            outline=GOLD_BRIGHT if glow else (195, 190, 180, 255),
            width=2 * scale if glow else scale,
        )

        # Royal navy inner panel
        m = int(6 * scale)
        draw.rounded_rectangle(
            (pad + m, pad + m, pad + cw - m, pad + ch - m),
            radius=max(4, radius - m // 2),
            fill=ROYAL_NAVY,
            outline=GOLD_COLOR,
            width=int(1.6 * scale),
        )

        # Diagonal gold lattice inside inner panel
        ix0, iy0 = pad + m + 3 * scale, pad + m + 3 * scale
        ix1, iy1 = pad + cw - m - 3 * scale, pad + ch - m - 3 * scale
        step = int(12 * scale)
        lattice_col = (218, 175, 65, 55)
        for d in range(-ch, cw + ch, step):
            # clip line segments roughly inside box
            p1 = (max(ix0, ix0 + d), max(iy0, iy0 - min(0, d)))
            p2 = (min(ix1, ix0 + d + (iy1 - iy0)), min(iy1, iy0 + (ix1 - (ix0 + d))))
            if p1[0] <= ix1 and p2[0] >= ix0 and p1[1] <= iy1 and p2[1] >= iy0:
                draw.line([p1, p2], fill=lattice_col, width=scale)

        # Inner ornate rectangle + center gold diamond medallion
        m2 = int(11 * scale)
        draw.rounded_rectangle(
            (pad + m2, pad + m2, pad + cw - m2, pad + ch - m2),
            radius=4 * scale,
            outline=(232, 190, 75, 165),
            width=scale,
        )
        cx, cy = pad + cw / 2, pad + ch / 2
        rx, ry = cw * 0.22, ch * 0.19
        draw.polygon(
            [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)],
            fill=ROYAL_BLUE_LIGHT,
            outline=GOLD_BRIGHT,
        )
        font = _load_font("georgiab.ttf", int(cw * 0.22))
        draw.text((cx, cy - scale), "8", fill=GOLD_BRIGHT, font=font, anchor="mm")

        final_w = width + (pad * 2) // scale
        final_h = height + (pad * 2) // scale
        return img.resize((final_w, final_h), Image.Resampling.LANCZOS)

    def _render_felt_background(self, width: int, height: int) -> Image.Image:
        # Render radial gradient at 1/4 resolution for instant speed, then upscale smoothly
        sw, sh = max(120, width // 4), max(90, height // 4)
        base = Image.new("RGB", (sw, sh))
        px = base.load()
        cx, cy = sw * 0.5, sh * 0.46
        max_d = math.hypot(sw * 0.62, sh * 0.62)

        # Center bright emerald (#1C6B43) to deep outer forest (#092618)
        c0 = (28, 107, 67)
        c1 = (9, 38, 24)
        for y in range(sh):
            dy = (y - cy) * 1.15
            for x in range(sw):
                dx = x - cx
                t = min(1.0, math.hypot(dx, dy) / max_d)
                t = t * t * 0.85 + t * 0.15
                r = int(c0[0] + (c1[0] - c0[0]) * t)
                g = int(c0[1] + (c1[1] - c0[1]) * t)
                b = int(c0[2] + (c1[2] - c0[2]) * t)
                px[x, y] = (r, g, b)

        img = base.resize((width, height), Image.Resampling.BICUBIC).convert("RGBA")

        # Subtle casino gold oval table trim
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        mx = int(width * 0.06)
        my = int(height * 0.10)
        draw.rounded_rectangle(
            (mx, my, width - mx, height - my),
            radius=min(width, height) // 5,
            outline=(218, 175, 65, 42),
            width=2,
        )
        draw.rounded_rectangle(
            (mx + 8, my + 8, width - mx - 8, height - my - 8),
            radius=max(10, min(width, height) // 5 - 8),
            outline=(218, 175, 65, 22),
            width=1,
        )
        return Image.alpha_composite(img, overlay)
