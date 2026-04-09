"""Persona Repository for SQLite storage."""
import sqlite3
import json
from typing import Optional, Dict, Any
from .persona import Persona
from .ai_provider.base import AIProvider


# Common celebrity aliases mapping (nickname -> official name)
CELEBRITY_ALIASES = {
    # US Presidents
    "川普": "Trump",
    "特朗普": "Trump",
    "懂王": "Trump",
    "拜登": "Biden",
    "睡王": "Biden",
    # Tech CEOs
    "马斯克": "Musk",
    "Elon": "Musk",
    "马老板": "Musk",
    "马云": "马云",
    "Jack Ma": "马云",
    "马化腾": "马化腾",
    "Pony": "马化腾",
    # Chinese Leaders
    "毛主席": "毛泽东",
    "润之": "毛泽东",
    "习主席": "习近平",
    "总书记": "习近平",
    # Religious/Mythological figures
    "佛祖": "释迦牟尼",
    "佛陀": "释迦牟尼",
    "如来": "释迦牟尼",
    "乔达摩": "释迦牟尼",
    "悉达多": "释迦牟尼",
    "元始天尊": "元始天尊",
    "灵宝天尊": "灵宝天尊",
    "道德天尊": "道德天尊",
    "太上老君": "道德天尊",
    "玉皇大帝": "玉皇大帝",
    "观音": "观音菩萨",
    "观世音": "观音菩萨",
    "菩萨": "观音菩萨",
    "孔子": "孔子",
    "孔丘": "孔子",
    "老子": "老子",
    "李耳": "老子",
    "庄子": "庄子",
    "孟子": "孟子",
    # Others
    "比尔盖茨": "Bill Gates",
    "Bill Gates": "Bill Gates",
    "库克": "Tim Cook",
    "Tim Cook": "Tim Cook",
}


