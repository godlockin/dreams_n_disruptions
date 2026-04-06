"""Designer module for beautifying game reports with enhanced visual design."""
from pathlib import Path
from datetime import datetime
from typing import Optional


class ReportDesigner:
    """Designs beautiful, visually enhanced reports with improved typography and layout."""

    # Visual design constants - simplified for cleaner look
    H1_UNDERLINE = "=" * 60
    H2_UNDERLINE = "-" * 40
    BULLET_POINT = "•"

    def __init__(self, output_path: str = "./output"):
        """Initialize designer.

        Args:
            output_path: Base directory for output files
        """
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)

    def design_markdown(self, result: dict) -> str:
        """Generate a beautifully designed Markdown report with clean layout.

        Args:
            result: Game result dictionary

        Returns:
            Formatted Markdown string
        """
        lines = []

        # Title - centered style with clean underline
        lines.append("# Dreams & Disruptions")
        lines.append("")
        lines.append("## 模拟情景报告")
        lines.append("")

        # Meta info box
        lines.append(self._box_start("游戏信息"))
        intro = result.get("intro", {})
        lines.append(f"  **议题**: {intro.get('topic', 'N/A')}")
        lines.append(f"  **参与玩家**: {intro.get('players_count', 0)} 位")
        lines.append(f"  **生成时间**: {datetime.now().strftime('%Y 年 %m 月 %d 日 %H:%M')}")
        lines.append(self._box_end())
        lines.append("")

        # Player profiles with enhanced cards
        lines.append(self._h2("参与玩家档案"))
        lines.append("")
        personas = intro.get("personas", [])
        for i, p in enumerate(personas, 1):
            lines.append(self._player_card(p, i))
            lines.append("---")
            lines.append("")

        # Game phases
        lines.append(self._h2("游戏流程"))
        lines.append("")

        phases = result.get("phases", [])
        for i, phase_data in enumerate(phases, 1):
            phase_lines = self._design_phase(phase_data, i)
            lines.extend(phase_lines)

        # Final summary with special styling
        final_summary = result.get("final_summary", "")
        if final_summary:
            lines.append("")
            lines.append(self._h2("最终总结"))
            lines.append("")
            # Format summary as proper prose
            summary_paragraphs = self._format_prose(final_summary, max_width=100)
            for para in summary_paragraphs:
                lines.append(f"> {para}")
                lines.append("")

        return "\n".join(lines)

    def _h1(self, text: str) -> str:
        """Format as H1 heading with underline."""
        return f"{text}\n{self.H1_UNDERLINE}"

    def _h2(self, text: str) -> str:
        """Format as H2 heading with underline."""
        return f"{text}\n{self.H2_UNDERLINE}"

    def _h3(self, text: str) -> str:
        """Format as H3 heading with bold styling."""
        return f"**{text}**"

    def _box_start(self, title: str) -> str:
        """Start a boxed section."""
        return f"┌─ **{title}** " + "─" * 30

    def _box_end(self) -> str:
        """End a boxed section."""
        return "└" + "─" * 40 + "┘"

    def _quote_block(self, text: str) -> str:
        """Format as a quote block with > markers."""
        lines = []
        for line in text.split("\n"):
            if line.strip():
                lines.append(f"> {line}")
            else:
                lines.append("")
        return "\n".join(lines)

    def _player_card(self, persona: dict, index: int) -> str:
        """Generate a beautiful player card with optimized layout."""
        lines = []

        # Header with name and basic info
        name = persona.get("name", "Unknown")
        country = persona.get("country", "N/A")
        age_group = persona.get("age_group", "N/A")
        occupation = persona.get("occupation", "N/A")

        lines.append(self._h3(f"玩家 {index} · {name}"))
        lines.append("")

        # Compact profile summary line
        summary_parts = [country, age_group, occupation]
        lines.append(f"**{ ''.join(summary_parts) }**")
        lines.append("")

        # Two-column grid for attributes (more compact)
        lines.append("| | |")
        lines.append("|-|-|")

        # Row 1: Basic info
        lines.append(f"| 🌍 国家 | {country} |")
        lines.append(f"| 📅 年龄 | {age_group} |")
        lines.append(f"| 💼 职业 | {occupation} |")

        # Row 2: Economic/Political
        if persona.get('economic_status'):
            lines.append(f"| 💰 经济 | {persona['economic_status']} |")
        if persona.get('political_leaning'):
            lines.append(f"| 🏛️ 政治 | {persona['political_leaning']} |")
        if persona.get('tech_attitude'):
            lines.append(f"| 🤖 技术 | {persona['tech_attitude']} |")

        # Row 3: Career
        if persona.get('work_experience'):
            lines.append(f"| 📈 工龄 | {persona['work_experience']} |")
        if persona.get('experience_level'):
            lines.append(f"| 🎯 水平 | {persona['experience_level']} |")
        if persona.get('job_level'):
            lines.append(f"| 📊 职级 | {persona['job_level']} |")

        # Personal dimensions (compact)
        if persona.get('gender'):
            lines.append(f"| ⚧ 性别 | {persona['gender']} |")
        if persona.get('hometown'):
            lines.append(f"| 🏠 家乡 | {persona['hometown']} |")
        if persona.get('education'):
            lines.append(f"| 🎓 教育 | {persona['education']} |")
        if persona.get('mbti'):
            lines.append(f"| 🧩 MBTI | {persona['mbti']} |")

        # Professional skills (separate section, wrapped)
        if persona.get('professional_skills'):
            skills = persona['professional_skills']
            if isinstance(skills, str):
                skill_list = [s.strip() for s in skills.split(',')]
            else:
                skill_list = skills
            lines.append(f"| 🛠️ 技能 | {len(skill_list)} 项 |")

        lines.append("")

        # Skills detail as bullet list (better for long content)
        if persona.get('professional_skills'):
            lines.append("**专业技能**")
            lines.append("")
            if isinstance(skills, str):
                skill_list = [s.strip() for s in skills.split(',')]
            else:
                skill_list = skills
            for skill in skill_list:
                lines.append(f"  • {skill}")
            lines.append("")

        # Background story as formatted prose (not quote block for better readability)
        if persona.get('background_story'):
            lines.append("**背景故事**")
            lines.append("")
            story = persona['background_story']
            # Split long story into paragraphs
            paragraphs = self._format_prose(story, max_width=80)
            for para in paragraphs:
                lines.append(f"> {para}")
                lines.append("")
            lines.append("")

        # Core values as highlighted box
        if persona.get('core_values'):
            lines.append("**核心价值观**")
            lines.append("")
            values = persona['core_values']
            lines.append(f"> **{values}**")
            lines.append("")

        return "\n".join(lines)

    def _format_prose(self, text: str, max_width: int = 80) -> list:
        """Format prose text into readable paragraphs."""
        # If text contains Chinese, don't break words
        if any('\u4e00' <= c <= '\u9fff' for c in text):
            # Split by punctuation for Chinese text
            import re
            sentences = re.split(r'([,.!?。！？，、;；])', text)
            paragraphs = []
            current_para = []
            current_len = 0

            for sentence in sentences:
                if not sentence.strip():
                    continue
                current_para.append(sentence)
                current_len += len(sentence)

                if current_len >= max_width and sentence in '.!?。！？':
                    paragraphs.append(''.join(current_para))
                    current_para = []
                    current_len = 0

            if current_para:
                paragraphs.append(''.join(current_para))

            return [p.strip() for p in paragraphs if p.strip()]

        # For non-Chinese text, use simple line wrapping
        words = text.split()
        paragraphs = []
        current_line = []
        current_len = 0

        for word in words:
            if current_len + len(word) + 1 > max_width:
                if current_line:
                    paragraphs.append(' '.join(current_line))
                    current_line = []
                    current_len = 0
            current_line.append(word)
            current_len += len(word) + 1

        if current_line:
            paragraphs.append(' '.join(current_line))

        return paragraphs

    def _design_phase(self, phase_data: dict, phase_num: int) -> list:
        """Design a phase section with enhanced visuals and better spacing."""
        lines = []

        phase_name = phase_data.get("phase_name", f"阶段{phase_num}")

        # Phase header with cleaner decoration
        lines.append("")
        lines.append(self._h2(f"第{phase_num}阶段 · {phase_name}"))
        lines.append("")

        # Cards drawn section
        cards_drawn = phase_data.get("cards_drawn", [])
        if cards_drawn:
            lines.append(self._h3("📋 抽取卡牌"))
            lines.append("")
            for card_info in cards_drawn:
                if isinstance(card_info, dict):
                    card_type = card_info.get("type", "卡牌")
                    card = card_info.get("card", {})
                    card_title = card.get("title", "未知")
                    card_desc = card.get("description", "")
                    lines.append(f"**{card_type}**: {card_title}")
                    lines.append(f"> {card_desc}")
                else:
                    lines.append(f"  {self.BULLET_POINT} {card_info}")
            lines.append("")

        # Player speeches - compact format
        rounds = phase_data.get("rounds", [])
        if rounds:
            lines.append(self._h3("💭 玩家发言"))
            lines.append("")
            for round_data in rounds:
                player = round_data.get("player", {})
                player_name = player.get("name", f"玩家{round_data.get('round_number', '?')}")
                player_profile = player.get("profile", "")
                drawn_card = round_data.get("drawn_card", {})
                speech = round_data.get("speech", "")

                lines.append(self._design_speech(player_name, player_profile, drawn_card, speech))
                lines.append("")

        # Facilitator summary
        facilitator_summary = phase_data.get("facilitator_summary", "")
        if facilitator_summary:
            lines.append(self._h3("📝 主持人总结"))
            lines.append("")
            # Format as proper prose with paragraph breaks
            summary_paragraphs = self._format_prose(facilitator_summary, max_width=100)
            for para in summary_paragraphs:
                lines.append(f"> {para}")
                lines.append("")

        # Expert commentary
        expert_commentary = phase_data.get("expert_commentary")
        if expert_commentary:
            lines.append(self._h3("🎯 专家点评"))
            lines.append("")
            if expert_commentary.get("anthropologist"):
                lines.append(f"**人类学家**:")
                lines.append(f"> {expert_commentary['anthropologist']}")
                lines.append("")
            if expert_commentary.get("headhunter"):
                lines.append(f"**猎头顾问**:")
                lines.append(f"> {expert_commentary['headhunter']}")
                lines.append("")
            if expert_commentary.get("psychologist"):
                lines.append(f"**心理学家**:")
                lines.append(f"> {expert_commentary['psychologist']}")
                lines.append("")

        return lines

    def _design_speech(
        self,
        name: str,
        profile: str,
        card: Optional[dict],
        speech: str
    ) -> str:
        """Design a player speech section with compact, readable format."""
        lines = []

        # Player header - compact inline format
        lines.append(f"**{name}**")
        if profile:
            lines.append(f"*{profile}*")

        # Card info - inline
        if card:
            card_title = card.get("title", "")
            lines.append(f"  卡牌：**{card_title}**")

        # Speech - formatted as paragraphs with quote markers
        lines.append("")
        if speech:
            # Split speech into paragraphs for better readability
            paragraphs = self._format_prose(speech, max_width=100)
            for para in paragraphs:
                lines.append(f"> {para}")
                lines.append("")

        return "\n".join(lines)

    def save_report(self, content: str, filename: str) -> str:
        """Save the designed report to a file.

        Args:
            content: Markdown content
            filename: Output filename

        Returns:
            Path to saved file
        """
        path = self.output_path / filename
        path.write_text(content, encoding="utf-8")
        return str(path)
