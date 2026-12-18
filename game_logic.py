"""
Crazy Eights (الثمانية المجنونة) - Core Game Logic & AI Engine
Includes Special Power Cards:
- 8  : Wild Card — choose the new active suit.
- 7  : Skip — skips the next player's turn (this turn only).
- 10 : Reverse — reverses turn direction permanently for the rest of the game (until another 10).
- A (1): Draw 1 & Skip — next player draws 1 card and loses their turn (this turn only).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

SUITS = ("spades", "hearts", "diamonds", "clubs")
RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
POWER_RANKS = ("A", "7", "8", "10")

SUIT_INFO = {
    "spades": {"symbol": "♠", "ar": "بستوني", "en": "Spades", "color": "black"},
    "hearts": {"symbol": "♥", "ar": "كوبة", "en": "Hearts", "color": "red"},
    "diamonds": {"symbol": "♦", "ar": "ديناري", "en": "Diamonds", "color": "red"},
    "clubs": {"symbol": "♣", "ar": "سباتي", "en": "Clubs", "color": "black"},
}

RANK_ORDER = {r: i for i, r in enumerate(RANKS)}
SUIT_ORDER = {s: i for i, s in enumerate(SUITS)}


@dataclass(frozen=True)
class Card:
    suit: str
    rank: str

    @property
    def color(self) -> str:
        return SUIT_INFO[self.suit]["color"]

    @property
    def symbol(self) -> str:
        return SUIT_INFO[self.suit]["symbol"]

    @property
    def points(self) -> int:
        if self.rank == "8":
            return 50
        if self.rank in ("A", "7", "10"):
            return 20
        if self.rank in ("J", "Q", "K"):
            return 10
        return int(self.rank)

    @property
    def label_ar(self) -> str:
        display_rank = "1 (آص)" if self.rank == "A" else self.rank
        return f"{display_rank} {SUIT_INFO[self.suit]['ar']} {self.symbol}"

    def sort_key(self) -> Tuple[int, int]:
        return (SUIT_ORDER[self.suit], RANK_ORDER[self.rank])


@dataclass
class Player:
    name: str
    is_human: bool
    hand: List[Card] = field(default_factory=list)
    score: int = 0

    def sort_hand(self) -> None:
        self.hand.sort(key=lambda c: c.sort_key())

    def hand_points(self) -> int:
        return sum(c.points for c in self.hand)


@dataclass
class PlayResult:
    success: bool
    needs_suit_choice: bool = False
    effect: Optional[str] = None  # 'skip', 'reverse', 'draw1_skip', 'wild'
    affected_player_index: Optional[int] = None
    drawn_card: Optional[Card] = None
    reshuffled: bool = False


class CrazyEightsGame:
    """Complete state and rules manager for Crazy Eights (2 or 4 players)."""

    def __init__(
        self,
        num_players: int = 4,
        human_names: Optional[List[str]] = None,
    ) -> None:
        if human_names is not None:
            if not (2 <= len(human_names) <= 4):
                raise ValueError("Rooms support 2, 3, or 4 players")
            self.num_players = len(human_names)
            self.players = [Player(name=n, is_human=True) for n in human_names]
        else:
            if num_players not in (2, 3, 4):
                num_players = 4
            self.num_players = num_players
            self.players = self._create_players(num_players)
        self.round_number = 0
        self.direction: int = 1  # +1 clockwise, -1 counter-clockwise (persists across rounds!)
        self.deck: List[Card] = []
        self.discard_pile: List[Card] = []
        self.active_suit: str = "spades"
        self.current_player_index: int = 0
        self.winner_index: Optional[int] = None
        self.last_round_points: int = 0
        self.has_drawn_this_turn: bool = False
        self.pending_wild_player: Optional[int] = None
        self.start_new_round()

    def _create_players(self, num_players: int) -> List[Player]:
        if num_players == 2:
            return [
                Player(name="أنت", is_human=True),
                Player(name="الكمبيوتر", is_human=False),
            ]
        if num_players == 3:
            return [
                Player(name="أنت", is_human=True),
                Player(name="سارة (AI)", is_human=False),
                Player(name="عمر (AI)", is_human=False),
            ]
        return [
            Player(name="أنت", is_human=True),
            Player(name="سارة (AI)", is_human=False),
            Player(name="عمر (AI)", is_human=False),
            Player(name="ليلى (AI)", is_human=False),
        ]

    def set_num_players(self, num_players: int) -> None:
        self.num_players = num_players if num_players in (2, 3, 4) else 4
        self.round_number = 0
        self.direction = 1
        self.players = self._create_players(self.num_players)
        self.start_new_round()

    def reset_match(self) -> None:
        self.round_number = 0
        self.direction = 1
        for p in self.players:
            p.score = 0
        self.start_new_round()

    def start_new_round(self) -> None:
        """Starts a new round. Note: self.direction persists across the whole match!"""
        self.round_number += 1
        self.deck = [Card(suit=s, rank=r) for s in SUITS for r in RANKS]
        random.shuffle(self.deck)

        cards_per_player = 7 if self.num_players == 2 else 5
        for p in self.players:
            p.hand = [self.deck.pop() for _ in range(cards_per_player)]
            if p.is_human:
                p.sort_hand()

        # Avoid starting on a special power card (8, 7, 10, A) for a clean round start
        first_card = self.deck.pop()
        while first_card.rank in POWER_RANKS:
            insert_pos = random.randint(0, len(self.deck))
            self.deck.insert(insert_pos, first_card)
            first_card = self.deck.pop()

        self.discard_pile = [first_card]
        self.active_suit = first_card.suit
        self.current_player_index = 0
        self.winner_index = None
        self.last_round_points = 0
        self.has_drawn_this_turn = False
        self.pending_wild_player = None

    @property
    def top_card(self) -> Card:
        return self.discard_pile[-1]

    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_index]

    @property
    def is_round_over(self) -> bool:
        return self.winner_index is not None

    def next_index(self, from_index: Optional[int] = None, steps: int = 1) -> int:
        base = self.current_player_index if from_index is None else from_index
        return (base + self.direction * steps) % self.num_players

    def can_play(self, card: Card) -> bool:
        if self.is_round_over:
            return False
        if card.rank == "8":
            return True
        return card.suit == self.active_suit or card.rank == self.top_card.rank

    def playable_cards(self, player_index: int) -> List[Card]:
        return [c for c in self.players[player_index].hand if self.can_play(c)]

    def _replenish_deck_if_needed(self) -> bool:
        if self.deck:
            return False
        if len(self.discard_pile) <= 1:
            return False
        top = self.discard_pile.pop()
        self.deck = self.discard_pile
        random.shuffle(self.deck)
        self.discard_pile = [top]
        return True

    def _draw_one_for(self, player_index: int) -> Tuple[Optional[Card], bool]:
        reshuffled = self._replenish_deck_if_needed()
        if not self.deck:
            return None, reshuffled
        card = self.deck.pop()
        player = self.players[player_index]
        player.hand.append(card)
        if player.is_human:
            player.sort_hand()
        return card, reshuffled

    def draw_card(self, player_index: int) -> Tuple[Optional[Card], bool]:
        if self.is_round_over or player_index != self.current_player_index:
            return None, False
        card, reshuffled = self._draw_one_for(player_index)
        self.has_drawn_this_turn = True
        return card, reshuffled

    def play_card(
        self, player_index: int, card: Card, chosen_suit: Optional[str] = None
    ) -> PlayResult:
        """
        Plays a card and applies any special power:
        - 8  : Wild (requires suit choice if chosen_suit is None)
        - 7  : Skip next player once (step=2)
        - 10 : Reverse direction permanently for the rest of the game
               (in 4P advances 1 in new direction; in 2P gives current player another turn)
        - A (1): Next player draws 1 card and is skipped once (step=2)
        """
        if self.is_round_over or player_index != self.current_player_index:
            return PlayResult(success=False)
        player = self.players[player_index]
        if card not in player.hand or not self.can_play(card):
            return PlayResult(success=False)

        player.hand.remove(card)
        self.discard_pile.append(card)

        # Winning on last card immediately ends the round
        if len(player.hand) == 0:
            self.active_suit = chosen_suit if chosen_suit in SUITS else card.suit
            self._finish_round(player_index)
            return PlayResult(success=True)

        # Power: 8 (Crazy Eight Wild)
        if card.rank == "8":
            if chosen_suit in SUITS:
                self.active_suit = chosen_suit
                self._advance_turn(steps=1)
                return PlayResult(success=True, effect="wild")
            else:
                self.pending_wild_player = player_index
                return PlayResult(success=True, needs_suit_choice=True, effect="wild")

        self.active_suit = card.suit

        # Power: 7 (Skip next player once this round)
        if card.rank == "7":
            skipped = self.next_index(player_index, steps=1)
            self._advance_turn(steps=2)
            return PlayResult(success=True, effect="skip", affected_player_index=skipped)

        # Power: 10 (Reverse turn order permanently for the rest of the game)
        if card.rank == "10":
            self.direction *= -1
            if self.num_players == 2:
                # In 2-player mode, reversing bounces turn back to current player
                self.has_drawn_this_turn = False
                return PlayResult(
                    success=True,
                    effect="reverse",
                    affected_player_index=self.next_index(player_index, steps=1),
                )
            self._advance_turn(steps=1)
            return PlayResult(success=True, effect="reverse")

        # Power: A / 1 (Next player draws 1 card and is skipped once)
        if card.rank == "A":
            victim = self.next_index(player_index, steps=1)
            drawn, reshuffled = self._draw_one_for(victim)
            self._advance_turn(steps=2)
            return PlayResult(
                success=True,
                effect="draw1_skip",
                affected_player_index=victim,
                drawn_card=drawn,
                reshuffled=reshuffled,
            )

        # Standard card
        self._advance_turn(steps=1)
        return PlayResult(success=True)

    def choose_wild_suit(self, suit: str) -> bool:
        if self.pending_wild_player is None or suit not in SUITS:
            return False
        self.active_suit = suit
        self.pending_wild_player = None
        self._advance_turn(steps=1)
        return True

    def pass_turn(self, player_index: int) -> bool:
        if self.is_round_over or player_index != self.current_player_index:
            return False
        self._advance_turn(steps=1)
        return True

    def _advance_turn(self, steps: int = 1) -> None:
        self.has_drawn_this_turn = False
        self.current_player_index = (
            self.current_player_index + self.direction * steps
        ) % self.num_players

    def _finish_round(self, winner_index: int) -> None:
        self.winner_index = winner_index
        points = sum(
            p.hand_points()
            for i, p in enumerate(self.players)
            if i != winner_index
        )
        self.last_round_points = points
        self.players[winner_index].score += points
        self.pending_wild_player = None

    def choose_ai_move(self, player_index: int) -> Tuple[Optional[Card], Optional[str]]:
        """
        Smart AI aware of power cards:
        - Prioritizes attacking next player with A (+1 & Skip) or 7 (Skip) when next player is low on cards!
        - Saves 8s for when no non-8 card is playable.
        """
        player = self.players[player_index]
        playable = self.playable_cards(player_index)
        if not playable:
            return None, None

        non_eights = [c for c in playable if c.rank != "8"]
        eights = [c for c in playable if c.rank == "8"]

        suit_counts: Dict[str, int] = {s: 0 for s in SUITS}
        suit_points: Dict[str, int] = {s: 0 for s in SUITS}
        for c in player.hand:
            if c.rank != "8":
                suit_counts[c.suit] += 1
                suit_points[c.suit] += c.points

        next_p = self.players[self.next_index(player_index, steps=1)]
        next_is_danger = len(next_p.hand) <= 2

        if non_eights:
            def score_card(c: Card) -> Tuple[float, int]:
                s = c.points * 1.2 + suit_counts[c.suit] * 3.2
                if c.rank == "A":
                    s += 18 if next_is_danger else 6
                elif c.rank == "7":
                    s += 14 if next_is_danger else 4
                elif c.rank == "10":
                    s += 8 if next_is_danger else 2
                return (s, c.points)

            best_card = max(non_eights, key=score_card)
            return best_card, None

        chosen_card = eights[0]
        best_suit = max(SUITS, key=lambda s: (suit_counts[s], suit_points[s]))
        return chosen_card, best_suit