class PersonaRepository:
    """Repository for storing and retrieving personas."""

    def __init__(self, db_path: str = "./data/personas.db", ai_provider: Optional[AIProvider] = None):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None
        self.ai_provider = ai_provider  # Optional AI provider for name resolution

    def create_table(self) -> None:
        """Create personas table if not exists."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS personas (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                gender TEXT NOT NULL DEFAULT '男',
                age_group TEXT NOT NULL,
                occupation TEXT NOT NULL,
                economic_status TEXT NOT NULL,
                political_leaning TEXT NOT NULL,
                tech_attitude TEXT NOT NULL,
                background_story TEXT NOT NULL DEFAULT '',
                core_values TEXT NOT NULL DEFAULT '',
                hidden_assumptions TEXT NOT NULL DEFAULT '[]',
                arc_trigger TEXT,
                transformation TEXT,
                -- 地理与成长背景
                hometown TEXT DEFAULT '',
                upbringing TEXT DEFAULT '',
                -- 家庭状况
                parents_status TEXT DEFAULT '',
                relationship_status TEXT DEFAULT '',
                children_status TEXT DEFAULT '',
                has_pets TEXT DEFAULT '',
                -- 个人特征
                education TEXT DEFAULT '',
                personality_traits TEXT DEFAULT '',
                mbti TEXT DEFAULT '',
                secret_quirks TEXT DEFAULT '',
                -- 深层心理
                potential_archetype TEXT DEFAULT '',
                -- 职业发展
                work_experience TEXT DEFAULT '',
                experience_level TEXT DEFAULT '',
                job_level TEXT DEFAULT '',
                professional_skills TEXT DEFAULT '',
                -- 深度背景细节（新增）
                childhood_environment TEXT DEFAULT '',
                family_background TEXT DEFAULT '',
                important_relationships TEXT DEFAULT '',
                happiest_memory TEXT DEFAULT '',
                saddest_memory TEXT DEFAULT '',
                turning_point_memory TEXT DEFAULT '',
                current_life TEXT DEFAULT '',
                unfulfilled_dream TEXT DEFAULT ''
            )
        """)
        # Create custom_personas table for user-reviewed personas
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS custom_personas (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                gender TEXT NOT NULL DEFAULT '男',
                age_group TEXT NOT NULL,
                occupation TEXT NOT NULL,
                economic_status TEXT NOT NULL,
                political_leaning TEXT NOT NULL,
                tech_attitude TEXT NOT NULL,
                background_story TEXT NOT NULL DEFAULT '',
                core_values TEXT NOT NULL DEFAULT '',
                hidden_assumptions TEXT NOT NULL DEFAULT '[]',
                arc_trigger TEXT,
                transformation TEXT,
                -- 地理与成长背景
                hometown TEXT DEFAULT '',
                upbringing TEXT DEFAULT '',
                -- 家庭状况
                parents_status TEXT DEFAULT '',
                relationship_status TEXT DEFAULT '',
                children_status TEXT DEFAULT '',
                has_pets TEXT DEFAULT '',
                -- 个人特征
                education TEXT DEFAULT '',
                personality_traits TEXT DEFAULT '',
                mbti TEXT DEFAULT '',
                secret_quirks TEXT DEFAULT '',
                -- 深层心理
                potential_archetype TEXT DEFAULT '',
                -- 职业发展
                work_experience TEXT DEFAULT '',
                experience_level TEXT DEFAULT '',
                job_level TEXT DEFAULT '',
                professional_skills TEXT DEFAULT '',
                -- 深度背景细节（新增）
                childhood_environment TEXT DEFAULT '',
                family_background TEXT DEFAULT '',
                important_relationships TEXT DEFAULT '',
                happiest_memory TEXT DEFAULT '',
                saddest_memory TEXT DEFAULT '',
                turning_point_memory TEXT DEFAULT '',
                current_life TEXT DEFAULT '',
                unfulfilled_dream TEXT DEFAULT '',
                -- Metadata
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                source TEXT DEFAULT 'user_generated'
            )
        """)
        self.conn.commit()

    def save(self, persona: Persona) -> None:
        """Save a single persona."""
        if self.conn is None:
            self.create_table()

        def safe_json_dumps(value):
            """Safely convert any value to JSON string."""
            if value is None:
                return json.dumps([])
            if isinstance(value, list):
                return json.dumps(value, ensure_ascii=False)
            if isinstance(value, str):
                return value
            return json.dumps(value, ensure_ascii=False)

        self.conn.execute("""
            INSERT OR REPLACE INTO personas (
                id, name, country, gender, age_group, occupation, economic_status,
                political_leaning, tech_attitude, background_story, core_values,
                hidden_assumptions, arc_trigger, transformation,
                hometown, upbringing, parents_status, relationship_status,
                children_status, has_pets, education, personality_traits,
                mbti, secret_quirks, potential_archetype,
                work_experience, experience_level, job_level, professional_skills,
                childhood_environment, family_background, important_relationships,
                happiest_memory, saddest_memory, turning_point_memory,
                current_life, unfulfilled_dream
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            persona.id, persona.name, persona.country, persona.gender, persona.age_group,
            persona.occupation, persona.economic_status, persona.political_leaning,
            persona.tech_attitude, persona.background_story, persona.core_values,
            safe_json_dumps(persona.hidden_assumptions),
            persona.arc_trigger, persona.transformation,
            persona.hometown, persona.upbringing, persona.parents_status,
            persona.relationship_status, persona.children_status, persona.has_pets,
            persona.education, persona.personality_traits, persona.mbti,
            persona.secret_quirks, persona.potential_archetype,
            persona.work_experience, persona.experience_level, persona.job_level,
            safe_json_dumps(persona.professional_skills),
            persona.childhood_environment, persona.family_background,
            persona.important_relationships, persona.happiest_memory,
            persona.saddest_memory, persona.turning_point_memory,
            persona.current_life, persona.unfulfilled_dream
        ))
        self.conn.commit()

    def save_many(self, personas: list[Persona]) -> None:
        """Save multiple personas in a transaction."""
        if self.conn is None:
            self.create_table()

        cursor = self.conn.cursor()

        def safe_json_dumps(value):
            """Safely convert any value to JSON string."""
            if value is None:
                return json.dumps([])
            if isinstance(value, list):
                return json.dumps(value, ensure_ascii=False)
            if isinstance(value, str):
                # Already a string, might be JSON already or plain text
                return value
            return json.dumps(value, ensure_ascii=False)

        cursor.executemany("""
            INSERT OR REPLACE INTO personas (
                id, name, country, gender, age_group, occupation, economic_status,
                political_leaning, tech_attitude, background_story, core_values,
                hidden_assumptions, arc_trigger, transformation,
                hometown, upbringing, parents_status, relationship_status,
                children_status, has_pets, education, personality_traits,
                mbti, secret_quirks, potential_archetype,
                work_experience, experience_level, job_level, professional_skills,
                childhood_environment, family_background, important_relationships,
                happiest_memory, saddest_memory, turning_point_memory,
                current_life, unfulfilled_dream
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                p.id, p.name, p.country, p.gender, p.age_group, p.occupation, p.economic_status,
                p.political_leaning, p.tech_attitude, p.background_story, p.core_values,
                safe_json_dumps(p.hidden_assumptions), p.arc_trigger, p.transformation,
                p.hometown, p.upbringing, p.parents_status, p.relationship_status,
                p.children_status, p.has_pets, p.education, p.personality_traits,
                p.mbti, p.secret_quirks, p.potential_archetype,
                p.work_experience, p.experience_level, p.job_level,
                safe_json_dumps(p.professional_skills),
                p.childhood_environment, p.family_background, p.important_relationships,
                p.happiest_memory, p.saddest_memory, p.turning_point_memory,
                p.current_life, p.unfulfilled_dream
            )
            for p in personas
        ])
        self.conn.commit()

    def draw(self, count: int = 8, ensure_diversity: bool = True,
             filters: Optional[Dict[str, Any]] = None) -> list[Persona]:
        """Draw random personas from database.

        Args:
            count: Number of personas to draw
            ensure_diversity: If True, ensure maximum country diversity
            filters: Optional dict with attribute filters, e.g.:
                     {"occupation_contains": ["工程师", "医生"],
                      "country_exclude": ["美国"],
                      "age_group": ["18-25 岁", "26-35 岁"],
                      "education": ["大学本科"],
                      "occupation_exclude": ["囚犯"]}

        Returns:
            List of drawn personas
        """
        if self.conn is None:
            self.create_table()

        # Build WHERE clause based on filters
        where_clauses = []
        params = []

        if filters:
            # Occupation contains (fuzzy match for occupation keywords)
            if "occupation_contains" in filters and filters["occupation_contains"]:
                occ_keywords = filters["occupation_contains"]
                occ_conditions = []
                for keyword in occ_keywords:
                    occ_conditions.append("occupation LIKE ?")
                    params.append(f"%{keyword}%")
                if occ_conditions:
                    where_clauses.append(f"({' OR '.join(occ_conditions)})")

            # Occupation exclude
            if "occupation_exclude" in filters and filters["occupation_exclude"]:
                occ_excludes = filters["occupation_exclude"]
                for exc in occ_excludes:
                    where_clauses.append("occupation NOT LIKE ?")
                    params.append(f"%{exc}%")

            # Country exclude
            if "country_exclude" in filters and filters["country_exclude"]:
                country_excludes = filters["country_exclude"]
                for exc in country_excludes:
                    where_clauses.append("country != ?")
                    params.append(exc)

            # Age group filter
            if "age_group" in filters and filters["age_group"]:
                age_groups = filters["age_group"]
                placeholders = ",".join("?" * len(age_groups))
                where_clauses.append(f"age_group IN ({placeholders})")
                params.extend(age_groups)

            # Education filter
            if "education" in filters and filters["education"]:
                educations = filters["education"]
                placeholders = ",".join("?" * len(educations))
                where_clauses.append(f"education IN ({placeholders})")
                params.extend(educations)

            # Gender filter
            if "gender" in filters and filters["gender"]:
                genders = filters["gender"]
                placeholders = ",".join("?" * len(genders))
                where_clauses.append(f"gender IN ({placeholders})")
                params.extend(genders)

        where_clause = ""
        if where_clauses:
            where_clause = "WHERE " + " AND ".join(where_clauses)

        base_query = f"SELECT * FROM personas {where_clause}"

        if not ensure_diversity:
            cursor = self.conn.execute(
                f"{base_query} ORDER BY RANDOM() LIMIT ?", params + [count]
            )
            return [self._row_to_persona(row) for row in cursor.fetchall()]

        # Ensure diversity: first get diverse countries from filtered set
        cursor = self.conn.execute(
            f"SELECT DISTINCT country FROM personas {where_clause} ORDER BY RANDOM()", params
        )
        countries = [row[0] for row in cursor.fetchall()]

        if len(countries) == 0:
            return []

        # Shuffle countries and take up to 'count' countries
        random_countries = countries[:count]

        result = []
        for country in random_countries:
            # Build query for specific country with filters
            if where_clause:
                cursor = self.conn.execute(
                    f"SELECT * FROM personas WHERE country = ? AND {where_clause.replace('WHERE ', '')} ORDER BY RANDOM() LIMIT 1",
                    [country] + params
                )
            else:
                cursor = self.conn.execute(
                    "SELECT * FROM personas WHERE country = ? ORDER BY RANDOM() LIMIT 1",
                    (country,)
                )
            row = cursor.fetchone()
            if row:
                result.append(self._row_to_persona(row))

            if len(result) >= count:
                break

        # If we still need more personas, fill randomly
        if len(result) < count:
            existing_ids = [p.id for p in result]
            placeholders = ",".join("?" * len(existing_ids)) if existing_ids else ""
            if placeholders and where_clause:
                cursor = self.conn.execute(
                    f"SELECT * FROM personas WHERE id NOT IN ({placeholders}) AND {where_clause.replace('WHERE ', '')} ORDER BY RANDOM() LIMIT ?",
                    existing_ids + params + [count - len(result)]
                )
            elif placeholders:
                cursor = self.conn.execute(
                    f"SELECT * FROM personas WHERE id NOT IN ({placeholders}) ORDER BY RANDOM() LIMIT ?",
                    existing_ids + [count - len(result)]
                )
            elif where_clause:
                cursor = self.conn.execute(
                    f"SELECT * FROM personas {where_clause} ORDER BY RANDOM() LIMIT ?",
                    params + [count - len(result)]
                )
            else:
                cursor = self.conn.execute(
                    "SELECT * FROM personas ORDER BY RANDOM() LIMIT ?",
                    (count - len(result),)
                )
            result.extend([self._row_to_persona(row) for row in cursor.fetchall()])

        return result[:count]

    def count(self) -> int:
        """Get total number of personas."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.execute("SELECT COUNT(*) FROM personas")
        return cursor.fetchone()[0]

    def get_by_id(self, persona_id: int) -> Optional[Persona]:
        """Get persona by ID."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.execute(
            "SELECT * FROM personas WHERE id = ?", (persona_id,)
        )
        row = cursor.fetchone()
        return self._row_to_persona(row) if row else None

    def get_by_ids(self, persona_ids: list[int]) -> list[Persona]:
        if not persona_ids:
            return []
        personas: list[Persona] = []
        for persona_id in persona_ids:
            persona = self.get_by_id(persona_id)
            if persona:
                personas.append(persona)
        return personas

    def get_all(self) -> list[Persona]:
        """Get all personas."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.execute("SELECT * FROM personas")
        return [self._row_to_persona(row) for row in cursor.fetchall()]

    def _row_to_persona(self, row: tuple) -> Persona:
        """Convert database row to Persona."""
        return Persona(
            id=row[0],
            name=row[1],
            country=row[2],
            gender=row[3] or "男",
            age_group=row[4],
            occupation=row[5],
            economic_status=row[6],
            political_leaning=row[7],
            tech_attitude=row[8],
            background_story=row[9],
            core_values=row[10],
            hidden_assumptions=json.loads(row[11]),
            arc_trigger=row[12],
            transformation=row[13],
            # 地理与成长背景
            hometown=row[14] or "",
            upbringing=row[15] or "",
            # 家庭状况
            parents_status=row[16] or "",
            relationship_status=row[17] or "",
            children_status=row[18] or "",
            has_pets=row[19] or "",
            # 个人特征
            education=row[20] or "",
            personality_traits=row[21] or "",
            mbti=row[22] or "",
            secret_quirks=row[23] or "",
            # 深层心理
            potential_archetype=row[24] or "",
            # 职业发展
            work_experience=row[25] or "",
            experience_level=row[26] or "",
            job_level=row[27] or "",
            professional_skills=row[28] or "",
            # 深度背景细节（新增）
            childhood_environment=row[29] or "",
            family_background=row[30] or "",
            important_relationships=row[31] or "",
            happiest_memory=row[32] or "",
            saddest_memory=row[33] or "",
            turning_point_memory=row[34] or "",
            current_life=row[35] or "",
            unfulfilled_dream=row[36] or "",
        )

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self) -> "PersonaRepository":
        """Context manager entry."""
        self.create_table()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()

    # ==================== Custom Personas Methods ====================

    def save_custom(self, persona: Persona) -> None:
        """Save a custom user-generated persona to custom_personas table."""
        if self.conn is None:
            self.create_table()

        # Check if ID already exists, if so assign new ID
        cursor = self.conn.execute("SELECT MAX(id) FROM custom_personas")
        max_id = cursor.fetchone()[0] or 0
        if persona.id <= max_id:
            persona.id = max_id + 1

        def safe_json_dumps(value):
            """Safely convert any value to JSON string."""
            if value is None:
                return json.dumps([])
            if isinstance(value, list):
                return json.dumps(value, ensure_ascii=False)
            if isinstance(value, str):
                return value
            return json.dumps(value, ensure_ascii=False)

        self.conn.execute("""
            INSERT INTO custom_personas (
                id, name, country, gender, age_group, occupation, economic_status,
                political_leaning, tech_attitude, background_story, core_values,
                hidden_assumptions, arc_trigger, transformation,
                hometown, upbringing, parents_status, relationship_status,
                children_status, has_pets, education, personality_traits,
                mbti, secret_quirks, potential_archetype,
                work_experience, experience_level, job_level, professional_skills,
                childhood_environment, family_background, important_relationships,
                happiest_memory, saddest_memory, turning_point_memory,
                current_life, unfulfilled_dream, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            persona.id, persona.name, persona.country, persona.gender, persona.age_group,
            persona.occupation, persona.economic_status, persona.political_leaning,
            persona.tech_attitude, persona.background_story, persona.core_values,
            safe_json_dumps(persona.hidden_assumptions),
            persona.arc_trigger, persona.transformation,
            persona.hometown, persona.upbringing, persona.parents_status,
            persona.relationship_status, persona.children_status, persona.has_pets,
            persona.education, persona.personality_traits, persona.mbti,
            persona.secret_quirks, persona.potential_archetype,
            persona.work_experience, persona.experience_level, persona.job_level,
            safe_json_dumps(persona.professional_skills),
            persona.childhood_environment, persona.family_background,
            persona.important_relationships, persona.happiest_memory,
            persona.saddest_memory, persona.turning_point_memory,
            persona.current_life, persona.unfulfilled_dream,
            'user_generated'
        ))
        self.conn.commit()

    def find_custom_by_name(self, name: str) -> Optional[Persona]:
        """Find custom persona by name with alias resolution and AI matching.

        Matching strategy (in order):
        1. Local alias mapping (e.g., "川普" → "Trump")
        2. Direct SQL LIKE match
        3. AI model resolution (if ai_provider is available)

        Args:
            name: Input name (can be nickname, alias, or full name)

        Returns:
            Matching Persona or None
        """
        if self.conn is None:
            self.create_table()

        # Step 1: Try local alias mapping first (fast, no AI call)
        resolved_name = self.resolve_name_with_alias(name)
        if resolved_name != name:
            print(f"  [Alias] {name} → {resolved_name}")
            cursor = self.conn.execute(
                "SELECT * FROM custom_personas WHERE name LIKE ? ORDER BY created_at DESC LIMIT 1",
                (f"%{resolved_name}%",)
            )
            row = cursor.fetchone()
            if row:
                return self._row_to_persona(row)

        # Step 2: Try direct SQL LIKE match with original name
        cursor = self.conn.execute(
            "SELECT * FROM custom_personas WHERE name LIKE ? ORDER BY created_at DESC LIMIT 1",
            (f"%{name}%",)
        )
        row = cursor.fetchone()
        if row:
            return self._row_to_persona(row)

        # Step 3: Try AI model resolution (fallback)
        # Note: This requires async, so we skip it for now in sync context
        # If AI resolution is needed, call resolve_name_with_ai first, then search

        return None

    def get_custom_by_name(self, name: str) -> list[Persona]:
        """Get all custom personas matching name (exact or partial match)."""
        if self.conn is None:
            self.create_table()

        # Try exact match first
        cursor = self.conn.execute(
            "SELECT * FROM custom_personas WHERE name = ?", (name,)
        )
        results = [self._row_to_persona(row) for row in cursor.fetchall()]

        if not results:
            # Try partial match
            cursor = self.conn.execute(
                "SELECT * FROM custom_personas WHERE name LIKE ? ORDER BY created_at DESC",
                (f"%{name}%",)
            )
            results = [self._row_to_persona(row) for row in cursor.fetchall()]

        return results

    def get_all_custom(self) -> list[Persona]:
        """Get all custom personas."""
        if self.conn is None:
            self.create_table()

        cursor = self.conn.execute("SELECT * FROM custom_personas ORDER BY created_at DESC")
        return [self._row_to_persona(row) for row in cursor.fetchall()]

    def count_custom(self) -> int:
        """Get total number of custom personas."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.execute("SELECT COUNT(*) FROM custom_personas")
        return cursor.fetchone()[0]

    async def resolve_name_with_ai(self, name: str) -> Optional[str]:
        """Use AI model to resolve name aliases to official names.

        Args:
            name: Input name (could be nickname, alias, or full name)

        Returns:
            Resolved official name if AI recognizes it, None otherwise
        """
        if self.ai_provider is None:
            return None

        system_prompt = """你是一个名人知识图谱助手。你的任务是：
1. 判断用户输入的是否为名人名字（包括昵称、别名、简称等）
2. 如果是名人，返回其最广为人知的官方名字
3. 如果不是名人或无法识别，返回 null

返回格式：纯文本，只返回官方名字或 null

示例：
- 输入："川普" → 输出："Donald Trump"
- 输入："毛主席" → 输出："毛泽东"
- 输入："马云" → 输出："马云"
- 输入："马斯克" → 输出："Elon Musk"
- 输入："普通人" → 输出："null"
"""

        try:
            response = await self.ai_provider.generate_async(
                system_prompt,
                f"请识别这个名字：{name}",
                max_tokens=50,
                temperature=0.1
            )
            response = response.strip()

            # Handle null response
            if response.lower() == "null" or response == "":
                return None

            return response
        except Exception as e:
            print(f"Warning: AI name resolution failed: {e}")
            return None

    def resolve_name_with_alias(self, name: str) -> str:
        """Resolve name using local alias mapping.

        Args:
            name: Input name (could be nickname or alias)

        Returns:
            Resolved name or original name if no alias found
        """
        # Direct match in alias map
        if name in CELEBRITY_ALIASES:
            return CELEBRITY_ALIASES[name]

        # Partial match - check if input contains any alias key
        for alias, official in CELEBRITY_ALIASES.items():
            if alias in name or name in alias:
                return official

        return name

    def draw_with_custom(
        self,
        count: int = 8,
        custom_names: Optional[list[str]] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> list[Persona]:
        """Draw personas, prioritizing custom personas by name.

        Args:
            count: Total number of personas to draw
            custom_names: List of names to look for in custom_personas table
            filters: Optional filters for the remaining personas

        Returns:
            List of personas (custom first, then random from main table)
        """
        result = []

        # Step 1: Try to get custom personas by name
        if custom_names:
            for name in custom_names:
                custom_persona = self.find_custom_by_name(name)
                if custom_persona:
                    result.append(custom_persona)
                    print(f"  [Custom] 找到：{custom_persona.name}")
                else:
                    print(f"  [Custom] 未找到：{name}（将从普通 personas 中补充）")

        # Step 2: Fill remaining from main personas table
        remaining = count - len(result)
        if remaining > 0:
            main_personas = self.draw(count=remaining, ensure_diversity=True, filters=filters)
            result.extend(main_personas)

        return result[:count]
