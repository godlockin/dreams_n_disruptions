"""Tests for reporter module."""
import pytest
import tempfile
import json
from pathlib import Path

from src.reporter import Reporter


def create_mock_result() -> dict:
    """Create a mock game result for testing."""
    return {
        "intro": {
            "topic": "AI 对未来工作的影响",
            "players_count": 4,
            "personas": [
                {
                    "id": 1,
                    "name": "张伟",
                    "country": "中国",
                    "age_group": "26-35 岁",
                    "occupation": "科技/工程师",
                    "economic_status": "中产阶级",
                    "political_leaning": "中立/无党派",
                    "tech_attitude": "积极拥抱",
                    "background_story": "一个普通的工程师",
                    "core_values": "1) 创新 2) 诚信 3) 合作",
                }
            ],
        },
        "rounds": [
            {
                "phase": "Building Hybrid Futures",
                "cards_drawn": {
                    "scenario_archetype": {
                        "title": "Test Scenario",
                        "description": "A test scenario",
                    },
                    "time_horizon": {
                        "title": "Near Future",
                        "description": "5-10 years",
                    },
                },
                "speeches": [
                    "我认为 AI 会带来很大的变化...",
                    "我同意，特别是对我们这个行业...",
                ],
                "facilitator_summary": "玩家们普遍认为 AI 将带来重大变革",
            },
            {
                "phase": "Forging Pathways",
                "cards_drawn": {
                    "leader_movement": {
                        "title": "Test Leader",
                        "description": "A test leader",
                    }
                },
                "speeches": ["这个领导者让我想到了..."],
                "facilitator_summary": "领导者的影响被广泛讨论",
            },
            {
                "phase": "Transcending Disruptions",
                "cards_drawn": {
                    "planetary_disruptor": {
                        "title": "Test Disruptor",
                        "description": "A test disruptor",
                    }
                },
                "speeches": ["面对这个颠覆，我会..."],
                "facilitator_summary": "玩家们探讨了应对策略",
            },
            {
                "phase": "Wrapping Up",
                "cards_drawn": {},
                "speeches": ["这次旅程让我明白了..."],
                "facilitator_summary": "主持人进行了最终总结",
            },
        ],
        "final_summary": "综合四个阶段，玩家们展现了丰富的认知多样性...",
    }


def test_reporter_initialization():
    """Reporter should initialize with output path."""
    with tempfile.TemporaryDirectory() as tmpdir:
        reporter = Reporter(tmpdir)
        assert reporter.output_path == Path(tmpdir)


def test_reporter_creates_directory():
    """Reporter should create output directory if not exists."""
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "new_dir"
        reporter = Reporter(str(output_path))
        assert output_path.exists()


def test_reporter_generate_json():
    """Reporter should generate JSON output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        reporter = Reporter(tmpdir)
        result = create_mock_result()

        files = reporter.generate(result, format="json")

        assert "json" in files
        assert Path(files["json"]).exists()

        # Verify JSON content
        with open(files["json"], "r", encoding="utf-8") as f:
            data = json.load(f)

        assert "metadata" in data
        assert "generated_at" in data["metadata"]
        assert data["intro"]["topic"] == "AI 对未来工作的影响"
        assert len(data["rounds"]) == 4


def test_reporter_generate_markdown():
    """Reporter should generate Markdown output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        reporter = Reporter(tmpdir)
        result = create_mock_result()

        files = reporter.generate(result, format="markdown")

        assert "markdown" in files
        assert Path(files["markdown"]).exists()

        # Verify Markdown content
        with open(files["markdown"], "r", encoding="utf-8") as f:
            content = f.read()

        assert "# Dreams & Disruptions 模拟报告" in content
        assert "## 游戏信息" in content
        assert "## 参与玩家档案" in content
        assert "张伟" in content
        assert "## 游戏流程" in content
        assert "Building Hybrid Futures" in content


def test_reporter_generate_both():
    """Reporter should generate both formats by default."""
    with tempfile.TemporaryDirectory() as tmpdir:
        reporter = Reporter(tmpdir)
        result = create_mock_result()

        files = reporter.generate(result)

        assert "json" in files
        assert "markdown" in files


def test_reporter_markdown_structure():
    """Markdown report should have correct structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        reporter = Reporter(tmpdir)
        result = create_mock_result()

        files = reporter.generate(result, format="markdown")

        with open(files["markdown"], "r", encoding="utf-8") as f:
            content = f.read()

        # Check all sections exist
        assert "## 最终总结" in content
        assert "综合四个阶段" in content

        # Check all 4 phases are present
        assert "Building Hybrid Futures" in content
        assert "Forging Pathways" in content
        assert "Transcending Disruptions" in content
        assert "Wrapping Up" in content
