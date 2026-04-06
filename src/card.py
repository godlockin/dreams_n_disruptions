"""Card module for Dreams & Disruptions."""
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path
import random


class CardType(Enum):
    """Type of card."""
    SCENARIO_ARCHETYPE = "scenario_archetype"
    TIME_HORIZON = "time_horizon"
    DRIVER_OF_CHANGE = "driver_of_change"
    LEADER_MOVEMENT = "leader_movement"
    PLANETARY_DISRUPTOR = "planetary_disruptor"


@dataclass
class Card:
    """A card in the game."""
    id: str
    type: CardType
    title: str
    description: str
    prompt_supplement: str
    metadata: dict | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "prompt_supplement": self.prompt_supplement,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Card":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            type=CardType(data["type"]),
            title=data["title"],
            description=data["description"],
            prompt_supplement=data["prompt_supplement"],
            metadata=data.get("metadata"),
        )


class Deck:
    """Card deck with draw methods."""

    def __init__(self, cards: list[Card]):
        self._cards_by_type: dict[CardType, list[Card]] = self._group_by_type(cards)

    @classmethod
    def from_json(cls, path: str) -> "Deck":
        """Load deck from JSON file.

        Supports two formats:
        1. Flat format: {"cards": [...]}
        2. Grouped format: {"scenario_archetype_cards": [...], "time_horizon_cards": [...], ...}
        """
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        # Check if it's flat format
        if "cards" in data:
            cards = [Card.from_dict(c) for c in data.get("cards", [])]
            return cls(cards)

        # Otherwise, it's grouped format
        cards = []
        type_mappings = {
            "scenario_archetype_cards": CardType.SCENARIO_ARCHETYPE,
            "time_horizon_cards": CardType.TIME_HORIZON,
            "drivers_of_change_cards": CardType.DRIVER_OF_CHANGE,
            "leaders_movements_cards": CardType.LEADER_MOVEMENT,
            "disruptor_cards": CardType.PLANETARY_DISRUPTOR,
        }

        for key, card_type in type_mappings.items():
            for card_data in data.get(key, []):
                # Ensure type is correct
                card_data["type"] = card_type.value
                cards.append(Card.from_dict(card_data))

        return cls(cards)

    def _group_by_type(self, cards: list[Card]) -> dict[CardType, list[Card]]:
        """Group cards by type."""
        result: dict[CardType, list[Card]] = {}
        for card in cards:
            if card.type not in result:
                result[card.type] = []
            result[card.type].append(card)
        return result

    def draw_scenario_archetype(self) -> Card:
        """Draw a scenario archetype card."""
        return random.choice(self._cards_by_type[CardType.SCENARIO_ARCHETYPE])

    def draw_time_horizon(self) -> Card:
        """Draw a time horizon card."""
        return random.choice(self._cards_by_type[CardType.TIME_HORIZON])

    def draw_drivers_of_change(self, count: int = 4) -> list[Card]:
        """Draw drivers of change cards."""
        cards = self._cards_by_type[CardType.DRIVER_OF_CHANGE]
        return random.sample(cards, min(count, len(cards)))

    def draw_leader_or_movement(self) -> Card:
        """Draw a leader or movement card."""
        cards = self._cards_by_type[CardType.LEADER_MOVEMENT]
        return random.choice(cards)

    def draw_planetary_disruptor(self) -> Card:
        """Draw a planetary disruptor card."""
        cards = self._cards_by_type[CardType.PLANETARY_DISRUPTOR]
        return random.choice(cards)

    def get_all_cards(self) -> list[Card]:
        """Get all cards in the deck."""
        all_cards = []
        for cards in self._cards_by_type.values():
            all_cards.extend(cards)
        return all_cards

    def save(self, path: str) -> None:
        """Save deck to JSON file."""
        all_cards = self.get_all_cards()
        data = {"cards": [c.to_dict() for c in all_cards]}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
