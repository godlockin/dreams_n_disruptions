"""Persona data class for Dreams & Disruptions."""
from dataclasses import dataclass, field


@dataclass
class Persona:
    """A persona (character) in the game.

    Complete Persona Dimensions:
    ===========================
    【基础人口统计】
    - id: 唯一标识
    - name: 姓名
    - country: 国家
    - gender: 性别（男/女/非二元）
    - age_group: 年龄段
    - occupation: 职业
    - economic_status: 经济状况
    - political_leaning: 政治倾向
    - tech_attitude: 技术态度

    【AI 生成内容】
    - background_story: 背景故事
    - core_values: 核心价值观
    - hidden_assumptions: 隐性假设列表
    - arc_trigger: 角色弧光触发点
    - transformation: 转变方向

    【地理与成长背景】
    - hometown: 家乡（城市/小镇/乡村）
    - upbringing: 成长环境描述

    【家庭状况】
    - parents_status: 父母情况
    - relationship_status: 感情状况
    - children_status: 子女状况
    - has_pets: 是否养宠物

    【个人特征】
    - education: 教育水平
    - personality_traits: 性格特征
    - mbti: MBTI 类型
    - secret_quirks: 不为人知的小癖好

    【深层心理】
    - potential_archetype: 潜在人格原型

    【职业发展】
    - work_experience: 工作年限
    - experience_level: 经验水平
    - job_level: 职级
    - professional_skills: 专业技能
    """
    # Basic demographics
    id: int
    name: str
    country: str
    gender: str  # 新增：性别
    age_group: str
    occupation: str
    economic_status: str
    political_leaning: str
    tech_attitude: str

    # AI-generated content
    background_story: str = ""
    core_values: str = ""

    # Hidden assumptions and character arc
    hidden_assumptions: list[str] | None = None
    arc_trigger: str | None = None
    transformation: str | None = None

    # ========== 地理与成长背景 ==========
    hometown: str = ""  # 家乡（城市/小镇/乡村）
    upbringing: str = ""  # 成长环境描述

    # ========== 家庭状况 ==========
    parents_status: str = ""  # 父母情况（健在/离异/早逝等）
    relationship_status: str = ""  # 感情状况（已婚/单身/离异/丧偶）
    children_status: str = ""  # 子女状况（无子女/有几个孩子及年龄）
    has_pets: str = ""  # 是否养宠物

    # ========== 个人特征 ==========
    education: str = ""  # 教育水平
    personality_traits: str = ""  # 性格特征
    mbti: str = ""  # MBTI 类型
    secret_quirks: str = ""  # 不为人知的小癖好

    # ========== 深层心理 ==========
    potential_archetype: str = ""  # 潜在人格原型

    # ========== 职业发展 ==========
    work_experience: str = ""  # 工作年限（如"5 年"、"10 年以上"）
    experience_level: str = ""  # 经验水平（如"初级"、"中级"、"高级"、"专家"）
    job_level: str = ""  # 职级（如"P5"、"高级经理"、"总监"）
    professional_skills: str = ""  # 专业技能（如"Python, 机器学习，项目管理"）

    # ========== 深度背景细节（新增） ==========
    childhood_environment: str = ""  # 童年成长环境（具体社区/邻里/住房）
    family_background: str = ""  # 家庭背景（父母职业/教育/氛围）
    important_relationships: str = ""  # 重要他人（朋友/老师/恋人）
    happiest_memory: str = ""  # 最开心的回忆
    saddest_memory: str = ""  # 最难过的回忆
    turning_point_memory: str = ""  # 人生转折点
    current_life: str = ""  # 当前生活状态
    unfulfilled_dream: str = ""  # 未实现的梦想

    def to_summary(self) -> str:
        """Return a brief summary of the persona."""
        return f"{self.name} ({self.country}, {self.age_group}, {self.occupation})"

    def to_system_prompt(self) -> str:
        """Return system prompt for AI role-playing."""
        parts = [f"你扮演 {self.name}，{self.gender}，{self.background_story}"]

        # 添加家庭和成长背景
        background_parts = []
        if self.hometown:
            background_parts.append(f"家乡是{self.hometown}")
        if self.upbringing:
            background_parts.append(self.upbringing)
        if self.parents_status:
            background_parts.append(f"父母{self.parents_status}")
        if self.relationship_status:
            background_parts.append(f"{self.relationship_status}")
        if self.children_status:
            background_parts.append(f"{self.children_status}")
        if self.has_pets:
            background_parts.append(f"{self.has_pets}")

        if background_parts:
            parts.append(f"背景：{'；'.join(background_parts)}")

        # 添加个人特征
        traits_parts = []
        if self.education:
            traits_parts.append(f"学历{self.education}")
        if self.mbti:
            traits_parts.append(f"MBTI 类型{self.mbti}")
        if self.personality_traits:
            traits_parts.append(self.personality_traits)
        if self.secret_quirks:
            traits_parts.append(f"小癖好：{self.secret_quirks}")

        if traits_parts:
            parts.append(f"特征：{'；'.join(traits_parts)}")

        # 添加核心价值观
        if self.core_values:
            parts.append(f"核心价值观：{self.core_values}")

        # 添加隐性假设
        if self.hidden_assumptions:
            assumptions = "；".join(self.hidden_assumptions)
            parts.append(f"潜意识里相信：{assumptions}")

        # 添加潜在人格
        if self.potential_archetype:
            parts.append(f"潜在人格：{self.potential_archetype}")

        # 添加职业发展信息
        career_parts = []
        if self.work_experience:
            career_parts.append(f"工龄{self.work_experience}")
        if self.experience_level:
            career_parts.append(self.experience_level)
        if self.job_level:
            career_parts.append(f"职级{self.job_level}")
        if self.professional_skills:
            career_parts.append(f"技能：{self.professional_skills}")

        if career_parts:
            parts.append(f"职业发展：{';'.join(career_parts)}")

        parts.append("请始终从这个人物的真实视角发言，保持角色一致性。")
        return "\n".join(parts)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        import json
        return {
            "id": self.id,
            "name": self.name,
            "country": self.country,
            "gender": self.gender,
            "age_group": self.age_group,
            "occupation": self.occupation,
            "economic_status": self.economic_status,
            "political_leaning": self.political_leaning,
            "tech_attitude": self.tech_attitude,
            "background_story": self.background_story,
            "core_values": self.core_values,
            "hidden_assumptions": self.hidden_assumptions or [],
            "arc_trigger": self.arc_trigger,
            "transformation": self.transformation,
            # 地理与成长背景
            "hometown": self.hometown,
            "upbringing": self.upbringing,
            # 家庭状况
            "parents_status": self.parents_status,
            "relationship_status": self.relationship_status,
            "children_status": self.children_status,
            "has_pets": self.has_pets,
            # 个人特征
            "education": self.education,
            "personality_traits": self.personality_traits,
            "mbti": self.mbti,
            "secret_quirks": self.secret_quirks,
            # 深层心理
            "potential_archetype": self.potential_archetype,
            # 职业发展
            "work_experience": self.work_experience,
            "experience_level": self.experience_level,
            "job_level": self.job_level,
            "professional_skills": self.professional_skills,
            # 深度背景细节
            "childhood_environment": self.childhood_environment,
            "family_background": self.family_background,
            "important_relationships": self.important_relationships,
            "happiest_memory": self.happiest_memory,
            "saddest_memory": self.saddest_memory,
            "turning_point_memory": self.turning_point_memory,
            "current_life": self.current_life,
            "unfulfilled_dream": self.unfulfilled_dream,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Persona":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            country=data["country"],
            gender=data.get("gender", "男"),
            age_group=data["age_group"],
            occupation=data["occupation"],
            economic_status=data["economic_status"],
            political_leaning=data["political_leaning"],
            tech_attitude=data["tech_attitude"],
            background_story=data.get("background_story", ""),
            core_values=data.get("core_values", ""),
            hidden_assumptions=data.get("hidden_assumptions"),
            arc_trigger=data.get("arc_trigger"),
            transformation=data.get("transformation"),
            # 地理与成长背景
            hometown=data.get("hometown", ""),
            upbringing=data.get("upbringing", ""),
            # 家庭状况
            parents_status=data.get("parents_status", ""),
            relationship_status=data.get("relationship_status", ""),
            children_status=data.get("children_status", ""),
            has_pets=data.get("has_pets", ""),
            # 个人特征
            education=data.get("education", ""),
            personality_traits=data.get("personality_traits", ""),
            mbti=data.get("mbti", ""),
            secret_quirks=data.get("secret_quirks", ""),
            # 深层心理
            potential_archetype=data.get("potential_archetype", ""),
            # 职业发展
            work_experience=data.get("work_experience", ""),
            experience_level=data.get("experience_level", ""),
            job_level=data.get("job_level", ""),
            professional_skills=data.get("professional_skills", ""),
            # 深度背景细节
            childhood_environment=data.get("childhood_environment", ""),
            family_background=data.get("family_background", ""),
            important_relationships=data.get("important_relationships", ""),
            happiest_memory=data.get("happiest_memory", ""),
            saddest_memory=data.get("saddest_memory", ""),
            turning_point_memory=data.get("turning_point_memory", ""),
            current_life=data.get("current_life", ""),
            unfulfilled_dream=data.get("unfulfilled_dream", ""),
        )
