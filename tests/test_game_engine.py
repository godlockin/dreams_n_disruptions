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
    assert str(Phase.BUILDING_HYBRID_FUTURES) == "情景设置阶段"
    assert str(Phase.FORGING_PATHWAYS) == "事件响应阶段"
    assert str(Phase.TRANSCENDING_DISRUPTIONS) == "身份响应阶段"
    assert str(Phase.WRAPPING_UP) == "总结阶段"


def test_game_state_initialization():
    """GameState should initialize with empty collections."""
    state = GameState(phase=Phase.BUILDING_HYBRID_FUTURES)

    assert state.phase == Phase.BUILDING_HYBRID_FUTURES
    assert state.all_speeches == []
    assert state.all_cards_drawn == {}
    assert state.context_summary == ""


def test_game_state_speeches_initialized():
    """GameState should initialize speeches dict for all phases."""
    state = GameState(phase=Phase.BUILDING_HYBRID_FUTURES)

    assert state.all_speeches == []


def create_mock_personas(count: int = 8) -> list[Persona]:
    """Create mock personas for testing."""
    return [
        Persona(
            id=i,
            name=f"Player{i}",
            country="中国" if i % 2 == 0 else "美国",
            gender="男" if i % 2 == 0 else "女",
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


@pytest.mark.asyncio
async def test_game_engine_run_phase1():
    """GameEngine should run phase 1 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = await engine._run_phase(Phase.BUILDING_HYBRID_FUTURES)

    assert result["phase"] == "情景设置阶段"
    assert result["phase_name"] == "情景设置阶段"
    assert isinstance(result["cards_drawn"], list)
    assert len(result["cards_drawn"]) == 2
    assert isinstance(result["rounds"], list)
    assert len(result["rounds"]) == 4


@pytest.mark.asyncio
async def test_game_engine_run_phase2():
    """GameEngine should run phase 2 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = await engine._run_phase(Phase.FORGING_PATHWAYS)

    assert result["phase"] == "事件响应阶段"
    assert result["phase_name"] == "事件响应阶段"
    assert len(result["cards_drawn"]) == 4
    assert all(c.get("type") == "事件卡" for c in result["cards_drawn"])
    assert len(result["rounds"]) == 4


@pytest.mark.asyncio
async def test_game_engine_run_phase3():
    """GameEngine should run phase 3 correctly."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = await engine._run_phase(Phase.TRANSCENDING_DISRUPTIONS)

    assert result["phase"] == "身份响应阶段"
    assert result["phase_name"] == "身份响应阶段"
    assert len(result["cards_drawn"]) == 4
    assert all(c.get("type") == "身份卡" for c in result["cards_drawn"])
    assert len(result["rounds"]) == 4


@pytest.mark.asyncio
async def test_game_engine_run_phase4():
    """GameEngine should run phase 4 correctly (no cards)."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech response")

    engine = GameEngine(personas, deck, provider)
    result = await engine._run_phase(Phase.WRAPPING_UP)

    assert result["phase"] == "总结阶段"
    assert result["phase_name"] == "总结阶段"
    assert result["cards_drawn"] == []
    assert len(result["rounds"]) == 4


@pytest.mark.asyncio
async def test_game_engine_full_run():
    """GameEngine should run complete game flow."""
    personas = create_mock_personas(4)
    deck = create_mock_deck()
    provider = MockAIProvider("Test speech")

    engine = GameEngine(personas, deck, provider)
    result = await engine.run()

    assert "intro" in result
    assert len(result["phases"]) == 4
    assert "final_summary" in result

    # Check intro
    assert result["intro"]["players_count"] == 4

    assert result["phases"][0]["phase"] == "情景设置阶段"
    assert result["phases"][1]["phase"] == "事件响应阶段"
    assert result["phases"][2]["phase"] == "身份响应阶段"
    assert result["phases"][3]["phase"] == "总结阶段"
