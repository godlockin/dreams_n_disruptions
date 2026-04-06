"""Mock AI Provider for testing."""
import json
import random
from .base import AIProvider


class MockAIProvider(AIProvider):
    """Mock AI Provider for testing without API calls."""

    def __init__(self, default_response: str = "这是一个模拟回复。"):
        self.default_response = default_response
        self.call_count = 0
        self.last_prompts: tuple[str, str] = ("", "")
        self.response_override: dict[str, str] = {}
        # Diverse pools for mock persona generation
        self.hometowns = ["北京", "上海", "纽约", "伦敦", "东京", "巴黎", "柏林", "小城镇", "乡村", "郊区"]
        self.mbti_types = ["INTJ", "INTP", "ENTJ", "ENTP", "INFJ", "INFP", "ENFJ", "ENFP", "ISTJ", "ISFJ", "ESTJ", "ESFJ", "ISTP", "ISFP", "ESTP", "ESFP"]
        self.education_levels = ["小学及以下", "初中", "高中/中专", "职业培训", "大专", "大学本科", "硕士研究生", "博士研究生"]
        self.relationship_statuses = ["单身", "恋爱中", "已婚", "离异", "丧偶", "分居"]
        self.personality_traits = ["内向", "外向", "理性", "感性", "谨慎", "冒险", "善良", "幽默", "严肃", "乐观", "悲观", "完美主义", "有责任感", "创造力强", "逻辑性强", "同理心强"]
        self.background_stories = [
            "在{hometown}长大，{education}后进入行业。一次旅行中接触到新技术，从此改变职业方向。",
            "出身{hometown}普通家庭，凭借努力获得今日成就。经历过创业失败，现在更加稳重。",
            "{hometown}的童年经历塑造了独特世界观。曾在跨国工作，现寻求工作与生活的平衡。",
            "从小对{occupation}充满热情，经过多年钻研成为专家。业余时间是狂热的户外爱好者。",
            "人生因一次意外转折而改变。现在专注于{occupation}，同时培养年轻一代。",
        ]
        self.core_values = [
            "终身学习 > 家庭和睦 > 诚实正直",
            "独立思考 > 创造力 > 社会责任",
            "自由探索 > 个人成长 > 友谊",
            "健康第一 > 简单生活 > 精神富足",
            "影响力 > 创新 > 团队合作",
            "平静内心 > 真实自我 > 自然和谐",
        ]
        self.assumptions_pool = [
            ["努力终有回报", "科技是双刃剑"],
            ["人人生而平等", "变化是唯一的常数"],
            ["知识改变命运", "关系网决定上限"],
            ["健康最重要", "时间比金钱宝贵"],
            ["诚实是最好的策略", "失败是成功之母"],
        ]
        self.quirks = ["收集复古明信片", "每天早晨冥想 30 分钟", "偷偷写网络小说", "是某个冷门乐队的超级粉丝", "喜欢尝试各种手冲咖啡", "周末去做志愿者"]
        self.archetypes = ["英雄", "照顾者", "探索者", "叛逆者", "创造者", "智者", "魔法师", "普通人", "情人", "小丑"]

    def _generate_persona_json(self, user_message: str) -> str:
        """Generate diverse persona data as JSON."""
        # Extract name from user message if possible
        name = "Person"
        if "姓名：" in user_message:
            for line in user_message.split("\n"):
                if "姓名：" in line:
                    name = line.split("姓名：")[1].strip()
                    break

        hometown = random.choice(self.hometowns)
        education = random.choice(self.education_levels)
        relationship = random.choice(self.relationship_statuses)
        traits = random.sample(self.personality_traits, random.randint(2, 4))
        story = random.choice(self.background_stories).format(
            hometown=hometown, education=education, occupation="这个领域"
        )

        data = {
            "background_story": story,
            "core_values": random.choice(self.core_values),
            "hidden_assumptions": random.choice(self.assumptions_pool),
            "hometown": hometown,
            "upbringing": f"在{hometown}的{random.choice(['繁华市区', '安静社区', '文化氛围浓厚'])}环境中长大。",
            "parents_status": random.choice(["健在，退休", "健在，仍在工作", "单亲家庭", "父母早逝"]),
            "relationship_status": relationship,
            "children_status": random.choice(["无子女", "有一个孩子", "有两个孩子", "孩子已成年"]),
            "has_pets": random.choice(["养了一只猫", "养了一只狗", "养了鱼", "没有宠物"]),
            "education": education,
            "personality_traits": random.choice(["开朗", "沉稳", "热情", "冷静"]),
            "mbti": random.choice(self.mbti_types),
            "secret_quirks": random.choice(self.quirks),
            "potential_archetype": random.choice(self.archetypes),
            # Deep background fields
            "childhood_environment": f"在{hometown}的一个普通社区长大，邻里关系和睦，小时候经常在院子里和邻居孩子玩耍。",
            "family_background": f"父母是普通职工，家庭经济状况{random.choice(['一般', '尚可', '殷实'])}，家庭氛围温馨，父母重视教育。",
            "important_relationships": "有一个从小一起长大的好朋友，最敬重高中时的班主任老师，大学时遇到过一位影响深远的恋人。",
            "happiest_memory": f"收到{education}录取通知书的那天，全家人都为他们高兴，那是人生中最骄傲的时刻。",
            "saddest_memory": "高中时最好的朋友因家庭原因转学，从此失去联系，至今 masih 偶尔想起。",
            "turning_point_memory": f"大学毕业后决定进入这个行业，这个选择改变了整个人生轨迹，从此走上职业道路。",
            "current_life": f"现在独自居住在{hometown}，每天朝九晚五，周末喜欢宅在家里看书或追剧，生活平静而充实。",
            "unfulfilled_dream": "一直想环游世界，但因为工作和经济原因迟迟未能实现，这是心中最大的遗憾。",
        }
        return json.dumps(data, ensure_ascii=False)

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate mock response."""
        self.call_count += 1
        self.last_prompts = (system_prompt, user_message)

        # Check for override based on user message keywords
        for keyword, response in self.response_override.items():
            if keyword in user_message:
                return response

        # If this looks like a persona enrichment request, return diverse JSON
        if "请为以下角色生成详细内容" in user_message or "background_story" in system_prompt:
            return self._generate_persona_json(user_message)

        return self.default_response

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Generate mock response asynchronously."""
        return self.generate(system_prompt, user_message, max_tokens, temperature)

    def set_response(self, response: str) -> None:
        """Set default response."""
        self.default_response = response

    def add_response_override(self, keyword: str, response: str) -> None:
        """Add response override for specific keywords."""
        self.response_override[keyword] = response

    def reset(self) -> None:
        """Reset call count and history."""
        self.call_count = 0
        self.last_prompts = ("", "")
