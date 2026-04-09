"""End-to-end test with Mock AI provider."""
import pytest
import tempfile
from pathlib import Path

from src.persona import Persona
from src.persona_repository import PersonaRepository
from src.card import Deck, Card, CardType
from src.game_engine import GameEngine
from src.reporter import Reporter
from src.ai_provider.mock_ai import MockAIProvider


def create_test_deck() -> Deck:
    """Create a minimal test deck."""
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


def create_test_personas(count: int = 8) -> list[Persona]:
    """Create test personas with diversity."""
    countries = ["中国", "美国", "印度", "德国", "巴西", "尼日利亚", "日本", "英国", "法国", "印度尼西亚"]
    occupations = ["科技/工程师", "农业/制造业工人", "教育/研究人员", "医疗/社会服务者", "艺术/创意工作者"]
    return [
        Persona(
            id=i,
            name=f"Player{i}",
            country=countries[(i - 1) % len(countries)],
            gender="男" if i % 2 == 0 else "女",
            age_group="26-35 岁",
            occupation=occupations[(i - 1) % len(occupations)],
            economic_status="中产阶级",
            political_leaning="中立/无党派",
            tech_attitude="积极拥抱",
            background_story=f"来自{countries[(i - 1) % len(countries)]}的{occupations[(i - 1) % len(occupations)]}",
            core_values="1) 创新 2) 合作 3) 诚信",
        )
        for i in range(1, count + 1)
    ]


@pytest.mark.asyncio
async def test_full_game_with_mock_ai():
    """Test complete game flow with Mock AI."""
    # Setup
    personas = create_test_personas(8)
    deck = create_test_deck()
    provider = MockAIProvider("Test speech response")

    # Run game
    engine = GameEngine(personas, deck, provider)
    result = await engine.run()

    # Verify structure
    assert "intro" in result
    assert "phases" in result
    assert "final_summary" in result

    # Verify intro
    assert result["intro"]["players_count"] == 8
    assert len(result["intro"]["personas"]) == 8

    # Verify 4 rounds
    assert len(result["phases"]) == 4

    # Verify each round
    for phase_data in result["phases"]:
        assert "phase" in phase_data
        assert "cards_drawn" in phase_data
        assert "rounds" in phase_data
        assert "facilitator_summary" in phase_data
        assert len(phase_data["rounds"]) == 8

    # Verify phases
    assert result["phases"][0]["phase"] == "情景设置阶段"
    assert result["phases"][1]["phase"] == "事件响应阶段"
    assert result["phases"][2]["phase"] == "身份响应阶段"
    assert result["phases"][3]["phase"] == "总结阶段"

    # Verify final summary exists
    assert result["final_summary"]


@pytest.mark.asyncio
async def test_full_game_with_reporter():
    """Test complete game flow with report generation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Setup
        personas = create_test_personas(4)
        deck = create_test_deck()
        provider = MockAIProvider("Test speech")

        # Run game
        engine = GameEngine(personas, deck, provider)
        result = await engine.run()

        # Generate reports
        reporter = Reporter(tmpdir)
        files = reporter.generate(result, format="both")

        # Verify output files
        assert "json" in files
        assert "markdown" in files
        assert Path(files["json"]).exists()
        assert Path(files["markdown"]).exists()

        # Verify JSON is valid
        import json
        with open(files["json"], "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "intro" in data
        assert "phases" in data

        # Verify Markdown has content
        with open(files["markdown"], "r", encoding="utf-8") as f:
            content = f.read()
        assert "Dreams & Disruptions" in content
        assert "Player1" in content or "玩家 1" in content


def test_persona_repository_integration():
    """Test persona repository integration."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        # Create personas
        personas = create_test_personas(20)

        # Save to repository
        with PersonaRepository(db_path) as repo:
            repo.save_many(personas)
            assert repo.count() == 20

            # Draw diverse personas
            drawn = repo.draw(count=8, ensure_diversity=True)
            assert len(drawn) == 8

            # Check diversity (should have multiple countries)
            countries = set(p.country for p in drawn)
            assert len(countries) > 1

    finally:
        Path(db_path).unlink(missing_ok=True)


def test_game_engine_with_real_deck():
    """Test game engine with deck loaded from JSON file."""
    # Create a temporary deck file
    with tempfile.TemporaryDirectory() as tmpdir:
        deck_path = Path(tmpdir) / "test_deck.json"

        # Create and save deck
        deck = create_test_deck()
        deck.save(str(deck_path))

        # Load deck from file
        loaded_deck = Deck.from_json(str(deck_path))

        # Run game
        personas = create_test_personas(4)
        provider = MockAIProvider("Test")
        engine = GameEngine(personas, loaded_deck, provider)
        import asyncio
        result = asyncio.run(engine.run())

        assert len(result["phases"]) == 4
