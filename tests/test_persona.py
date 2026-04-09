"""Tests for persona module."""
import pytest
import tempfile
from pathlib import Path

from src.persona import Persona
from src.persona_factory import PersonaFactory, DIMENSIONS
from src.persona_repository import PersonaRepository
from src.ai_provider.mock_ai import MockAIProvider


def test_persona_generation():
    """Factory should generate random persona."""
    factory = PersonaFactory(MockAIProvider())
    persona = factory.generate_random(1)

    assert persona.id == 1
    assert persona.country in DIMENSIONS["countries"]
    assert persona.age_group in DIMENSIONS["age_groups"]
    assert persona.name  # Should have a name


def test_persona_to_summary():
    """Persona should generate summary string."""
    persona = Persona(
        id=1, name="张三", country="中国", age_group="26-35 岁",
        gender="男",
        occupation="科技/工程师", economic_status="中产阶级",
        political_leaning="中立/无党派", tech_attitude="积极拥抱"
    )
    summary = persona.to_summary()
    assert "张三" in summary
    assert "中国" in summary
    assert "26-35 岁" in summary


def test_persona_to_system_prompt():
    """Persona should generate system prompt."""
    persona = Persona(
        id=1, name="张三", country="中国", age_group="26-35 岁",
        gender="男",
        occupation="科技/工程师", economic_status="中产阶级",
        political_leaning="中立/无党派", tech_attitude="积极拥抱",
        background_story="一个普通的工程师", core_values="1) 创新 2) 诚信 3) 合作"
    )
    prompt = persona.to_system_prompt()
    assert "张三" in prompt
    assert "一个普通的工程师" in prompt
    assert "创新" in prompt


def test_repository_save_and_draw():
    """Repository should save and draw personas."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        with PersonaRepository(db_path) as repo:
            # Save personas
            for i in range(1, 11):
                persona = Persona(
                    id=i, name=f"Person{i}", country="中国" if i % 2 == 0 else "美国",
                    age_group="26-35 岁", occupation="科技/工程师",
                    gender="男",
                    economic_status="中产阶级", political_leaning="中立/无党派",
                    tech_attitude="积极拥抱"
                )
                repo.save(persona)

            # Draw personas
            drawn = repo.draw(count=5, ensure_diversity=True)
            assert len(drawn) == 5

            # Check diversity (should have both countries)
            countries = set(p.country for p in drawn)
            assert len(countries) > 1  # Should have at least 2 countries

            # Count
            assert repo.count() == 10
    finally:
        Path(db_path).unlink(missing_ok=True)


def test_repository_save_many():
    """Repository should save many personas efficiently."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        with PersonaRepository(db_path) as repo:
            personas = [
                Persona(
                    id=i, name=f"Person{i}", country="中国",
                    age_group="26-35 岁", occupation="科技/工程师",
                    gender="男",
                    economic_status="中产阶级", political_leaning="中立/无党派",
                    tech_attitude="积极拥抱"
                )
                for i in range(1, 101)
            ]
            repo.save_many(personas)
            assert repo.count() == 100
    finally:
        Path(db_path).unlink(missing_ok=True)


@pytest.mark.asyncio
async def test_factory_enrich_persona():
    """Factory should enrich persona with AI."""
    provider = MockAIProvider("default")
    provider.add_response_override(
        "请为以下角色生成深度背景内容",
        '{"background_story": "test story", "core_values": "1) test", "hidden_assumptions": ["assume"]}',
    )
    factory = PersonaFactory(provider)

    persona = factory.generate_random(1)
    enriched = await factory.enrich_persona(persona)

    assert enriched.background_story == "test story"
    assert enriched.core_values == "1) test"
    assert enriched.hidden_assumptions == ["assume"]
