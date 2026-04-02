# Dreams & Disruptions 模拟器 — 设计文档

**日期**：2026-04-02
**状态**：已确认

---

## 1. 项目目标

构建一个可配置的 Python 工具，完整模拟桌游《Dreams & Disruptions》的游戏流程。

**核心功能**：
1. 搜集并解析游戏规则和卡牌数据
2. 构建人设特征矩阵，随机生成100个人设存入数据库
3. 随机抽取8个人设参与游戏
4. 严格按照递进式卡牌机制进行多轮模拟
5. 输出 Markdown 报告 + JSON 结构化数据

---

## 2. 整体架构

```
dreams_n_disruptions/
├── config.yaml                  # 主配置文件
├── run.py                       # 入口脚本
│
├── data/
│   ├── game_rules.md            # 搜集的游戏规则文档
│   ├── cards.json               # 卡牌数据（按类型分类）
│   └── personas.db              # SQLite：100个人设数据库
│
├── src/
│   ├── scraper.py               # 模块1：搜集并解析游戏规则和卡牌
│   ├── persona_generator.py     # 模块2-3：特征矩阵 → 生成人设 → 存库
│   ├── game_engine.py           # 模块4-5：抽取人设、主持游戏流程
│   ├── player_agent.py          # 玩家 AI 实例
│   ├── facilitator_agent.py     # 主持人 AI 实例
│   └── reporter.py              # 模块6：生成报告
│
├── output/
│   ├── game_YYYYMMDD_HHMMSS.md  # 可读报告
│   └── game_YYYYMMDD_HHMMSS.json # 结构化数据
│
└── docs/
    └── plans/
        └── 2026-04-02-dreams-disruptions-design.md
```

---

## 3. 技术栈

| 组件 | 技术 |
|------|------|
| 语言 | Python 3.11+ |
| AI 模型 | Gemini 2.0 Flash（via Vertex AI） |
| AI SDK | `google-cloud-aiplatform` |
| 数据库 | SQLite（`sqlite3` 标准库） |
| Web 搜集 | `requests` + `beautifulsoup4` |
| 配置 | `pyyaml` |
| 数据验证 | `pydantic` |

---

## 4. 人设特征矩阵

### 10个维度

| 维度 | 选项 |
|------|------|
| 国家/地区 | 中国、美国、印度、德国、巴西、尼日利亚、日本、印度尼西亚、英国、法国 |
| 城市规模 | 超大城市（1000万+）、大城市（100-1000万）、中等城市（10-100万）、小镇/农村 |
| 年龄段 | 18-25岁、26-35岁、36-50岁、51-65岁、65岁以上 |
| 性别 | 男性、女性、非二元 |
| 教育水平 | 初中及以下、高中/职高、大学本科、硕士及以上 |
| 职业领域 | 科技/工程、农业/制造、教育/研究、医疗/社会服务、艺术/创意、商业/金融、政府/军事、无业/退休 |
| 经济状况 | 贫困线以下、中低收入、中产阶级、高收入 |
| 家庭结构 | 单身、已婚/同居无子、有子女家庭、单亲家庭、多代同堂 |
| 政治倾向 | 保守主义、温和保守、中立/无党派、温和进步、进步主义 |
| 对技术的态度 | 强烈排斥、谨慎观望、中立接受、积极拥抱、技术乐观主义 |

### 人设数据库字段

```python
@dataclass
class Persona:
    id: int
    name: str                   # AI 生成的名字
    country: str
    city_size: str
    age_group: str
    gender: str
    education: str
    occupation: str
    economic_status: str
    family_structure: str
    political_leaning: str
    tech_attitude: str
    background_story: str       # AI 生成的100字背景故事
    core_values: str            # AI 生成的3个核心价值观
```

**多样性保障**：从100个人设中抽取8人时，确保不同国家/地区、不同年龄段、不同政治倾向各有代表。

---

## 5. 卡牌系统

### 卡牌类型

#### 全局场景卡（Global Cards）
- 作用：影响所有玩家，构建共同世界背景
- 示例类别：
  - **时间卡**：2035年 / 2050年 / 2100年
  - **世界基调卡**：科技乌托邦 / 气候灾难 / 政治动荡 / 新平衡时代
  - **重大事件卡**：AGI出现 / 生物技术革命 / 全球能源转型 / 新冠级别的新疫情

#### 个人命运卡（Personal Cards）
- 作用：只影响抽到该卡的玩家，塑造个人处境
- 示例类别：
  - **职业变化卡**：你的工作被AI取代 / 你成为了稀缺技能持有者
  - **身份转变卡**：你移民至另一国 / 你成为了照顾者
  - **个人遭遇卡**：你的孩子加入了某运动 / 你经历了重大疾病

### 卡牌数据结构

```json
{
  "global_cards": [
    {
      "id": "G001",
      "type": "time",
      "title": "2045年",
      "description": "距今20年后，AI已渗透日常生活的每个角落...",
      "prompt_supplement": "在这个2045年的世界里，..."
    }
  ],
  "personal_cards": [
    {
      "id": "P001",
      "type": "career",
      "title": "你的工作被AI完全取代",
      "description": "你所在的领域已实现全面自动化...",
      "prompt_supplement": "你目前处于失业状态，正在寻找新的意义..."
    }
  ]
}
```

---

## 6. 游戏流程引擎

### 轮次结构

每轮游戏分为两个阶段：

