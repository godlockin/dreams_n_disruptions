"""Persona Repository for SQLite storage."""
import sqlite3
import json
import random
from typing import Optional
from .persona import Persona


class PersonaRepository:
    """Repository for storing and retrieving personas."""

    def __init__(self, db_path: str = "./data/personas.db"):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None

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
        self.conn.commit()

    def save(self, persona: Persona) -> None:
        """Save a single persona."""
        if self.conn is None:
            self.create_table()

        def safe_json_dumps(value):
            """Safely convert any value to JSON string."""
            if value is None:
                return json.dumps([])
            if isinstance(value, str):
                return value
            return json.dumps(value)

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
            if isinstance(value, str):
                # Already a string, might be JSON already or plain text
                return value
            return json.dumps(value)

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

    def draw(self, count: int = 8, ensure_diversity: bool = True) -> list[Persona]:
        """Draw random personas from database.

        Args:
            count: Number of personas to draw
            ensure_diversity: If True, ensure maximum country diversity

        Returns:
            List of drawn personas
        """
        if self.conn is None:
            self.create_table()

        if not ensure_diversity:
            cursor = self.conn.execute(
                "SELECT * FROM personas ORDER BY RANDOM() LIMIT ?", (count,)
            )
            return [self._row_to_persona(row) for row in cursor.fetchall()]

        # Ensure diversity: first get diverse countries, then one persona per country
        cursor = self.conn.execute(
            "SELECT DISTINCT country FROM personas ORDER BY RANDOM()"
        )
        countries = [row[0] for row in cursor.fetchall()]

        if len(countries) == 0:
            return []

        # Shuffle countries and take up to 'count' countries
        random_countries = countries[:count]

        result = []
        for country in random_countries:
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
            if placeholders:
                cursor = self.conn.execute(
                    f"SELECT * FROM personas WHERE id NOT IN ({placeholders}) ORDER BY RANDOM() LIMIT ?",
                    existing_ids + [count - len(result)]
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
