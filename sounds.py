"""
Crazy Eights (الثمانية المجنونة) - Lightweight Windows Sound Effects
Uses built-in winsound in background threads so UI never blocks.
"""

from __future__ import annotations

import threading

try:
    import winsound

    HAS_WINSOUND = True
except ImportError:
    HAS_WINSOUND = False


class SoundManager:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def _play_sequence(self, notes: list[tuple[int, int]]) -> None:
        if not self.enabled or not HAS_WINSOUND:
            return

        def worker() -> None:
            for freq, dur in notes:
                try:
                    winsound.Beep(freq, dur)
                except Exception:
                    break

        threading.Thread(target=worker, daemon=True).start()

    def play_card(self) -> None:
        self._play_sequence([(520, 40), (660, 45)])

    def draw_card(self) -> None:
        self._play_sequence([(390, 45)])

    def crazy_eight(self) -> None:
        self._play_sequence([(587, 65), (784, 65), (1046, 110)])

    def invalid_move(self) -> None:
        self._play_sequence([(210, 80)])

    def win_round(self) -> None:
        self._play_sequence([(523, 90), (659, 90), (784, 90), (1046, 220)])

    def lose_round(self) -> None:
        self._play_sequence([(440, 110), (392, 110), (330, 180)])
