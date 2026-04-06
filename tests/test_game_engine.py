"""Tests for game engine module."""
import pytest
from src.game_engine import Phase, GameState, GameEngine
from src.persona import Persona
from src.card import Deck, CardType, Card
from src.ai_provider.mock_ai import MockAIProvider


def test_phase_enum():
    """Phase enum should have 4 values."""
    assert len(list(Phase)) == 4
    assert Phase.BUILDING_HYBRID_FUTURES.value == 1
    assert Phase.FORGING_PATHWAYS.value == 2
    assert Phase.TRANSCENDING_DISRUPTIONS.value == 3
    assert Phase.WRAPPING_UP.value == 4


def test_phase_str():
    """Phase should have readable string representation."""
    assert "Building Hybrid Futures" in str(Phase.BUILDING_HYBRID_FUTURES)
    assert "Forging Pathways" in str(Phase.FORGING_PATHWAYS)
    assert "Transcending Disruptions" in str(Phase.TRANSCENDING_DISRUPTIONS)
    assert "Wrapping Up" in str(Phase.WRAPPING_UP)


def test_game_state_initialization():
    """GameState should initialize with empty collections."""
    state = GameState(phase=Phase.BUILDING_HYBRID_FUTURES)

    assert state.phase == Phase.BUILDING_HYBRID_FUTURES
    assert state.drawn_cards == {}
    assert state.current_player_index == 0
    assert len(state.speeches) == 4  # One list per phase


def test_game_state_speeches_initialized():
    """GameState should initialize speeches dict for all phases."""
    state = GameState(phase=Phase.BUILDING_HYBRID_FUTURES)

    for phase in Phase:
        assert phase in state.speeches
        assert isinstance(state.speeches[phase], list)


def create_mock_personas(count: int = 8) -> list[Persona]:
    """Create mock personas for testing."""
    return [
        Persona(
            id=i,
            name=f"Player{i}",
            country="中国" if i % 2 == 0 else "美国",
            age_group="26-35 岁",
            occupation="科技/工程师",
            economic_status="中产阶级",
            political_leaning="中立/无党派",
            tech_attitude="积极拥抱",
        )
        for i in range(1, count + 1)
    ]


def create_mock_deck() -> Deck:
    """Create a mock deck with minimal cards."""
    cards = [
        Card(id="sa1", type=CardType.SCENARIO_ARCHETYPE, title="Test Scenario", description="A test scenario", prompt_supplement="", metadata={}),
        Card(id="th1", type=CardType.TIME_HORIZON, title="Near Future", description="5-10 years", prompt_supplement="", metadata={}),
        Card(id="dc1", type=CardType.DRIVER_OF_CHANGE, title="Driver 1", description="Description 1", prompt_supplement="", metadata={}),
        Card(id="dc2", type=CardType.DRIVER_OF_CHANGE, title="Driver 2", description="Description 2", prompt_supplement="", metadata={}),
        Card(id="dc3", type=CardType.DRIVER_OF_CHANGE, title="Driver 3", description="Description 3", prompt_supplement="", metadata={}),
        Card(id="dc4", type=CardType.DRIVER_OF_CHANGE, title="Driver 4", description="Description 4", prompt_supplement="", metadata={}),
        Card(id="lm1", type=CardType.LEADER_MOVEMENT, title="Test Leader", description="A test leader", prompt_supplement="", metadata={}),
        Card(id="pd1", type=CardType.PLANETARY_DISRUPTOR, title="Test Disruptor", description="A test disruptor", prompt_supplement="", metadata={}),
    ]
    return Deck(cards)


def test_game_engine_initialization():
    """GameEngine should initialize with correct state."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider()

    engine = GameEngine(personas, deck, provider)

    assert engine.state.phase == Phase.BUILDING_HYBRID_FUTURES
    assert len(engine.player_agents) == 4
    assert engine.facilitator is not None


def test_game_engine_run_phase1():
    """GameEngine should run phase 1 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = engine._run_phase(Phase.BUILDING_HYBRID_FUTURES)

    assert result["phase"] == "Building Hybrid Futures"
    assert "scenario_archetype" in result["cards_drawn"]
    assert "time_horizon" in result["cards_drawn"]
    assert "drivers_of_change" in result["cards_drawn"]
    assert len(result["speeches"]) == 4  # 4 players


def test_game_engine_run_phase2():
    """GameEngine should run phase 2 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = engine._run_phase(Phase.FORGING_PATHWAYS)

    assert result["phase"] == "Forging Pathways"
    assert "leader_movement" in result["cards_drawn"]
    assert len(result["speeches"]) == 4


def test_game_engine_run_phase3():
    """GameEngine should run phase 3 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = engine._run_phase(Phase.TRANSCENDING_DISRUPTIONS)

    assert result["phase"] == "Transcending Disruptions"
    assert "planetary_disruptor" in result["cards_drawn"]
    assert len(result["speeches"]) == 4


def test_game_engine_run_phase4():
    """GameEngine should run phase 4 correctly (no cards)."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = engine._run_phase(Phase.WRAPPING_UP)

    assert result["phase"] == "Wrapping Up"
    assert result["cards_drawn"] == {}
    assert len(result["speeches"]) == 4


def test_game_engine_full_run():
    """GameEngine should run complete game flow."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech")

    engine = GameEngine(personas, deck, provider)
    result = engine.run()

    assert "intro" in result
    assert len(result["rounds"]) == 4  # 4 phases
    assert "final_summary" in result

    # Check intro
    assert result["intro"]["players_count"] == 4

    # Check rounds
    assert result["rounds"][0]["phase"] == "Building Hybrid Futures"
    assert result["rounds"][1]["phase"] == "Forging Pathways"
    assert result["rounds"][2]["phase"] == "Transcending Disruptions"
    assert result["rounds"][3]["phase"] == "Wrapping Up"