```
抽卡阶段：
  - 若本轮为全局卡轮 → 主持人翻开一张全局场景卡，所有人共同面对
  - 若本轮为个人卡轮 → 每位玩家各自抽一张个人命运卡

发言阶段（顺序执行）：
  对每位玩家（按顺序1→8）：
    输入上下文 = {
      "persona": 玩家完整人设,
      "global_cards": 截至本轮所有全局场景卡（累积）,
      "personal_cards": 该玩家截至本轮所有个人命运卡（累积）,
      "previous_speeches": 本轮已发言的玩家的发言内容
    }
    → 调用 Gemini 2.0 Flash 生成发言（200-400字）

集体讨论阶段：
  主持人Agent 看到本轮所有发言
  → 生成：共识点、分歧点、引导下一轮的过渡语

```

### 轮次安排（默认）

| 轮次 | 卡牌类型 | 说明 |
|------|----------|------|
| 第1轮 | 全局卡（时间） | 设定时间背景 |
| 第2轮 | 全局卡（世界基调） | 设定世界氛围 |
| 第3轮 | 个人命运卡 | 每人获得个人处境 |
| 第4轮 | 全局卡（重大事件） | 结合个人处境回应事件 |
| 第5轮（可选） | 个人命运卡 | 进一步个人变化 |
| 最终 | — | 主持人综合总结 |

> 轮次安排可通过 `config.yaml` 配置

---

## 7. AI 实例设计

### 玩家 Agent（PlayerAgent）

```python
class PlayerAgent:
    def __init__(self, persona: Persona):
        self.persona = persona
        self.global_cards: list[Card] = []
        self.personal_cards: list[Card] = []

    def speak(self, round_num: int, previous_speeches: list[Speech]) -> str:
        system_prompt = self._build_system_prompt()
        user_message = self._build_user_message(round_num, previous_speeches)
        return gemini_client.generate(system_prompt, user_message)

    def _build_system_prompt(self) -> str:
        return f"""你扮演 {self.persona.name}，{self.persona.background_story}
        你的核心价值观是：{self.persona.core_values}
        请始终从这个人物的真实视角发言，保持角色一致性。"""

    def _build_user_message(self, ...) -> str:
        # 包含全局场景卡 + 个人命运卡 + 前面玩家发言
```

### 主持人 Agent（FacilitatorAgent）

- 负责：开场介绍、每轮讨论总结、引导下一轮、最终总结
- System prompt：中立的专业主持人，不发表个人立场，专注于提炼共识与分歧

---

## 8. 配置文件（config.yaml）

```yaml
game:
  topic: "AI对未来工作的影响"    # 游戏核心议题（可留空自动生成）
  players_count: 8               # 每局参与玩家数
  rounds:                        # 轮次安排
    - type: global               # 全局卡轮
    - type: global
    - type: personal             # 个人卡轮
    - type: global
    - type: personal
  language: "zh"                 # 游戏语言

personas:
  database: "./data/personas.db"
  total: 100                     # 数据库人设总数
  diversity_check: true          # 抽取时确保多样性

cards:
  database: "./data/cards.json"

ai:
  provider: "vertexai"
  model: "gemini-2.0-flash"
  project_id: ""                 # GCP Project ID
  location: "us-central1"
  player_max_tokens: 500
  facilitator_max_tokens: 1000
  temperature: 0.8

output:
  path: "./output"
  formats:
    - markdown
    - json
```

---

## 9. 输出格式

### Markdown 报告结构

```markdown
# Dreams & Disruptions 模拟报告
**日期**：YYYY-MM-DD | **议题**：xxx | **轮数**：5

## 参与玩家档案
### 玩家1：[姓名]（[国家], [年龄段], [职业]）
> [背景故事简介]

...（8位玩家）

## 游戏流程

### 第1轮：[卡牌名称]
**卡牌**：[全局卡] 2045年 — [描述]

**玩家发言**：
#### [玩家1]
> [发言内容]
#### [玩家2]
> ...

**主持人总结**：
> [共识点] / [分歧点] / [引导语]

---

### 第2轮...

## 最终总结
> [主持人综合总结]

## 关键洞察
- [要点1]
- [要点2]
```

### JSON 结构化输出

```json
{
  "game_id": "uuid",
  "date": "2026-04-02",
  "topic": "AI对未来工作的影响",
  "players": [...],
  "rounds": [
    {
      "round_num": 1,
      "card": {...},
      "speeches": [
        {"player_id": 1, "content": "..."}
      ],
      "facilitator_summary": "..."
    }
  ],
  "final_summary": "...",
  "metadata": {
    "total_tokens_used": 0,
    "duration_seconds": 0
  }
}
```

---

## 10. 执行流程

```bash
# 步骤1：初始化（首次运行）
python run.py --init
# → 搜集游戏规则和卡牌数据（scraper.py）
# → 生成100个人设并存入数据库（persona_generator.py）

# 步骤2：运行游戏
python run.py --play
# → 读取 config.yaml
# → 随机抽取8个人设（diversity check）
# → 执行游戏流程
# → 生成报告到 output/

# 步骤3：查看结果
# output/game_YYYYMMDD_HHMMSS.md
# output/game_YYYYMMDD_HHMMSS.json
```

---

## 11. 错误处理

| 场景 | 处理方式 |
|------|----------|
| Vertex AI API 失败 | 重试3次，指数退避 |
| 玩家发言为空 | 使用该玩家的默认立场语句 |
| 卡牌数据库为空 | 启动时校验，提示重新运行 `--init` |
| 人设不足8个 | 启动时校验，提示重新生成 |

---

## 12. 开发顺序

1. `scraper.py` — 搜集并结构化卡牌数据
2. `persona_generator.py` — 生成人设数据库
3. `player_agent.py` + `facilitator_agent.py` — AI 实例
4. `game_engine.py` — 游戏主循环
5. `reporter.py` — 输出生成
6. `run.py` + `config.yaml` — 入口和配置
7. 端到端测试一局游戏
