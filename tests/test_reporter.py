"""Tests for reporter module."""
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
                    "gender": "男",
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
        "phases": [
            {
                "phase": "情景设置阶段",
                "phase_name": "情景设置阶段",
                "cards_drawn": [
                    {"type": "未来设定卡", "card": {"title": "Test Scenario", "description": "A test scenario"}},
                    {"type": "时间卡", "card": {"title": "Near Future", "description": "5-10 years"}},
                ],
                "rounds": [
                    {
                        "round_number": 1,
                        "player": {"name": "张伟", "profile": "张伟 30岁 中国 科技/工程师"},
                        "drawn_card": None,
                        "card_type": "设定卡",
                        "speech": "我认为 AI 会带来很大的变化...",
                    },
                    {
                        "round_number": 2,
                        "player": {"name": "玩家2", "profile": "玩家2 30岁 美国 科技/工程师"},
                        "drawn_card": None,
                        "card_type": "设定卡",
                        "speech": "我同意，特别是对我们这个行业...",
                    },
                ],
                "facilitator_summary": "玩家们普遍认为 AI 将带来重大变革",
            },
            {
                "phase": "事件响应阶段",
                "phase_name": "事件响应阶段",
                "cards_drawn": [
                    {"player": 1, "type": "事件卡", "card": {"title": "Driver 1", "description": "Description 1"}},
                ],
                "rounds": [
                    {
                        "round_number": 1,
                        "player": {"name": "张伟", "profile": "张伟 30岁 中国 科技/工程师"},
                        "drawn_card": {"title": "Driver 1"},
                        "card_type": "事件卡",
                        "speech": "这个事件让我想到了...",
                    }
                ],
                "facilitator_summary": "领导者的影响被广泛讨论",
            },
            {
                "phase": "身份响应阶段",
                "phase_name": "身份响应阶段",
                "cards_drawn": [
                    {"player": 1, "type": "身份卡", "card": {"title": "Test Leader", "description": "A test leader"}},
                ],
                "rounds": [
                    {
                        "round_number": 1,
                        "player": {"name": "张伟", "profile": "张伟 30岁 中国 科技/工程师"},
                        "drawn_card": {"title": "Test Leader"},
                        "card_type": "身份卡",
                        "speech": "面对这个身份设定，我会...",
                    }
                ],
                "facilitator_summary": "玩家们探讨了应对策略",
            },
            {
                "phase": "总结阶段",
                "phase_name": "总结阶段",
                "cards_drawn": [],
                "rounds": [
                    {
                        "round_number": 1,
                        "player": {"name": "张伟", "profile": "张伟 30岁 中国 科技/工程师"},
                        "drawn_card": None,
                        "card_type": "无",
                        "speech": "这次旅程让我明白了...",
                    }
                ],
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
        Reporter(str(output_path))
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
        assert len(data["phases"]) == 4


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

        assert "# Dreams & Disruptions" in content
        assert "## 模拟情景报告" in content
        assert "参与玩家档案" in content
        assert "张伟" in content
        assert "游戏流程" in content
        assert "情景设置阶段" in content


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
        assert "最终总结" in content
        assert "综合四个阶段" in content

        # Check all 4 phases are present
        assert "情景设置阶段" in content
        assert "事件响应阶段" in content
        assert "身份响应阶段" in content
        assert "总结阶段" in content
