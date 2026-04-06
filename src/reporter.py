"""Reporter for generating Markdown and JSON output."""
import json
import re
from pathlib import Path
from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .game_engine import Phase


def clean_text(text: str) -> str:
    """Clean up AI-generated text by removing markdown code blocks and JSON artifacts."""
    if not text:
        return text
    # Remove ```json and ``` wrappers
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    # Remove leading/trailing braces that might leak from JSON parsing
    text = text.strip()
    if text.startswith('{') and text.endswith('}'):
        text = text[1:-1].strip()
    # Remove "background_story": or similar JSON keys
    text = re.sub(r'^"background_story"\s*:\s*"', '', text)
    text = re.sub(r'"core_values"\s*:\s*"', '', text)
    return text


class Reporter:
    """Generates Markdown and JSON reports from game results."""

    def __init__(self, output_path: str = "./output", use_designer: bool = True):
        """Initialize reporter.

        Args:
            output_path: Base directory for output files
            use_designer: If True, use enhanced visual design for Markdown output
        """
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
        self.use_designer = use_designer

    def generate(self, result: dict, format: str = "both") -> dict[str, str]:
        """Generate output files.

        Args:
            result: Game result dictionary
            format: Output format - "markdown", "json", or "both"

        Returns:
            Dictionary with paths to generated files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_files = {}

        if format in ("markdown", "both"):
            md_path = self.output_path / f"game_{timestamp}.md"
            self._write_markdown(result, md_path)
            output_files["markdown"] = str(md_path)

        if format in ("json", "both"):
            json_path = self.output_path / f"game_{timestamp}.json"
            self._write_json(result, json_path)
            output_files["json"] = str(json_path)

        return output_files

    def _write_markdown(self, result: dict, path: Path) -> None:
        """Write Markdown report with new format.

        Args:
            result: Game result dictionary
            path: Output file path
        """
        if self.use_designer:
            # Use enhanced designer for beautiful output
            from .designer import ReportDesigner
            designer = ReportDesigner()
            content = designer.design_markdown(result)
            path.write_text(content, encoding="utf-8")
        else:
            # Use legacy format
            lines = []

            # Title
            lines.append("# Dreams & Disruptions 模拟报告\n")

            # Game info
            intro = result.get("intro", {})
            lines.append("## 游戏信息\n")
            lines.append(f"- **议题**: {intro.get('topic', 'N/A')}")
            lines.append(f"- **玩家数**: {intro.get('players_count', 0)}")
            lines.append(f"- **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

            # Player personas
            lines.append("## 参与玩家档案\n")
            personas = intro.get("personas", [])
            for i, p in enumerate(personas, 1):
                lines.append(f"### 玩家{i}: {p.get('name', 'Unknown')}")
                lines.append(f"- **国家**: {p.get('country', 'N/A')}")
                lines.append(f"- **年龄段**: {p.get('age_group', 'N/A')}")
                lines.append(f"- **职业**: {p.get('occupation', 'N/A')}")
                lines.append(f"- **经济状况**: {p.get('economic_status', 'N/A')}")
                lines.append(f"- **政治倾向**: {p.get('political_leaning', 'N/A')}")
                lines.append(f"- **技术态度**: {p.get('tech_attitude', 'N/A')}")

                # 新增维度
                if p.get('gender'):
                    lines.append(f"- **性别**: {p.get('gender')}")
                if p.get('hometown'):
                    lines.append(f"- **家乡**: {p.get('hometown')}")
                if p.get('education'):
                    lines.append(f"- **教育**: {p.get('education')}")
                if p.get('relationship_status'):
                    lines.append(f"- **感情状况**: {p.get('relationship_status')}")
                if p.get('personality_traits'):
                    lines.append(f"- **性格**: {p.get('personality_traits')}")
                if p.get('mbti'):
                    lines.append(f"- **MBTI**: {p.get('mbti')}")

                # 职业发展维度
                if p.get('work_experience'):
                    lines.append(f"- **工作年限**: {p.get('work_experience')}")
                if p.get('experience_level'):
                    lines.append(f"- **经验水平**: {p.get('experience_level')}")
                if p.get('job_level'):
                    lines.append(f"- **职级**: {p.get('job_level')}")
                if p.get('professional_skills'):
                    lines.append(f"- **专业技能**: {p.get('professional_skills')}")

                if p.get('background_story'):
                    lines.append(f"\n**背景故事**: {clean_text(p['background_story'])}\n")
                if p.get('core_values'):
                    lines.append(f"**核心价值观**: {clean_text(p['core_values'])}\n")
                lines.append("")

            # Game phases
            lines.append("## 游戏流程\n")

            phases = result.get("phases", [])
            for i, phase_data in enumerate(phases, 1):
                phase_name = phase_data.get("phase_name", f"阶段{i}")

                # Phase separator
                lines.append("")
                lines.append("======================")
                lines.append(f"=== 第{i}阶段：{phase_name} ===")
                lines.append("======================")
                lines.append("")

                # Cards drawn
                cards_drawn = phase_data.get("cards_drawn", [])
                if cards_drawn:
                    lines.append("**卡牌抽取**:")
                    for card_info in cards_drawn:
                        if isinstance(card_info, dict):
                            card_type = card_info.get("type", "卡牌")
                            card = card_info.get("card", {})
                            card_title = card.get("title", "未知")
                            card_desc = card.get("description", "")
                            lines.append(f"* {card_type}: {card_title}")
                            lines.append(f"  > {card_desc}")
                        else:
                            # Handle legacy format
                            lines.append(f"* 卡牌：{card_info}")
                    lines.append("")

                # Rounds (player speeches)
                rounds = phase_data.get("rounds", [])
                if rounds:
                    lines.append("**玩家发言**:")
                    lines.append("")
                    for round_data in rounds:
                        player = round_data.get("player", {})
                        player_name = player.get("name", f"玩家{round_data.get('round_number', '?')}")
                        player_profile = player.get("profile", "")
                        card_type = round_data.get("card_type", "无")
                        drawn_card = round_data.get("drawn_card", {})
                        speech = round_data.get("speech", "")

                        # Player header with profile
                        lines.append(f"---")
                        lines.append(f"**{player_name}** ({player_profile})")
                        if drawn_card:
                            lines.append(f"\n*抽取{card_type}: {drawn_card.get('title', '')}*")
                        lines.append(f"\n{speech}\n")
                    lines.append("")

                # Facilitator summary
                facilitator_summary = phase_data.get("facilitator_summary", "")
                if facilitator_summary:
                    lines.append("**主持人总结**:")
                    lines.append(f"{facilitator_summary}\n")

                # NEW: Expert commentary
                expert_commentary = phase_data.get("expert_commentary")
                if expert_commentary:
                    lines.append("")
                    lines.append("**🏛️ 专家评论**:")
                    lines.append("")
                    if expert_commentary.get("anthropologist"):
                        lines.append("▍ **人类学家视角**:")
                        lines.append(f"{expert_commentary['anthropologist']}\n")
                    if expert_commentary.get("headhunter"):
                        lines.append("▍ **猎头顾问视角**:")
                        lines.append(f"{expert_commentary['headhunter']}\n")
                    if expert_commentary.get("psychologist"):
                        lines.append("▍ **心理学家视角**:")
                        lines.append(f"{expert_commentary['psychologist']}\n")

            # Final summary
            final_summary = result.get("final_summary", "")
            if final_summary:
                lines.append("")
                lines.append("======================")
                lines.append("=== 最终总结 ===")
                lines.append("======================")
                lines.append("")
                lines.append(final_summary)
                lines.append("\n")

            # Write file
            path.write_text("\n".join(lines), encoding="utf-8")

    def _write_json(self, result: dict, path: Path) -> None:
        """Write JSON report.

        Args:
            result: Game result dictionary
            path: Output file path
        """
        # Add metadata
        output = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "version": "1.0.0",
            },
            **result
        }

        # Write file
        path.write_text(
            json.dumps(output, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
