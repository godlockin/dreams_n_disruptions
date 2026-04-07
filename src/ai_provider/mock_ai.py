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
        country = "中国"
        occupation = "无业"
        age_group = "26-35 岁"
        background_story = "普通人，在平凡的环境中成长，通过努力在各自领域取得了一定成就。"
        core_values = "努力工作 > 家庭和睦 > 诚实正直"

        # Check for celebrity names
        if "毛泽东" in user_message or "毛主席" in user_message:
            name = "毛泽东"
            country = "中国"
            occupation = "革命家/政治家/军事家"
            age_group = "51-65 岁"
            background_story = "出生于湖南湘潭韶山冲，早年投身革命，领导中国人民建立了新中国。作为伟大的马克思主义者，为中国革命和建设事业奋斗终身。"
            core_values = "为人民服务 > 共产主义理想 > 民族独立"
        elif "特朗普" in user_message or "Trump" in user_message or "Donald" in user_message:
            name = "Donald Trump"
            country = "美国"
            occupation = "商人/政治家"
            age_group = "51-65 岁"
            background_story = "出生于纽约富商家庭，后继承家族房地产生意并扩展到娱乐业，主持真人秀节目《飞黄腾达》，后投身政坛。"
            core_values = "美国优先 > 商业成功 > 个人品牌"
        elif "习近平" in user_message:
            name = "习近平"
            country = "中国"
            occupation = "政治家"
            age_group = "51-65 岁"
            background_story = "出生于陕西富平，早年下乡插队，后进入清华大学学习，长期从事地方和中央领导工作，致力于中华民族伟大复兴。"
            core_values = "中华民族伟大复兴 > 人民为中心 > 共同富裕"
        elif "拜登" in user_message or "Biden" in user_message:
            name = "Joe Biden"
            country = "美国"
            occupation = "政治家"
            age_group = "65 岁以上"
            background_story = "出生于宾夕法尼亚州，长期从事参议员工作，后担任副总统，致力于中产阶级利益和外交事务。"
            core_values = "民主价值 > 中产阶级 > 多边主义"
        elif "马斯克" in user_message or "Musk" in user_message:
            name = "Elon Musk"
            country = "美国"
            occupation = "企业家/工程师"
            age_group = "36-50 岁"
            background_story = "出生于南非，后移居美国，创立 PayPal、SpaceX、Tesla 等企业，致力于推动电动汽车和太空探索事业发展。"
            core_values = "技术创新 > 人类多行星物种 > 可持续发展"
        # Check for group descriptions (e.g., "20 年的小朋友", "90 后程序员")
        elif "小朋友" in user_message or "后" in user_message:
            # Generate based on era/group
            if "20 年" in user_message or "20 后" in user_message:
                age_group = "18-25 岁"
                occupation = random.choice(["学生", "初级员工", "实习生"])
                background_story = "2000 年代出生，成长于互联网时代，熟悉智能手机和社交媒体。经历了疫情在线学习，对新技术接受度高。"
                core_values = "个性表达 > 工作生活平衡 > 多元包容"
            elif "90 后" in user_message or "90 年" in user_message:
                age_group = "26-35 岁"
                occupation = random.choice(["软件工程师", "市场营销", "设计师", "产品经理"])
                background_story = "1990 年代出生，见证了中国互联网快速发展，大学毕业后进入职场，面临房价和职场竞争压力。"
                core_values = "自我实现 > 财务自由 > 体验式生活"
            elif "80 后" in user_message or "80 年" in user_message:
                age_group = "36-50 岁"
                occupation = random.choice(["经理", "企业家", "中层管理", "专业人士"])
                background_story = "1980 年代出生，改革开放后成长的一代，经历了经济高速增长，现在是家庭和事业的中坚力量。"
                core_values = "家庭责任 > 事业成就 > 稳健发展"
            elif "70 后" in user_message or "70 年" in user_message:
                age_group = "51-65 岁"
                occupation = random.choice(["高管", "公务员", "教师", "医生"])
                background_story = "1970 年代出生，经历过物质相对匮乏的童年，通过努力改变命运，现在处于事业巅峰期。"
                core_values = "传统价值 > 经验智慧 > 传承责任"
            elif "00 后" in user_message or "00 年" in user_message:
                age_group = "18-25 岁"
                occupation = random.choice(["学生", "网红", "自由职业者", "初级员工"])
                background_story = "2000 年后出生，数字原住民，成长于物质丰富和信息爆炸时代，注重个性表达和多元价值。"
                core_values = "真实自我 > 兴趣驱动 > 灵活自由"
            name = f"{country}{age_group[:2]}"  # e.g., "中国 20"
        else:
            # Extract name from user message if possible
            if "姓名：" in user_message:
                for line in user_message.split("\n"):
                    if "姓名：" in line:
                        name = line.split("姓名：")[1].strip()
                        break

            # Try to extract country and occupation from prompt
            if "中国" in user_message:
                country = "中国"
            elif "美国" in user_message:
                country = "美国"
            elif "英国" in user_message:
                country = "英国"
            elif "德国" in user_message:
                country = "德国"

            if "医生" in user_message:
                occupation = "医生"
            elif "工程师" in user_message:
                occupation = "工程师"
            elif "教师" in user_message:
                occupation = "教师"
            elif "工人" in user_message:
                occupation = "工人"
            elif "农民" in user_message:
                occupation = "农民"
            elif "学生" in user_message:
                occupation = "学生"
                age_group = "18-25 岁"

        hometown = random.choice(self.hometowns)
        education = random.choice(self.education_levels)
        relationship = random.choice(self.relationship_statuses)
        traits = random.sample(self.personality_traits, random.randint(2, 4))
        story = background_story or random.choice(self.background_stories).format(
            hometown=hometown, education=education, occupation=occupation
        )

        data = {
            "name": name,
            "country": country,
            "gender": random.choice(["男", "女"]),
            "age_group": age_group,
            "occupation": occupation,
            "economic_status": random.choice(["中产阶级", "中低收入", "高收入", "超高净值"]),
            "political_leaning": random.choice(["中立/无党派", "温和进步", "保守主义"]),
            "tech_attitude": random.choice(["中立接受", "积极拥抱", "谨慎观望"]),
            "education": education,
            "hometown": hometown if "毛泽东" not in name and "Trump" not in name else ("韶山冲" if "毛泽东" in name else "纽约"),
            "work_experience": f"{random.randint(1, 40)}年",
            "experience_level": random.choice(["初级", "中级", "高级", "专家"]),
            "job_level": random.choice(["普通员工", "主管", "经理", "总监"]),
            "professional_skills": ["专业技能 A", "专业技能 B", "沟通协调"],
            "background_story": story,
            "core_values": core_values or random.choice(self.core_values),
            "mbti": random.choice(self.mbti_types),
            "personality_traits": ",".join(traits),
            "relationship_status": relationship,
            # Additional fields for completeness
            "hidden_assumptions": random.choice(self.assumptions_pool),
            "upbringing": f"在{hometown}的环境中长大。",
            "parents_status": random.choice(["健在，退休", "健在，仍在工作"]),
            "children_status": random.choice(["无子女", "有一个孩子", "孩子已成年"]),
            "has_pets": random.choice(["没有宠物", "养了一只猫"]),
            "secret_quirks": random.choice(self.quirks),
            "potential_archetype": random.choice(self.archetypes),
            "childhood_environment": f"在{hometown}的一个社区长大。",
            "family_background": "家庭状况良好，父母重视教育。",
            "important_relationships": "有重要的朋友和家人支持。",
            "happiest_memory": "取得重要成就的时刻。",
            "saddest_memory": "经历过的挫折和失败。",
            "turning_point_memory": "人生的重要转折点。",
            "current_life": f"现在居住在{hometown}，专注于工作和生活。",
            "unfulfilled_dream": "还有一些未实现的梦想和目标。",
        }
        return json.dumps(data, ensure_ascii=False)

    def _generate_celebrity_persona(self, user_message: str) -> str:
        """Generate persona data for a celebrity."""
        # Extract celebrity name from user message
        if "马云" in user_message or "Jack Ma" in user_message:
            data = {
                "name": "马云",
                "country": "中国",
                "gender": "男",
                "age_group": "51-65 岁",
                "occupation": "企业家",
                "economic_status": "超高净值",
                "political_leaning": "中立/无党派",
                "tech_attitude": "积极拥抱",
                "education": "大学本科",
                "hometown": "杭州",
                "work_experience": "40 年",
                "experience_level": "专家",
                "job_level": "C-level",
                "professional_skills": ["企业管理", "战略规划", "电子商务", "领导力", "谈判"],
                "background_story": "1964 年出生于浙江杭州，英语教师出身。1995 年首次接触互联网后创办中国黄页，1999 年创立阿里巴巴。带领公司从 B2B 电商发展到淘宝、天猫、支付宝等庞大商业帝国，彻底改变了中国人的购物和支付方式。2019 年退休，专注于公益和教育事业。",
                "core_values": "客户第一 > 创新变革 > 社会责任",
                "mbti": "ENTJ",
                "personality_traits": "远见卓识，能说会道，坚韧不拔",
                "relationship_status": "已婚",
                "hidden_assumptions": ["让天下没有难做的生意", "相信年轻人"],
                "upbringing": "在杭州普通家庭长大",
                "parents_status": "父母是普通职工",
                "children_status": "孩子已成年",
                "has_pets": "没有宠物",
                "secret_quirks": "喜欢武侠小说，曾写过小说",
                "potential_archetype": "英雄",
                "childhood_environment": "在杭州的普通社区长大",
                "family_background": "父母是普通工人，家庭经济状况一般",
                "important_relationships": "大学时的英语老师对他影响深远",
                "happiest_memory": "阿里巴巴在纽交所上市的那天",
                "saddest_memory": "创业初期被拒绝无数次",
                "turning_point_memory": "1995 年在美国第一次接触互联网",
                "current_life": "退休后周游世界，关注教育和环保",
                "unfulfilled_dream": "希望看到小企业都能成功"
            }
        elif "毛泽东" in user_message or "毛主席" in user_message:
            data = {
                "name": "毛泽东",
                "country": "中国",
                "gender": "男",
                "age_group": "51-65 岁",
                "occupation": "革命家/政治家/军事家",
                "economic_status": "超高净值",
                "political_leaning": "进步主义",
                "tech_attitude": "积极拥抱",
                "education": "大学本科",
                "hometown": "韶山冲",
                "work_experience": "50 年",
                "experience_level": "专家",
                "job_level": "C-level",
                "professional_skills": ["军事战略", "政治领导", "组织建设", "思想理论", "群众动员"],
                "background_story": "1893 年出生于湖南湘潭韶山冲。早年投身革命，1921 年参加中共一大。领导秋收起义，建立井冈山根据地。长征途中确立领导地位，1949 年建立中华人民共和国。曾任中共中央主席、国家主席，对中国现代化进程产生深远影响。",
                "core_values": "为人民服务 > 共产主义理想 > 民族独立",
                "mbti": "ENTJ",
                "personality_traits": "雄心勃勃，意志坚定，善于战略",
                "relationship_status": "已婚",
                "hidden_assumptions": ["枪杆子里出政权", "人民创造历史"],
                "upbringing": "在韶山冲农村长大",
                "parents_status": "父母是农民，已故",
                "children_status": "有多个子女",
                "has_pets": "没有宠物",
                "secret_quirks": "酷爱读书，尤其喜欢历史",
                "potential_archetype": "英雄",
                "childhood_environment": "在韶山冲的农村环境中长大",
                "family_background": "农民家庭，家境尚可",
                "important_relationships": "杨开慧是他最重要的革命伴侣",
                "happiest_memory": "1949 年 10 月 1 日开国大典",
                "saddest_memory": "长征途中牺牲的战友",
                "turning_point_memory": "1927 年领导秋收起义",
                "current_life": "作为国家领导人日理万机",
                "unfulfilled_dream": "实现共产主义社会"
            }
        elif "马斯克" in user_message or "Musk" in user_message or "Elon" in user_message:
            data = {
                "name": "Elon Musk",
                "country": "美国",
                "gender": "男",
                "age_group": "36-50 岁",
                "occupation": "企业家/工程师",
                "economic_status": "超高净值",
                "political_leaning": "中立/无党派",
                "tech_attitude": "积极拥抱",
                "education": "大学本科",
                "hometown": "比勒陀利亚",
                "work_experience": "30 年",
                "experience_level": "专家",
                "job_level": "C-level",
                "professional_skills": ["工程设计", "产品创新", "战略规划", "领导力", "物理学"],
                "background_story": "1971 年出生于南非比勒陀利亚，后移居美国。1995 年创立 Zip2 互联网地图服务，1999 年创立 PayPal 在线支付。2002 年创立 SpaceX 致力于太空探索，2004 年投资 Tesla 推动电动汽车革命。同时还创立了 Neuralink 脑机接口和 The Boring Company 隧道挖掘公司。",
                "core_values": "技术创新 > 人类多行星物种 > 可持续发展",
                "mbti": "INTJ",
                "personality_traits": "远见卓识，工作狂，直言不讳",
                "relationship_status": "离异",
                "hidden_assumptions": ["第一性原理思考", "失败是进步的阶梯"],
                "upbringing": "在南非种族隔离时代长大，父亲是工程师",
                "parents_status": "父亲健在，母亲是模特",
                "children_status": "有多个子女",
                "has_pets": "没有宠物",
                "secret_quirks": "是钢铁侠电影粉丝，喜欢科幻小说",
                "potential_archetype": "魔法师",
                "childhood_environment": "在南非白人社区长大，经常泡在图书馆",
                "family_background": "父亲是机电工程师，母亲是模特兼营养师",
                "important_relationships": "第一任妻子 Justine Wilson，弟弟 Kimbal Musk 也是企业家",
                "happiest_memory": "SpaceX 猎鹰火箭首次成功回收",
                "saddest_memory": "2008 年 Tesla 和 SpaceX 同时濒临破产",
                "turning_point_memory": "1995 年决定从斯坦福退学创立 Zip2",
                "current_life": "忙碌于管理多家科技公司，同时推进火星殖民计划",
                "unfulfilled_dream": "在火星建立人类殖民地"
            }
        elif "特朗普" in user_message or "Trump" in user_message or "Donald" in user_message:
            data = {
                "name": "Donald Trump",
                "country": "美国",
                "gender": "男",
                "age_group": "51-65 岁",
                "occupation": "商人/政治家",
                "economic_status": "超高净值",
                "political_leaning": "保守主义",
                "tech_attitude": "谨慎观望",
                "education": "大学本科",
                "hometown": "纽约",
                "work_experience": "45 年",
                "experience_level": "专家",
                "job_level": "C-level",
                "professional_skills": ["房地产开发", "品牌营销", "谈判", "媒体运营", "政治动员"],
                "background_story": "1946 年出生于纽约富商家庭，父亲是房地产商。毕业于宾夕法尼亚大学沃顿商学院，后继承家族房地产生意并扩展到娱乐业，主持真人秀节目《飞黄腾达》。2016 年当选美国第 45 任总统，2020 年连任失败。",
                "core_values": "美国优先 > 商业成功 > 个人品牌",
                "mbti": "ESTJ",
                "personality_traits": "自信，善于营销，目标导向",
                "relationship_status": "已婚",
                "hidden_assumptions": ["赢家通吃", "品牌就是一切"],
                "upbringing": "在纽约富人区长大",
                "parents_status": "父亲已故，是成功的房地产商",
                "children_status": "有 5 个子女",
                "has_pets": "没有宠物",
                "secret_quirks": "喜欢喝健怡可乐，每天喝 12 罐",
                "potential_archetype": "统治者",
                "childhood_environment": "在纽约皇后区的富人社区长大",
                "family_background": "父亲是成功的房地产开发商，家庭经济富裕",
                "important_relationships": "第一任妻子 Ivana Trump，儿子 Barron Trump",
                "happiest_memory": "2016 年当选美国总统",
                "saddest_memory": "2020 年连任失败",
                "turning_point_memory": "1994 年决定进入赌场行业",
                "current_life": "退休后继续经营酒店和高尔夫球场",
                "unfulfilled_dream": "建立一个持久的商业帝国"
            }
        else:
            # Generic celebrity
            data = {
                "name": "名人",
                "country": "中国",
                "gender": "男",
                "age_group": "36-50 岁",
                "occupation": "专业人士",
                "economic_status": "高收入",
                "political_leaning": "中立/无党派",
                "tech_attitude": "中立接受",
                "education": "硕士研究生",
                "hometown": "北京",
                "work_experience": "25 年",
                "experience_level": "专家",
                "job_level": "总监",
                "professional_skills": ["专业技能", "领导力", "沟通"],
                "background_story": "在其领域取得卓越成就的名人。通过多年努力和才华获得社会认可。",
                "core_values": "追求卓越 > 社会责任 > 个人成长",
                "mbti": "ENTJ",
                "personality_traits": "自信，有魅力，目标导向",
                "relationship_status": "已婚",
                "hidden_assumptions": ["努力终有回报", "领导力是天生的"],
                "upbringing": "在城市长大",
                "parents_status": "父母已退休",
                "children_status": "有子女",
                "has_pets": "没有宠物",
                "secret_quirks": "喜欢收集艺术品",
                "potential_archetype": "英雄",
                "childhood_environment": "在城市的良好环境中长大",
                "family_background": "中产阶级家庭",
                "important_relationships": "有重要的导师和合作伙伴",
                "happiest_memory": "获得重要奖项的时刻",
                "saddest_memory": "职业生涯中的挫折",
                "turning_point_memory": "决定投身当前领域的时刻",
                "current_life": "忙碌于事业和社会活动",
                "unfulfilled_dream": "还有未实现的职业目标"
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

        # Check for celebrity check request (encyclopedia assistant)
        if "百科全书助手" in system_prompt and ("是否" in user_message or "名人" in user_message):
            # This is a celebrity check request
            if "马云" in user_message or "Jack Ma" in user_message:
                return '{"is_celebrity": true, "name": "马云", "single_match": {"name": "马云", "country": "中国", "occupation": "企业家", "birth_era": "1964 年出生", "key_achievements": "阿里巴巴创始人，中国电商先驱", "background_story": "1964 年出生于浙江杭州，英语教师出身。1999 年创立阿里巴巴，带领公司从 B2B 电商发展到淘宝、天猫、支付宝等庞大商业帝国。2019 年退休，专注于公益和教育事业。"}}'
            elif "毛泽东" in user_message or "毛主席" in user_message:
                return '{"is_celebrity": true, "name": "毛泽东", "single_match": {"name": "毛泽东", "country": "中国", "occupation": "革命家/政治家/军事家", "birth_era": "1893-1976", "key_achievements": "中华人民共和国主要缔造者", "background_story": "1893 年出生于湖南湘潭韶山冲。早年投身革命，领导中国共产党建立新中国。曾任中共中央主席、国家主席，对中国现代化进程产生深远影响。"}}'
            elif "特朗普" in user_message or "Trump" in user_message:
                return '{"is_celebrity": true, "name": "Donald Trump", "single_match": {"name": "Donald Trump", "country": "美国", "occupation": "商人/政治家", "birth_era": "1946 年出生", "key_achievements": "美国第 45 任总统，商业大亨", "background_story": "1946 年出生于纽约，房地产商出身。曾主持真人秀《飞黄腾达》，2016 年当选美国总统，2020 年连任失败。"}}'
            elif "马斯克" in user_message or "Musk" in user_message:
                return '{"is_celebrity": true, "name": "Elon Musk", "single_match": {"name": "Elon Musk", "country": "美国", "occupation": "企业家/工程师", "birth_era": "1971 年出生", "key_achievements": "Tesla、SpaceX 创始人", "background_story": "1971 年出生于南非，后移居美国。创立 PayPal、Tesla、SpaceX 等企业，致力于电动汽车和太空探索。"}}'
            else:
                # Not a known celebrity - return as group description
                return '{"is_celebrity": false, "description": "普通描述"}'

        # Handle celebrity persona generation (biographer/historian mode) - CHECK FIRST
        # This must come BEFORE generic persona generation
        if "传记作家" in system_prompt or "历史学家" in system_prompt:
            return self._generate_celebrity_persona(user_message)

        # Check for known celebrities in user message (fallback detection)
        celebrity_keywords = ["马云", "Jack Ma", "毛泽东", "毛主席", "特朗普", "Trump", "Donald", "马斯克", "Musk", "习近平", "拜登", "Biden"]
        if any(keyword in user_message for keyword in celebrity_keywords):
            return self._generate_celebrity_persona(user_message)

        # If this looks like a persona enrichment request, return diverse JSON
        if "请为以下角色生成详细内容" in user_message or "background_story" in system_prompt:
            return self._generate_persona_json(user_message)

        # Handle group/person description
        if "人物档案生成器" in system_prompt:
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
