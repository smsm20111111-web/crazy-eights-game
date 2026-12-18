"""
Crazy Eights — Thread-Safe Multiplayer Room Manager (2, 3, or 4 Human Players)
No bots: pure human-vs-human rooms over local Wi-Fi or web.
"""

from __future__ import annotations

import random
import secrets
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from game_logic import Card, CrazyEightsGame, SUITS

CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_TTL_SECONDS = 4 * 3600


@dataclass
class RoomMember:
    player_id: str
    name: str
    joined_at: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)


@dataclass
class Room:
    code: str
    max_players: int
    host_id: str
    members: List[RoomMember] = field(default_factory=list)
    status: str = "waiting"  # "waiting" | "playing"
    game: Optional[CrazyEightsGame] = None
    version: int = 1
    event_id: int = 0
    last_event: Optional[Dict[str, Any]] = None
    updated_at: float = field(default_factory=time.time)

    def bump(self, event: Optional[Dict[str, Any]] = None) -> None:
        self.version += 1
        self.updated_at = time.time()
        if event is not None:
            self.event_id += 1
            event["id"] = self.event_id
            self.last_event = event

    def member_index(self, player_id: str) -> Optional[int]:
        for i, m in enumerate(self.members):
            if m.player_id == player_id:
                return i
        return None


def _card_dict(c: Card) -> Dict[str, str]:
    return {"suit": c.suit, "rank": c.rank}


class RoomManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rooms: Dict[str, Room] = {}

    def _cleanup_expired(self) -> None:
        now = time.time()
        expired = [
            code for code, r in self._rooms.items() if now - r.updated_at > ROOM_TTL_SECONDS
        ]
        for code in expired:
            del self._rooms[code]

    def _generate_code(self) -> str:
        for _ in range(100):
            code = "".join(random.choice(CODE_ALPHABET) for _ in range(4))
            if code not in self._rooms:
                return code
        return secrets.token_hex(3).upper()

    def _clean_name(self, raw: str, fallback: str) -> str:
        name = " ".join((raw or "").strip().split())[:18]
        return name if name else fallback

    def create_room(self, player_name: str, max_players: int) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        if max_players not in (2, 3, 4):
            return None, "Room size must be 2, 3, or 4 players."
        with self._lock:
            self._cleanup_expired()
            code = self._generate_code()
            pid = secrets.token_hex(8)
            name = self._clean_name(player_name, "Player 1")
            room = Room(
                code=code,
                max_players=max_players,
                host_id=pid,
                members=[RoomMember(player_id=pid, name=name)],
            )
            self._rooms[code] = room
            return {
                "roomCode": code,
                "playerId": pid,
                "state": self._serialize_room(room, pid),
            }, None

    def join_room(self, code: str, player_name: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            self._cleanup_expired()
            room = self._rooms.get(clean_code)
            if not room:
                return None, "Room not found. Check the 4-letter code."
            if room.status != "waiting":
                return None, "This room has already started playing."
            if len(room.members) >= room.max_players:
                return None, f"Room is full ({room.max_players}/{room.max_players} players)."

            pid = secrets.token_hex(8)
            default_name = f"Player {len(room.members) + 1}"
            base_name = self._clean_name(player_name, default_name)
            # Deduplicate identical player names gracefully
            existing_names = {m.name.lower() for m in room.members}
            final_name = base_name
            suffix = 2
            while final_name.lower() in existing_names:
                final_name = f"{base_name[:15]} {suffix}"
                suffix += 1

            room.members.append(RoomMember(player_id=pid, name=final_name))
            room.bump({"type": "joined", "actorName": final_name})
            return {
                "roomCode": room.code,
                "playerId": pid,
                "state": self._serialize_room(room, pid),
            }, None

    def get_state(
        self, code: str, player_id: str, since_version: Optional[int] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room:
                return None, "Room no longer exists."
            idx = room.member_index(player_id)
            if idx is None:
                return None, "You are not a member of this room."
            room.members[idx].last_seen = time.time()
            if since_version is not None and since_version == room.version:
                return {"unchanged": True, "version": room.version}, None
            return self._serialize_room(room, player_id), None

    def start_game(self, code: str, player_id: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room:
                return None, "Room not found."
            if room.host_id != player_id:
                return None, "Only the room host can start the game."
            if len(room.members) < 2:
                return None, "At least 2 human players are required to start."
            if room.status == "playing":
                return self._serialize_room(room, player_id), None

            names = [m.name for m in room.members]
            room.game = CrazyEightsGame(human_names=names)
            room.status = "playing"
            room.bump({"type": "game_started", "playerCount": len(names)})
            return self._serialize_room(room, player_id), None

    def play_card(
        self, code: str, player_id: str, suit: str, rank: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None or room.status != "playing":
                return None, "Game is not active."
            idx = room.member_index(player_id)
            if idx is None:
                return None, "Player not in room."
            game = room.game
            if game.is_round_over:
                return None, "Round is already over."
            if game.pending_wild_player is not None:
                return None, "Waiting for wild suit selection."
            if game.current_player_index != idx:
                return None, "It is not your turn."

            card = Card(suit=suit, rank=rank)
            if card not in game.players[idx].hand:
                return None, "Card not in your hand."
            if not game.can_play(card):
                return None, "That card cannot be played right now."

            actor_name = game.players[idx].name
            res = game.play_card(idx, card)
            if not res.success:
                return None, "Invalid move."

            if game.is_round_over:
                room.bump({
                    "type": "round_over",
                    "actorName": actor_name,
                    "winnerIndex": game.winner_index,
                    "points": game.last_round_points,
                    "card": _card_dict(card),
                })
            elif res.needs_suit_choice:
                room.bump({
                    "type": "wild_pending",
                    "actorName": actor_name,
                    "card": _card_dict(card),
                })
            elif res.effect == "skip":
                victim = game.players[res.affected_player_index].name if res.affected_player_index is not None else ""
                room.bump({
                    "type": "skip",
                    "actorName": actor_name,
                    "victimName": victim,
                    "victimId": room.members[res.affected_player_index].player_id if res.affected_player_index is not None else None,
                    "card": _card_dict(card),
                })
            elif res.effect == "reverse":
                room.bump({
                    "type": "reverse",
                    "actorName": actor_name,
                    "direction": game.direction,
                    "card": _card_dict(card),
                })
            elif res.effect == "draw1_skip":
                victim = game.players[res.affected_player_index].name if res.affected_player_index is not None else ""
                room.bump({
                    "type": "draw1_skip",
                    "actorName": actor_name,
                    "victimName": victim,
                    "victimId": room.members[res.affected_player_index].player_id if res.affected_player_index is not None else None,
                    "card": _card_dict(card),
                })
            else:
                room.bump({
                    "type": "play",
                    "actorName": actor_name,
                    "card": _card_dict(card),
                })

            return self._serialize_room(room, player_id), None

    def choose_suit(
        self, code: str, player_id: str, suit: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None:
                return None, "Game not active."
            idx = room.member_index(player_id)
            if idx is None:
                return None, "Player not in room."
            game = room.game
            if game.pending_wild_player != idx:
                return None, "Not waiting on your suit choice."
            if suit not in SUITS:
                return None, "Invalid suit."
            actor_name = game.players[idx].name
            game.choose_wild_suit(suit)
            room.bump({
                "type": "wild_chosen",
                "actorName": actor_name,
                "suit": suit,
            })
            return self._serialize_room(room, player_id), None

    def draw_card(
        self, code: str, player_id: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None:
                return None, "Game not active."
            idx = room.member_index(player_id)
            if idx is None:
                return None, "Player not in room."
            game = room.game
            if game.is_round_over or game.pending_wild_player is not None:
                return None, "Cannot draw right now."
            if game.current_player_index != idx:
                return None, "It is not your turn."
            if game.has_drawn_this_turn:
                return None, "You already drew a card this turn."

            actor_name = game.players[idx].name
            drawn, reshuffled = game.draw_card(idx)
            auto_passed = False
            if drawn is None:
                game.pass_turn(idx)
                auto_passed = True
            elif len(game.playable_cards(idx)) == 0:
                game.pass_turn(idx)
                auto_passed = True

            room.bump({
                "type": "draw",
                "actorName": actor_name,
                "autoPassed": auto_passed,
                "reshuffled": reshuffled,
            })
            payload = self._serialize_room(room, player_id)
            payload["yourDrawnCard"] = _card_dict(drawn) if drawn else None
            payload["autoPassed"] = auto_passed
            return payload, None

    def pass_turn(
        self, code: str, player_id: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None:
                return None, "Game not active."
            idx = room.member_index(player_id)
            if idx is None:
                return None, "Player not in room."
            game = room.game
            if game.is_round_over or game.pending_wild_player is not None:
                return None, "Cannot pass right now."
            if game.current_player_index != idx:
                return None, "It is not your turn."
            if not game.has_drawn_this_turn and (len(game.deck) > 0 or len(game.discard_pile) > 1):
                return None, "Draw a card first before passing."

            actor_name = game.players[idx].name
            game.pass_turn(idx)
            room.bump({"type": "pass", "actorName": actor_name})
            return self._serialize_room(room, player_id), None

    def next_round(
        self, code: str, player_id: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None:
                return None, "Game not active."
            if room.host_id != player_id:
                return None, "Only the host can start the next round."
            room.game.start_new_round()
            room.bump({"type": "round_start", "round": room.game.round_number})
            return self._serialize_room(room, player_id), None

    def reset_match(
        self, code: str, player_id: str
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room or room.game is None:
                return None, "Game not active."
            if room.host_id != player_id:
                return None, "Only the host can reset the match."
            room.game.reset_match()
            room.bump({"type": "match_reset"})
            return self._serialize_room(room, player_id), None

    def leave_room(self, code: str, player_id: str) -> Dict[str, Any]:
        clean_code = (code or "").strip().upper()
        with self._lock:
            room = self._rooms.get(clean_code)
            if not room:
                return {"left": True}
            idx = room.member_index(player_id)
            if idx is None:
                return {"left": True}

            leaver_name = room.members[idx].name
            room.members.pop(idx)

            if not room.members:
                del self._rooms[clean_code]
                return {"left": True}

            if room.host_id == player_id:
                room.host_id = room.members[0].player_id

            # If a game was running and someone left, return cleanly to waiting lobby
            if room.status == "playing":
                room.status = "waiting"
                room.game = None

            room.bump({"type": "player_left", "actorName": leaver_name})
            return {"left": True}

    def _serialize_room(self, room: Room, viewer_id: str) -> Dict[str, Any]:
        viewer_idx = room.member_index(viewer_id)
        base: Dict[str, Any] = {
            "roomCode": room.code,
            "maxPlayers": room.max_players,
            "status": room.status,
            "version": room.version,
            "hostId": room.host_id,
            "isHost": room.host_id == viewer_id,
            "yourId": viewer_id,
            "yourIndex": viewer_idx,
            "lastEvent": room.last_event,
            "members": [
                {
                    "playerId": m.player_id,
                    "name": m.name,
                    "isHost": m.player_id == room.host_id,
                    "isYou": m.player_id == viewer_id,
                }
                for m in room.members
            ],
            "game": None,
        }

        if room.status == "playing" and room.game is not None and viewer_idx is not None:
            g = room.game
            players_pub = []
            for i, p in enumerate(g.players):
                m = room.members[i]
                players_pub.append({
                    "index": i,
                    "playerId": m.player_id,
                    "name": p.name,
                    "cardCount": len(p.hand),
                    "score": p.score,
                    "isHost": m.player_id == room.host_id,
                    "isYou": i == viewer_idx,
                })

            base["game"] = {
                "round": g.round_number,
                "direction": g.direction,
                "activeSuit": g.active_suit,
                "deckCount": len(g.deck),
                "topCard": _card_dict(g.top_card),
                "prevCard": _card_dict(g.discard_pile[-2]) if len(g.discard_pile) >= 2 else None,
                "currentPlayerIndex": g.current_player_index,
                "winnerIndex": g.winner_index,
                "lastRoundPoints": g.last_round_points,
                "hasDrawn": g.has_drawn_this_turn,
                "pendingWildPlayer": g.pending_wild_player,
                "players": players_pub,
                # Private hand — ONLY sent to the authenticated viewer!
                "yourHand": [_card_dict(c) for c in g.players[viewer_idx].hand],
            }

        return base
