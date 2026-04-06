"""Tests for card module."""
import pytest
import tempfile
from pathlib import Path

from src.card import Card, CardType, Deck


def test_deck_draw_cards():
    """Deck should correctly draw cards by type."""
    cards = [
        Card("SA001", CardType.SCENARIO_ARCHETYPE, "T1", "D1", "P1"),
        Card("SA002", CardType.SCENARIO_ARCHETYPE, "T2", "D2", "P2"),
        Card("TH001", CardType.TIME_HORIZON, "T3", "D3", "P3"),
        Card("DC001", CardType.DRIVER_OF_CHANGE, "T4", "D4", "P4"),
        Card("DC002", CardType.DRIVER_OF_CHANGE, "T5", "D5", "P5"),
        Card("DC003", CardType.DRIVER_OF_CHANGE, "T6", "D6", "P6"),
        Card("DC004", CardType.DRIVER_OF_CHANGE, "T7", "D7", "P7"),
        Card("LM001", CardType.LEADER_MOVEMENT, "T8", "D8", "P8"),
        Card("PD001", CardType.PLANETARY_DISRUPTOR, "T9", "D9", "P9"),
    ]
    deck = Deck(cards)

    # Test draws
    sa_card = deck.draw_scenario_archetype()
    assert sa_card.id in ["SA001", "SA002"]

    th_card = deck.draw_time_horizon()
    assert th_card.id == "TH001"

    dc_cards = deck.draw_drivers_of_change(4)
    assert len(dc_cards) == 4

    lm_card = deck.draw_leader_or_movement()
    assert lm_card.id == "LM001"

    pd_card = deck.draw_planetary_disruptor()
    assert pd_card.id == "PD001"


def test_deck_save_load(tmp_path):
    """Deck should save and load correctly."""
    cards = [
        Card("C001", CardType.TIME_HORIZON, "Test", "Desc", "Prompt", {"key": "value"}),
    ]
    output = tmp_path / "cards.json"
    deck = Deck(cards)
    deck.save(str(output))

    loaded_deck = Deck.from_json(str(output))
    loaded_cards = loaded_deck.get_all_cards()
    assert len(loaded_cards) == 1
    assert loaded_cards[0].id == "C001"
    assert loaded_cards[0].metadata == {"key": "value"}


def test_card_to_dict():
    """Card should convert to dict correctly."""
    card = Card("TEST", CardType.TIME_HORIZON, "Title", "Desc", "Prompt", {"x": 1})
    d = card.to_dict()

    assert d["id"] == "TEST"
    assert d["type"] == "time_horizon"
    assert d["title"] == "Title"
    assert d["metadata"] == {"x": 1}


def test_card_from_dict():
    """Card should create from dict correctly."""
    data = {
        "id": "TEST",
        "type": "scenario_archetype",
        "title": "Title",
        "description": "Desc",
        "prompt_supplement": "Prompt",
        "metadata": {"archetype": "preferred"},
    }
    card = Card.from_dict(data)

    assert card.id == "TEST"
    assert card.type == CardType.SCENARIO_ARCHETYPE
    assert card.title == "Title"
    assert card.metadata["archetype"] == "preferred"
