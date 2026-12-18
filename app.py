"""
Crazy Eights (الثمانية المجنونة) - Native Windows Desktop Application
"""

from __future__ import annotations

import ctypes
import os
import sys
import tkinter as tk
from typing import Callable, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from card_renderer import CardAssetCache, GOLD_BRIGHT, GOLD_COLOR, ROYAL_NAVY, draw_suit_shape
from game_logic import Card, CrazyEightsGame, SUITS, SUIT_INFO
from sounds import SoundManager

# Enable crisp High-DPI rendering on Windows
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

APP_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PATH = os.path.join(APP_DIR, "icon.ico")

# Palette
BG_HEADER = "#0A2117"
BG_HEADER_ALT = "#123424"
BG_PANEL = "#0D2A1D"
BG_OVERLAY = "#0B2419"
ACCENT_GOLD = "#F0C040"
ACCENT_GOLD_DARK = "#C59624"
TEXT_LIGHT = "#F7F5EE"
TEXT_MUTED = "#B6CEC0"
BTN_BG = "#174530"
BTN_HOVER = "#215D42"
BTN_ACTIVE_BG = "#E6B438"
BTN_ACTIVE_FG = "#102016"
RED_ACCENT = "#D9383E"

FONT_MAIN = "Segoe UI"


def ensure_app_icon() -> Optional[str]:
    """Generates a sharp multi-size Windows .ico file for the taskbar & titlebar."""
    if os.path.exists(ICON_PATH):
        return ICON_PATH
    try:
        size = 256
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle(
            (18, 10, size - 18, size - 10),
            radius=34,
            fill=(253, 250, 240, 255),
            outline=GOLD_COLOR,
            width=10,
        )
        draw.rounded_rectangle(
            (32, 24, size - 32, size - 24),
            radius=22,
            fill=ROYAL_NAVY,
            outline=GOLD_BRIGHT,
            width=5,
        )
        font_path = r"C:\Windows\Fonts\georgiab.ttf"
        font = ImageFont.truetype(font_path, 128) if os.path.exists(font_path) else ImageFont.load_default()
        draw.text((size / 2, size / 2 - 8), "8", fill=GOLD_BRIGHT, font=font, anchor="mm")
        draw_suit_shape(draw, "hearts", 64, 62, 34)
        draw_suit_shape(draw, "spades", size - 64, size - 62, 34, color=(255, 255, 255, 255))
        img.save(ICON_PATH, format="ICO", sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (16, 16)])
        return ICON_PATH
    except Exception:
        return None


def draw_rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float = 14,
    **kwargs,
) -> int:
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class CrazyEightsApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("الثمانية المجنونة — Crazy Eights")
        self.root.configure(bg=BG_HEADER)
        self.root.minsize(920, 650)

        # Center window nicely on screen
        win_w, win_h = 1140, 760
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(20, (sw - win_w) // 2)
        y = max(10, (sh - win_h) // 2 - 15)
        self.root.geometry(f"{win_w}x{win_h}+{x}+{y}")

        ico = ensure_app_icon()
        if ico:
            try:
                self.root.iconbitmap(ico)
            except Exception:
                pass

        self.game = CrazyEightsGame(num_players=4)
        self.assets = CardAssetCache()
        self.sounds = SoundManager(enabled=True)

        # UI / interaction state
        self.hovered_card_index: Optional[int] = None
        self.hover_draw_pile: bool = False
        self.is_animating: bool = False
        self.ai_after_id: Optional[str] = None
        self.status_message: str = ""
        self.status_accent: str = ACCENT_GOLD
        self.active_overlay: Optional[tk.Frame] = None

        # Layout hitboxes recalculated every render
        self.human_card_rects: List[Tuple[int, float, float, float, float]] = []
        self.draw_pile_rect: Tuple[float, float, float, float] = (0, 0, 0, 0)
        self.discard_center: Tuple[float, float] = (0, 0)
        self.draw_center: Tuple[float, float] = (0, 0)
        self.player_anchors: dict[int, Tuple[float, float]] = {}

        self._build_header()
        self._build_canvas()
        self._build_bottom_bar()

        self._set_turn_status()
        self.root.after(60, self.render)

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_header(self) -> None:
        self.header = tk.Frame(self.root, bg=BG_HEADER, height=58, padx=16)
        self.header.pack(side=tk.TOP, fill=tk.X)
        self.header.pack_propagate(False)

        # Gold bottom accent line
        tk.Frame(self.root, bg=ACCENT_GOLD_DARK, height=2).pack(side=tk.TOP, fill=tk.X)

        # Right side (Arabic title)
        title_box = tk.Frame(self.header, bg=BG_HEADER)
        title_box.pack(side=tk.RIGHT, fill=tk.Y)

        tk.Label(
            title_box,
            text="الثمانية المجنونة",
            font=(FONT_MAIN, 16, "bold"),
            fg=ACCENT_GOLD,
            bg=BG_HEADER,
        ).pack(side=tk.RIGHT, padx=(8, 0))

        tk.Label(
            title_box,
            text="♠ ♥ ♦ ♣",
            font=(FONT_MAIN, 12),
            fg=TEXT_MUTED,
            bg=BG_HEADER,
        ).pack(side=tk.RIGHT, padx=(0, 6))

        # Center score/round pill
        self.score_label = tk.Label(
            self.header,
            text="",
            font=(FONT_MAIN, 11, "bold"),
            fg=TEXT_LIGHT,
            bg=BG_HEADER_ALT,
            padx=16,
            pady=6,
        )
        self.score_label.pack(side=tk.RIGHT, padx=20, pady=10)

        # Left side controls
        ctrl = tk.Frame(self.header, bg=BG_HEADER)
        ctrl.pack(side=tk.LEFT, fill=tk.Y, pady=10)

        self.btn_sound = self._make_btn(ctrl, "🔊 الصوت", self._toggle_sound, width=9)
        self.btn_sound.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_rules = self._make_btn(ctrl, "؟ القواعد", self._show_rules_overlay, width=9)
        self.btn_rules.pack(side=tk.LEFT, padx=(0, 6))

        self.btn_new = self._make_btn(ctrl, "↻ لعبة جديدة", self._start_new_match, width=11)
        self.btn_new.pack(side=tk.LEFT, padx=(0, 12))

        # Mode selector (2P vs 4P)
        mode_frame = tk.Frame(ctrl, bg=BG_HEADER_ALT, padx=3, pady=3)
        mode_frame.pack(side=tk.LEFT)

        self.btn_mode_2 = tk.Button(
            mode_frame,
            text="1 ضد 1",
            font=(FONT_MAIN, 9, "bold"),
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._switch_mode(2),
        )
        self.btn_mode_2.pack(side=tk.LEFT, padx=(0, 2))

        self.btn_mode_4 = tk.Button(
            mode_frame,
            text="4 لاعبين",
            font=(FONT_MAIN, 9, "bold"),
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            command=lambda: self._switch_mode(4),
        )
        self.btn_mode_4.pack(side=tk.LEFT)
        self._refresh_mode_buttons()

    def _make_btn(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        width: int = 10,
        primary: bool = False,
    ) -> tk.Button:
        bg = BTN_ACTIVE_BG if primary else BTN_BG
        fg = BTN_ACTIVE_FG if primary else TEXT_LIGHT
        hover = "#F5CA55" if primary else BTN_HOVER

        btn = tk.Button(
            parent,
            text=text,
            font=(FONT_MAIN, 10, "bold"),
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            bd=0,
            relief=tk.FLAT,
            padx=10,
            pady=4,
            width=width,
            cursor="hand2",
            command=command,
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=hover) if btn["state"] != tk.DISABLED else None)
        btn.bind("<Leave>", lambda _e: btn.configure(bg=bg) if btn["state"] != tk.DISABLED else None)
        return btn

    def _build_canvas(self) -> None:
        self.canvas_frame = tk.Frame(self.root, bg="#0A2E1D")
        self.canvas_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(
            self.canvas_frame,
            bg="#0E3B25",
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Motion>", self._on_mouse_move)
        self.canvas.bind("<Leave>", self._on_mouse_leave)
        self.canvas.bind("<Button-1>", self._on_canvas_click)

    def _build_bottom_bar(self) -> None:
        tk.Frame(self.root, bg="#184730", height=1).pack(side=tk.BOTTOM, fill=tk.X)
        self.footer = tk.Frame(self.root, bg=BG_HEADER, height=52, padx=18)
        self.footer.pack(side=tk.BOTTOM, fill=tk.X)
        self.footer.pack_propagate(False)

        # Quick hint on right
        self.hint_label = tk.Label(
            self.footer,
            text="اضغط على أي كارت مضيء لرميه، أو اضغط على كومة السحب لسحب كارت جديد",
            font=(FONT_MAIN, 10),
            fg=TEXT_MUTED,
            bg=BG_HEADER,
        )
        self.hint_label.pack(side=tk.RIGHT)

        # Action buttons on left
        act = tk.Frame(self.footer, bg=BG_HEADER)
        act.pack(side=tk.LEFT, pady=8)

        self.btn_draw = self._make_btn(act, "اسحب كارت", self._human_draw_action, width=12, primary=True)
        self.btn_draw.pack(side=tk.LEFT, padx=(0, 8))

        self.btn_pass = self._make_btn(act, "تخطي الدور", self._human_pass_action, width=11)
        self.btn_pass.pack(side=tk.LEFT)

    # ------------------------------------------------------------------
    # Mode & Header Helpers
    # ------------------------------------------------------------------
    def _refresh_mode_buttons(self) -> None:
        if self.game.num_players == 2:
            self.btn_mode_2.configure(bg=BTN_ACTIVE_BG, fg=BTN_ACTIVE_FG)
            self.btn_mode_4.configure(bg=BG_HEADER_ALT, fg=TEXT_MUTED)
        else:
            self.btn_mode_4.configure(bg=BTN_ACTIVE_BG, fg=BTN_ACTIVE_FG)
            self.btn_mode_2.configure(bg=BG_HEADER_ALT, fg=TEXT_MUTED)

    def _update_header_info(self) -> None:
        if self.game.num_players == 2:
            p0, p1 = self.game.players[0], self.game.players[1]
            txt = f"الجولة {self.game.round_number}   |   أنت: {p0.score}   —   الكمبيوتر: {p1.score}"
        else:
            p0 = self.game.players[0]
            best_ai = max(self.game.players[1:], key=lambda p: p.score)
            txt = f"الجولة {self.game.round_number}   |   نقاطك: {p0.score}   |   أعلى خصم ({best_ai.name}): {best_ai.score}"
        self.score_label.configure(text=txt)

    def _update_footer_buttons(self) -> None:
        human_turn = (
            not self.game.is_round_over
            and self.game.current_player_index == 0
            and self.game.pending_wild_player is None
            and not self.is_animating
            and self.active_overlay is None
        )
        can_draw = human_turn and not self.game.has_drawn_this_turn
        can_pass = human_turn and (
            self.game.has_drawn_this_turn
            or (len(self.game.deck) == 0 and len(self.game.discard_pile) <= 1)
        )

        self.btn_draw.configure(
            state=tk.NORMAL if can_draw else tk.DISABLED,
            bg=BTN_ACTIVE_BG if can_draw else "#243B30",
            fg=BTN_ACTIVE_FG if can_draw else "#6F887B",
        )
        self.btn_pass.configure(
            state=tk.NORMAL if can_pass else tk.DISABLED,
            bg=BTN_BG if can_pass else "#152B21",
            fg=TEXT_LIGHT if can_pass else "#5C7568",
        )

    def _toggle_sound(self) -> None:
        enabled = self.sounds.toggle()
        self.btn_sound.configure(text="🔊 الصوت" if enabled else "🔇 صامت")

    def _cancel_ai_timer(self) -> None:
        if self.ai_after_id is not None:
            try:
                self.root.after_cancel(self.ai_after_id)
            except Exception:
                pass
            self.ai_after_id = None

    def _switch_mode(self, num_players: int) -> None:
        if self.game.num_players == num_players:
            return
        self._cancel_ai_timer()
        self._close_overlay()
        self.is_animating = False
        self.hovered_card_index = None
        self.game.set_num_players(num_players)
        self._refresh_mode_buttons()
        self._set_turn_status()
        self.render()

    def _start_new_match(self) -> None:
        self._cancel_ai_timer()
        self._close_overlay()
        self.is_animating = False
        self.hovered_card_index = None
        self.game.reset_match()
        self._set_turn_status()
        self.render()

    def _start_next_round(self) -> None:
        self._cancel_ai_timer()
        self._close_overlay()
        self.is_animating = False
        self.hovered_card_index = None
        self.game.start_new_round()
        self._set_turn_status()
        self.render()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------
    def _on_resize(self, _event: tk.Event) -> None:
        if not self.is_animating:
            self.render()

    def _card_dimensions(self, w: int, h: int) -> Tuple[int, int]:
        # Scale card size gracefully with window size
        scale = min(w / 1140.0, h / 650.0)
        scale = max(0.76, min(1.16, scale))
        cw = int(102 * scale)
        ch = int(146 * scale)
        return cw, ch

    def render(self) -> None:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 100 or h < 100:
            return

        self.canvas.delete("all")
        self.human_card_rects.clear()
        self.player_anchors.clear()

        # 1. Felt table background
        bg_img = self.assets.get_table_background(w, h)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=bg_img, tags="bg")

        cw, ch = self._card_dimensions(w, h)

        # 2. Opponents
        if self.game.num_players == 2:
            self._draw_top_opponent(w, h, player_index=1, cw=int(cw * 0.72), ch=int(ch * 0.72))
        else:
            self._draw_side_opponent(w, h, player_index=1, side="left", cw=int(cw * 0.56), ch=int(ch * 0.56))
            self._draw_top_opponent(w, h, player_index=2, cw=int(cw * 0.62), ch=int(ch * 0.62))
            self._draw_side_opponent(w, h, player_index=3, side="right", cw=int(cw * 0.56), ch=int(ch * 0.56))

        # 3. Center Table: Draw Pile + Discard Pile + Active Suit Badge
        self._draw_center_table(w, h, cw, ch)

        # 4. Status Banner
        self._draw_status_banner(w, h)

        # 5. Human Player Hand & Badge
        self._draw_human_hand(w, h, cw, ch)

        self._update_header_info()
        self._update_footer_buttons()

    def _draw_player_badge(
        self,
        cx: float,
        cy: float,
        player_index: int,
        is_active: bool,
    ) -> None:
        player = self.game.players[player_index]
        text = f"{player.name}   •   {len(player.hand)} كروت"
        if self.game.num_players == 4:
            text += f"   ({player.score})"

        bw = max(168, len(text) * 8 + 26)
        bh = 30
        fill = "#184A32" if is_active else "#0B251A"
        outline = ACCENT_GOLD if is_active else "#2A5B43"
        width = 2 if is_active else 1

        draw_rounded_rect(
            self.canvas,
            cx - bw / 2,
            cy - bh / 2,
            cx + bw / 2,
            cy + bh / 2,
            radius=15,
            fill=fill,
            outline=outline,
            width=width,
        )
        self.canvas.create_text(
            cx,
            cy,
            text=text,
            font=(FONT_MAIN, 10, "bold" if is_active else "normal"),
            fill=ACCENT_GOLD if is_active else TEXT_LIGHT,
        )

    def _draw_top_opponent(
        self, w: int, h: int, player_index: int, cw: int, ch: int
    ) -> None:
        player = self.game.players[player_index]
        is_active = self.game.current_player_index == player_index and not self.game.is_round_over
        cx = w / 2
        badge_y = 24
        cards_y = badge_y + 22 + ch / 2
        self.player_anchors[player_index] = (cx, cards_y)

        self._draw_player_badge(cx, badge_y, player_index, is_active)

        n = len(player.hand)
        if n == 0:
            return
        max_span = min(w * 0.48, 420)
        spacing = min(cw * 0.42, (max_span - cw) / max(1, n - 1)) if n > 1 else 0
        total_w = cw + spacing * (n - 1)
        start_x = cx - total_w / 2 + cw / 2

        back_img = self.assets.get_card_back(cw, ch, rotated=False, glow=False)
        for i in range(n):
            x = start_x + i * spacing
            self.canvas.create_image(x, cards_y, image=back_img)

    def _draw_side_opponent(
        self, w: int, h: int, player_index: int, side: str, cw: int, ch: int
    ) -> None:
        player = self.game.players[player_index]
        is_active = self.game.current_player_index == player_index and not self.game.is_round_over
        cy = h * 0.44
        if side == "left":
            cx = 74
            badge_x = 96
        else:
            cx = w - 74
            badge_x = w - 96

        self.player_anchors[player_index] = (cx, cy)

        n = len(player.hand)
        back_img = self.assets.get_card_back(cw, ch, rotated=True, glow=False)
        rot_h = cw  # height of rotated card
        max_span = min(h * 0.36, 230)
        spacing = min(rot_h * 0.36, (max_span - rot_h) / max(1, n - 1)) if n > 1 else 0
        total_h = rot_h + spacing * max(0, n - 1)
        start_y = cy - total_h / 2 + rot_h / 2

        for i in range(n):
            y = start_y + i * spacing
            self.canvas.create_image(cx, y, image=back_img)

        self._draw_player_badge(badge_x, cy - total_h / 2 - 26, player_index, is_active)

    def _draw_center_table(self, w: int, h: int, cw: int, ch: int) -> None:
        cy = h * 0.44
        gap = int(cw * 1.48)
        draw_x = w / 2 - gap * 0.62
        discard_x = w / 2 + gap * 0.25
        suit_x = discard_x + cw * 1.15

        self.draw_center = (draw_x, cy)
        self.discard_center = (discard_x, cy)

        # Should draw pile glow to nudge player?
        human_turn = (
            not self.game.is_round_over
            and self.game.current_player_index == 0
            and self.game.pending_wild_player is None
        )
        no_playable = human_turn and len(self.game.playable_cards(0)) == 0 and not self.game.has_drawn_this_turn
        deck_glow = (no_playable or (human_turn and not self.game.has_drawn_this_turn and self.hover_draw_pile))

        # Draw Pile (stacked effect)
        deck_count = len(self.game.deck)
        if deck_count > 0:
            layers = min(4, max(1, deck_count // 8 + 1))
            plain_back = self.assets.get_card_back(cw, ch, glow=False)
            top_back = self.assets.get_card_back(cw, ch, glow=deck_glow)
            for i in range(layers):
                ox = -i * 2.5
                oy = -i * 2.5
                img = top_back if i == layers - 1 else plain_back
                self.canvas.create_image(draw_x + ox, cy + oy, image=img)
            top_ox = -(layers - 1) * 2.5
            top_oy = -(layers - 1) * 2.5
            self.draw_pile_rect = (
                draw_x + top_ox - cw / 2,
                cy + top_oy - ch / 2,
                draw_x + top_ox + cw / 2,
                cy + top_oy + ch / 2,
            )
        else:
            # Empty deck placeholder
            draw_rounded_rect(
                self.canvas,
                draw_x - cw / 2,
                cy - ch / 2,
                draw_x + cw / 2,
                cy + ch / 2,
                radius=12,
                fill="#0C2E1E",
                outline="#326B4F",
                width=2,
            )
            self.canvas.create_text(
                draw_x, cy, text="فارغ", font=(FONT_MAIN, 11, "bold"), fill=TEXT_MUTED
            )
            self.draw_pile_rect = (
                draw_x - cw / 2,
                cy - ch / 2,
                draw_x + cw / 2,
                cy + ch / 2,
            )

        # Deck counter pill below draw pile
        pill_y = cy + ch / 2 + 22
        draw_rounded_rect(
            self.canvas,
            draw_x - 54,
            pill_y - 13,
            draw_x + 54,
            pill_y + 13,
            radius=13,
            fill="#0A2318",
            outline=ACCENT_GOLD if no_playable else "#295C42",
            width=2 if no_playable else 1,
        )
        self.canvas.create_text(
            draw_x,
            pill_y,
            text=f"السحب ({deck_count})",
            font=(FONT_MAIN, 9, "bold"),
            fill=ACCENT_GOLD if no_playable else TEXT_LIGHT,
        )

        # Discard Pile (show previous card subtly underneath for realism)
        if len(self.game.discard_pile) >= 2:
            prev_card = self.game.discard_pile[-2]
            prev_img = self.assets.get_card_face(prev_card, cw, ch, state="dimmed")
            self.canvas.create_image(discard_x - 7, cy + 5, image=prev_img)

        top_card = self.game.top_card
        top_img = self.assets.get_card_face(top_card, cw, ch, state="normal")
        self.canvas.create_image(discard_x, cy, image=top_img)

        # Label below discard pile
        self.canvas.create_text(
            discard_x,
            pill_y,
            text="الكارت الحالي",
            font=(FONT_MAIN, 9, "bold"),
            fill=TEXT_MUTED,
        )

        # Active Suit Badge + Turn Direction Indicator
        suit = self.game.active_suit
        info = SUIT_INFO[suit]
        is_wild_active = top_card.rank == "8"
        bx0, by0, bx1, by1 = suit_x - 52, cy - 64, suit_x + 52, cy + 48

        draw_rounded_rect(
            self.canvas,
            bx0,
            by0,
            bx1,
            by1,
            radius=18,
            fill="#FAF7EE",
            outline=ACCENT_GOLD if is_wild_active else "#C9C2B0",
            width=3 if is_wild_active else 2,
        )
        self.canvas.create_text(
            suit_x,
            by0 + 16,
            text="النوع المطلوب",
            font=(FONT_MAIN, 8, "bold"),
            fill="#56665C",
        )
        suit_icon = self.assets.get_suit_icon(suit, size=44, variant="color")
        self.canvas.create_image(suit_x, by0 + 58, image=suit_icon)
        suit_text_col = RED_ACCENT if info["color"] == "red" else "#1E242B"
        self.canvas.create_text(
            suit_x,
            by1 - 14,
            text=info["ar"],
            font=(FONT_MAIN, 10, "bold"),
            fill=suit_text_col,
        )

        # Persistent Turn Direction Pill
        dir_y = by1 + 20
        dir_txt = "↻ مع العقارب" if self.game.direction == 1 else "↺ عكس العقارب"
        dir_col = "#7BD8A4" if self.game.direction == 1 else "#FF9D5C"
        draw_rounded_rect(
            self.canvas,
            suit_x - 54,
            dir_y - 13,
            suit_x + 54,
            dir_y + 13,
            radius=13,
            fill="#0A2318",
            outline=dir_col,
            width=1,
        )
        self.canvas.create_text(
            suit_x,
            dir_y,
            text=dir_txt,
            font=(FONT_MAIN, 8, "bold"),
            fill=dir_col,
        )

    def _draw_status_banner(self, w: int, h: int) -> None:
        if not self.status_message:
            return
        cy = h * 0.645
        bw = min(w - 80, max(320, len(self.status_message) * 9 + 52))
        bh = 36
        draw_rounded_rect(
            self.canvas,
            w / 2 - bw / 2,
            cy - bh / 2,
            w / 2 + bw / 2,
            cy + bh / 2,
            radius=18,
            fill="#0A2318",
            outline=self.status_accent,
            width=2,
        )
        self.canvas.create_text(
            w / 2,
            cy,
            text=self.status_message,
            font=(FONT_MAIN, 11, "bold"),
            fill=TEXT_LIGHT,
        )

    def _draw_human_hand(self, w: int, h: int, cw: int, ch: int) -> None:
        player = self.game.players[0]
        hand = player.hand
        n = len(hand)
        cy = h - ch * 0.56 - 24
        self.player_anchors[0] = (w / 2, cy)

        # Player badge at bottom-right corner
        human_active = (
            self.game.current_player_index == 0
            and not self.game.is_round_over
        )
        self._draw_player_badge(w - 115, h - 24, 0, human_active)

        if n == 0:
            return

        # Compute clean responsive spacing so all cards fit comfortably
        max_hand_w = w - 120
        ideal_step = int(cw * 0.72)
        if n > 1:
            step = min(ideal_step, (max_hand_w - cw) / (n - 1))
            step = max(28, step)
        else:
            step = 0

        total_w = cw + step * (n - 1)
        start_x = (w - total_w) / 2 + cw / 2

        can_interact = (
            human_active
            and self.game.pending_wild_player is None
            and not self.is_animating
            and self.active_overlay is None
        )

        # Draw cards left-to-right; draw hovered card slightly lifted
        for idx, card in enumerate(hand):
            playable = can_interact and self.game.can_play(card)
            is_hovered = can_interact and (self.hovered_card_index == idx) and playable

            if is_hovered:
                state = "hover"
                lift = 24
            elif can_interact:
                state = "playable" if playable else "dimmed"
                lift = 6 if playable else 0
            else:
                state = "normal"
                lift = 0

            cx = start_x + idx * step
            card_y = cy - lift
            img = self.assets.get_card_face(card, cw, ch, state=state)
            self.canvas.create_image(cx, card_y, image=img)

            # Hitbox: exposed slice for overlapped cards, full width for rightmost card
            hit_x1 = cx - cw / 2
            hit_x2 = cx + cw / 2 if idx == n - 1 else min(cx + cw / 2, cx - cw / 2 + step + 8)
            hit_y1 = card_y - ch / 2
            hit_y2 = card_y + ch / 2
            self.human_card_rects.append((idx, hit_x1, hit_y1, hit_x2, hit_y2))

    # ------------------------------------------------------------------
    # Mouse Events
    # ------------------------------------------------------------------
    def _hit_test_human_card(self, mx: float, my: float) -> Optional[int]:
        # Check from rightmost (topmost in z-order) to leftmost
        for idx, x1, y1, x2, y2 in reversed(self.human_card_rects):
            if x1 <= mx <= x2 and y1 <= my <= y2:
                return idx
        return None

    def _hit_test_draw_pile(self, mx: float, my: float) -> bool:
        x1, y1, x2, y2 = self.draw_pile_rect
        return x1 <= mx <= x2 and y1 <= my <= y2

    def _on_mouse_move(self, event: tk.Event) -> None:
        if self.is_animating or self.active_overlay is not None or self.game.is_round_over:
            self.canvas.configure(cursor="")
            return

        human_turn = (
            self.game.current_player_index == 0
            and self.game.pending_wild_player is None
        )
        if not human_turn:
            if self.hovered_card_index is not None or self.hover_draw_pile:
                self.hovered_card_index = None
                self.hover_draw_pile = False
                self.render()
            self.canvas.configure(cursor="")
            return

        hit_card = self._hit_test_human_card(event.x, event.y)
        hit_draw = (hit_card is None) and self._hit_test_draw_pile(event.x, event.y)

        hand = self.game.players[0].hand
        hover_playable = (
            hit_card is not None
            and 0 <= hit_card < len(hand)
            and self.game.can_play(hand[hit_card])
        )
        can_draw_hover = hit_draw and not self.game.has_drawn_this_turn

        cursor = "hand2" if (hover_playable or can_draw_hover) else ""
        self.canvas.configure(cursor=cursor)

        new_hover_idx = hit_card if hover_playable else None
        if new_hover_idx != self.hovered_card_index or can_draw_hover != self.hover_draw_pile:
            self.hovered_card_index = new_hover_idx
            self.hover_draw_pile = can_draw_hover
            self.render()

    def _on_mouse_leave(self, _event: tk.Event) -> None:
        if self.hovered_card_index is not None or self.hover_draw_pile:
            self.hovered_card_index = None
            self.hover_draw_pile = False
            if not self.is_animating:
                self.render()

    def _on_canvas_click(self, event: tk.Event) -> None:
        if (
            self.is_animating
            or self.active_overlay is not None
            or self.game.is_round_over
            or self.game.current_player_index != 0
            or self.game.pending_wild_player is not None
        ):
            return

        hit_idx = self._hit_test_human_card(event.x, event.y)
        if hit_idx is not None:
            hand = self.game.players[0].hand
            if 0 <= hit_idx < len(hand):
                card = hand[hit_idx]
                if self.game.can_play(card):
                    # Source coordinates of clicked card for smooth glide animation
                    _, x1, y1, x2, y2 = self.human_card_rects[hit_idx]
                    src = ((x1 + x2) / 2, (y1 + y2) / 2)
                    self._play_human_card(card, src)
                else:
                    self.sounds.invalid_move()
                    suit_ar = SUIT_INFO[self.game.active_suit]["ar"]
                    self.status_message = f"لا يمكن لعب هذا الكارت — طابق ({suit_ar}) أو الرقم ({self.game.top_card.rank}) أو العب 8"
                    self.status_accent = RED_ACCENT
                    self.render()
            return

        if self._hit_test_draw_pile(event.x, event.y):
            self._human_draw_action()

    # ------------------------------------------------------------------
    # Smooth Card Glide Animation
    # ------------------------------------------------------------------
    def _animate_card(
        self,
        img,
        start_xy: Tuple[float, float],
        end_xy: Tuple[float, float],
        on_done: Callable[[], None],
        steps: int = 10,
        interval_ms: int = 16,
    ) -> None:
        self.is_animating = True
        self._update_footer_buttons()
        item = self.canvas.create_image(start_xy[0], start_xy[1], image=img)

        def step_fn(frame: int) -> None:
            if frame >= steps:
                self.canvas.delete(item)
                self.is_animating = False
                on_done()
                return
            t = (frame + 1) / steps
            # Ease-out cubic for silky card throw feel
            eased = 1 - (1 - t) ** 3
            nx = start_xy[0] + (end_xy[0] - start_xy[0]) * eased
            ny = start_xy[1] + (end_xy[1] - start_xy[1]) * eased
            self.canvas.coords(item, nx, ny)
            self.root.after(interval_ms, lambda: step_fn(frame + 1))

        step_fn(0)

    # ------------------------------------------------------------------
    # Gameplay Flow
    # ------------------------------------------------------------------
    def _set_turn_status(self) -> None:
        if self.game.is_round_over:
            return
        if self.game.current_player_index == 0:
            playable = self.game.playable_cards(0)
            if playable:
                self.status_message = "دورك الآن — اختر كارتاً مطابقاً أو العب الثمانية المجنونة"
                self.status_accent = ACCENT_GOLD
            else:
                self.status_message = "لا يوجد كارت مناسب في يدك — اضغط على كومة السحب"
                self.status_accent = "#5EC98F"
        else:
            p = self.game.current_player
            self.status_message = f"دور {p.name}..."
            self.status_accent = "#7BA892"

    def _play_human_card(self, card: Card, src_xy: Tuple[float, float]) -> None:
        self.hovered_card_index = None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        cw, ch = self._card_dimensions(w, h)
        card_img = self.assets.get_card_face(card, cw, ch, state="normal")

        # Temporarily remove visual card during flight by committing after animation
        def finish() -> None:
            res = self.game.play_card(0, card)
            if not res.success:
                self.render()
                return
            if card.rank in ("8", "7", "10", "A"):
                self.sounds.crazy_eight()
            else:
                self.sounds.play_card()

            if self.game.is_round_over:
                self.render()
                self._handle_round_over()
                return

            if res.needs_suit_choice:
                self.status_message = "لعبت الثمانية المجنونة! اختر النوع الجديد"
                self.status_accent = ACCENT_GOLD
                self.render()
                self._show_suit_picker()
                return

            if res.effect == "skip" and res.affected_player_index is not None:
                skipped_name = self.game.players[res.affected_player_index].name
                self.status_message = f"⏭ كارت 7! تم تخطي دور {skipped_name} هذه الجولة"
                self.status_accent = ACCENT_GOLD
            elif res.effect == "reverse":
                dir_txt = "مع العقارب ↻" if self.game.direction == 1 else "عكس العقارب ↺"
                self.status_message = f"⇄ كارت 10! تم عكس اتجاه اللعب طوال المباراة ({dir_txt})"
                self.status_accent = "#FF9D5C"
            elif res.effect == "draw1_skip" and res.affected_player_index is not None:
                victim_name = self.game.players[res.affected_player_index].name
                self.status_message = f"+1 ⏭ كارت 1 (آص)! {victim_name} سحب كارتاً وتم تخطي دوره"
                self.status_accent = "#FF6B6B"
            else:
                self._set_turn_status()

            self.render()
            if self.game.current_player.is_human:
                self.ai_after_id = self.root.after(1000, self._prompt_human_turn)
            else:
                self._schedule_ai_if_needed()

        self._animate_card(card_img, src_xy, self.discard_center, finish)

    def _human_draw_action(self) -> None:
        if (
            self.is_animating
            or self.active_overlay is not None
            or self.game.is_round_over
            or self.game.current_player_index != 0
            or self.game.pending_wild_player is not None
            or self.game.has_drawn_this_turn
        ):
            return

        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        cw, ch = self._card_dimensions(w, h)
        back_img = self.assets.get_card_back(cw, ch)
        target_xy = self.player_anchors.get(0, (w / 2, h - 100))

        self.sounds.draw_card()

        def finish_draw() -> None:
            drawn, reshuffled = self.game.draw_card(0)
            if drawn is None:
                self.status_message = "لا توجد كروت متبقية للسحب — يمكنك تخطي الدور"
                self.status_accent = RED_ACCENT
                self.render()
                return

            prefix = "تم إعادة خلط الورق • " if reshuffled else ""
            if self.game.can_play(drawn) or self.game.playable_cards(0):
                self.status_message = f"{prefix}سحبت ({drawn.label_ar}) — يمكنك اللعب الآن أو تخطي الدور"
                self.status_accent = ACCENT_GOLD
                self.render()
            else:
                self.status_message = f"{prefix}سحبت ({drawn.label_ar}) — لا يوجد كارت مناسب، ينتقل الدور..."
                self.status_accent = "#7BA892"
                self.render()
                self.ai_after_id = self.root.after(780, self._auto_pass_human)

        self._animate_card(back_img, self.draw_center, target_xy, finish_draw, steps=8)

    def _auto_pass_human(self) -> None:
        self.ai_after_id = None
        if self.game.current_player_index == 0 and not self.game.is_round_over:
            self.game.pass_turn(0)
            self._set_turn_status()
            self.render()
            self._schedule_ai_if_needed()

    def _human_pass_action(self) -> None:
        if (
            self.is_animating
            or self.active_overlay is not None
            or self.game.is_round_over
            or self.game.current_player_index != 0
        ):
            return
        self._cancel_ai_timer()
        self.game.pass_turn(0)
        self._set_turn_status()
        self.render()
        self._schedule_ai_if_needed()

    def _schedule_ai_if_needed(self) -> None:
        self._cancel_ai_timer()
        if self.game.is_round_over or self.game.current_player.is_human:
            return
        self.ai_after_id = self.root.after(720, self._execute_ai_turn)

    def _execute_ai_turn(self) -> None:
        self.ai_after_id = None
        if self.game.is_round_over or self.game.current_player.is_human:
            return

        p_idx = self.game.current_player_index
        player = self.game.players[p_idx]
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        cw, ch = self._card_dimensions(w, h)
        src_xy = self.player_anchors.get(p_idx, (w / 2, 90))

        chosen_card, chosen_suit = self.game.choose_ai_move(p_idx)
        if chosen_card is not None:
            card_img = self.assets.get_card_face(chosen_card, cw, ch, state="normal")

            def finish_ai_play() -> None:
                res = self.game.play_card(p_idx, chosen_card, chosen_suit=chosen_suit)
                if chosen_card.rank == "8":
                    self.sounds.crazy_eight()
                    suit_info = SUIT_INFO[self.game.active_suit]
                    self.status_message = (
                        f"{player.name} لعب 8 واختار {suit_info['ar']} {suit_info['symbol']}!"
                    )
                    self.status_accent = ACCENT_GOLD
                elif res.effect == "skip" and res.affected_player_index is not None:
                    self.sounds.crazy_eight()
                    skipped_name = self.game.players[res.affected_player_index].name
                    self.status_message = f"⏭ {player.name} لعب 7 وتخطى دور {skipped_name}!"
                    self.status_accent = ACCENT_GOLD
                elif res.effect == "reverse":
                    self.sounds.crazy_eight()
                    dir_txt = "مع العقارب ↻" if self.game.direction == 1 else "عكس العقارب ↺"
                    self.status_message = f"⇄ {player.name} لعب 10 وعكس الاتجاه طوال اللعبة ({dir_txt})!"
                    self.status_accent = "#FF9D5C"
                elif res.effect == "draw1_skip" and res.affected_player_index is not None:
                    self.sounds.crazy_eight()
                    victim_name = self.game.players[res.affected_player_index].name
                    self.status_message = f"+1 ⏭ {player.name} لعب 1 (آص) — {victim_name} سحب كارتاً وتُخطّي دوره!"
                    self.status_accent = "#FF6B6B"
                else:
                    self.sounds.play_card()
                    self.status_message = f"{player.name} لعب {chosen_card.label_ar}"
                    self.status_accent = "#5EC98F"

                if self.game.is_round_over:
                    self.render()
                    self._handle_round_over()
                    return

                self.render()
                if self.game.current_player.is_human:
                    self.ai_after_id = self.root.after(900, self._prompt_human_turn)
                else:
                    self._schedule_ai_if_needed()

            self._animate_card(card_img, src_xy, self.discard_center, finish_ai_play)
            return

        # AI must draw a card
        back_img = self.assets.get_card_back(int(cw * 0.75), int(ch * 0.75))
        self.sounds.draw_card()

        def finish_ai_draw() -> None:
            drawn, _reshuffled = self.game.draw_card(p_idx)
            if drawn is not None and self.game.can_play(drawn):
                self.status_message = f"{player.name} سحب كارتاً وسيلعبه..."
                self.status_accent = "#7BA892"
                self.render()
                self.ai_after_id = self.root.after(550, self._execute_ai_turn)
            else:
                self.status_message = f"{player.name} سحب كارتاً وتخطى الدور"
                self.status_accent = "#7BA892"
                self.game.pass_turn(p_idx)
                self.render()
                if self.game.current_player.is_human:
                    self.ai_after_id = self.root.after(650, self._prompt_human_turn)
                else:
                    self._schedule_ai_if_needed()

        self._animate_card(back_img, self.draw_center, src_xy, finish_ai_draw, steps=8)

    def _prompt_human_turn(self) -> None:
        self.ai_after_id = None
        if not self.game.is_round_over and self.game.current_player_index == 0:
            self._set_turn_status()
            self.render()

    def _handle_round_over(self) -> None:
        self._cancel_ai_timer()
        if self.game.winner_index == 0:
            self.sounds.win_round()
        else:
            self.sounds.lose_round()
        self.root.after(350, self._show_round_over_overlay)

    # ------------------------------------------------------------------
    # Clean In-Window Overlays (Suit Picker, Round Over, Rules)
    # ------------------------------------------------------------------
    def _close_overlay(self) -> None:
        if self.active_overlay is not None:
            self.active_overlay.destroy()
            self.active_overlay = None
            self._update_footer_buttons()

    def _create_modal_card(self, width: int, height: int) -> tk.Frame:
        self._close_overlay()
        backdrop = tk.Frame(self.canvas_frame, bg="#061910")
        backdrop.place(relx=0.5, rely=0.5, anchor=tk.CENTER, width=width + 6, height=height + 6)
        backdrop.configure(highlightbackground=ACCENT_GOLD, highlightthickness=2)
        self.active_overlay = backdrop

        inner = tk.Frame(backdrop, bg=BG_OVERLAY, padx=24, pady=20)
        inner.pack(fill=tk.BOTH, expand=True)
        self._update_footer_buttons()
        return inner

    def _show_suit_picker(self) -> None:
        modal = self._create_modal_card(width=470, height=255)

        tk.Label(
            modal,
            text="الثمانية المجنونة!",
            font=(FONT_MAIN, 16, "bold"),
            fg=ACCENT_GOLD,
            bg=BG_OVERLAY,
        ).pack(pady=(0, 4))

        tk.Label(
            modal,
            text="اختر النوع الجديد الذي يجب على الجميع لعبه:",
            font=(FONT_MAIN, 11),
            fg=TEXT_LIGHT,
            bg=BG_OVERLAY,
        ).pack(pady=(0, 16))

        row = tk.Frame(modal, bg=BG_OVERLAY)
        row.pack(fill=tk.X, expand=True)

        for suit in SUITS:
            info = SUIT_INFO[suit]
            icon = self.assets.get_suit_icon(suit, size=48, variant="color")
            fg_col = RED_ACCENT if info["color"] == "red" else "#1B2028"

            card_btn = tk.Button(
                row,
                text=info["ar"],
                image=icon,
                compound=tk.TOP,
                font=(FONT_MAIN, 11, "bold"),
                fg=fg_col,
                bg="#FAF7EE",
                activebackground="#FFF3CC",
                activeforeground=fg_col,
                bd=0,
                relief=tk.FLAT,
                padx=10,
                pady=12,
                cursor="hand2",
                command=lambda s=suit: self._pick_wild_suit(s),
            )
            card_btn.image = icon  # keep reference
            card_btn.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)
            card_btn.bind("<Enter>", lambda _e, b=card_btn: b.configure(bg="#FFF3CC"))
            card_btn.bind("<Leave>", lambda _e, b=card_btn: b.configure(bg="#FAF7EE"))

    def _pick_wild_suit(self, suit: str) -> None:
        self._close_overlay()
        self.game.choose_wild_suit(suit)
        info = SUIT_INFO[suit]
        self.status_message = f"اخترت {info['ar']} {info['symbol']}!"
        self.status_accent = ACCENT_GOLD
        self.render()
        self._schedule_ai_if_needed()

    def _show_round_over_overlay(self) -> None:
        winner = self.game.players[self.game.winner_index or 0]
        human_won = self.game.winner_index == 0

        h = 330 if self.game.num_players == 2 else 390
        modal = self._create_modal_card(width=460, height=h)

        title = "🎉 مبروك! فزت بالجولة!" if human_won else f"انتهت الجولة — فاز {winner.name}"
        tk.Label(
            modal,
            text=title,
            font=(FONT_MAIN, 16, "bold"),
            fg=ACCENT_GOLD if human_won else "#F08080",
            bg=BG_OVERLAY,
        ).pack(pady=(2, 6))

        tk.Label(
            modal,
            text=f"حصل {winner.name} على +{self.game.last_round_points} نقطة من أوراق الخصوم",
            font=(FONT_MAIN, 10),
            fg=TEXT_MUTED,
            bg=BG_OVERLAY,
        ).pack(pady=(0, 14))

        # Scoreboard table
        board = tk.Frame(modal, bg=BG_PANEL, padx=14, pady=10)
        board.pack(fill=tk.X, pady=(0, 18))

        sorted_players = sorted(self.game.players, key=lambda p: p.score, reverse=True)
        for rank_i, p in enumerate(sorted_players, start=1):
            r = tk.Frame(board, bg=BG_PANEL)
            r.pack(fill=tk.X, pady=4)
            is_win = p is winner
            fg = ACCENT_GOLD if is_win else TEXT_LIGHT
            tk.Label(
                r,
                text=f"{rank_i}. {p.name}",
                font=(FONT_MAIN, 11, "bold" if is_win else "normal"),
                fg=fg,
                bg=BG_PANEL,
                anchor="e",
            ).pack(side=tk.RIGHT)
            tk.Label(
                r,
                text=f"{p.score} نقطة",
                font=(FONT_MAIN, 11, "bold"),
                fg=fg,
                bg=BG_PANEL,
                anchor="w",
            ).pack(side=tk.LEFT)

        btn_row = tk.Frame(modal, bg=BG_OVERLAY)
        btn_row.pack(fill=tk.X)

        next_btn = self._make_btn(btn_row, "الجولة التالية ◀", self._start_next_round, width=16, primary=True)
        next_btn.pack(side=tk.RIGHT, padx=(6, 0), expand=True, fill=tk.X)

        reset_btn = self._make_btn(btn_row, "مباراة جديدة", self._start_new_match, width=14)
        reset_btn.pack(side=tk.LEFT, padx=(0, 6), expand=True, fill=tk.X)

    def _show_rules_overlay(self) -> None:
        modal = self._create_modal_card(width=540, height=455)

        tk.Label(
            modal,
            text="قواعد وقوى الكروت — الثمانية المجنونة",
            font=(FONT_MAIN, 15, "bold"),
            fg=ACCENT_GOLD,
            bg=BG_OVERLAY,
        ).pack(pady=(0, 10))

        rules = [
            "• الهدف: تخلّص من كل الكروت في يدك قبل الخصوم.",
            "• في دورك، العب كارتاً يطابق الكارت الظاهر في النوع (♠ ♥ ♦ ♣) أو في الرقم.",
            "• كارت 8 (الجوكر): يُلعب في أي وقت وعلى أي كارت وتختار بعده النوع الجديد.",
            "• كارت 7 (⏭ تخطي): يتخطى دور اللاعب التالي مرة واحدة في هذه الجولة.",
            "• كارت 10 (⇄ عكس الاتجاه): يعكس اتجاه الأدوار طوال اللعبة بالكامل حتى يُلعب 10 آخر!",
            "• كارت 1 / الآص (+1 ⏭): يجبر اللاعب التالي على سحب كارت واحد ويتخطى دوره هذه الجولة.",
            "• إذا لم تجد كارتاً مناسباً، اسحب كارتاً من كومة السحب.",
        ]

        box = tk.Frame(modal, bg=BG_PANEL, padx=16, pady=12)
        box.pack(fill=tk.BOTH, expand=True, pady=(0, 16))

        for line in rules:
            tk.Label(
                box,
                text=line,
                font=(FONT_MAIN, 10),
                fg=TEXT_LIGHT,
                bg=BG_PANEL,
                justify=tk.RIGHT,
                anchor="e",
                wraplength=440,
            ).pack(fill=tk.X, pady=4)

        close_btn = self._make_btn(modal, "فهمت — العودة للعب", self._close_overlay, width=20, primary=True)
        close_btn.pack()


def main() -> None:
    root = tk.Tk()
    CrazyEightsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
