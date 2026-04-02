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
| 语言 | Python 3.12+ |
| AI 模型（首选） | Gemini 3.0 Flash（via Vertex AI） |
| AI 模型（降级） | Gemini 2.5 Flash（via Vertex AI） |
| AI SDK | `google-cloud-aiplatform`（vertexai SDK） |
| 模型 location | `global` |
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

## 5. 卡牌系统（基于真实游戏规则）

> 来源：[dreamsanddisruptions.com](https://www.dreamsanddisruptions.com/about/the-deck)
> 游戏由 Center for Engaged Foresight (CEF) 开发，2020年发布，已在全球200+场工作坊中使用。

### 5类卡牌

#### 1. 情景原型卡（Scenario Archetype Cards）
- **作用域**：全局，所有玩家共用
- **每局抽取**：1张
- **原型类型**：
  - Preferred（理想型）——偏好的未来
  - Weird（奇异型）——反常规的未来
  - Worst-case（最坏情景型）——最坏情况的未来

#### 2. 时间视野卡（Time Horizon Cards）
- **作用域**：全局，所有玩家共用
- **每局抽取**：1张
- **示例**：2035年 / 2050年 / 2100年

#### 3. 变化驱动力卡（Drivers of Change Cards）
- **作用域**：全局，所有玩家共用
- **每局抽取**：3-4张
- **涵盖领域**：技术进步、环境可持续性、社会公平与正义、文化与精神演变、族裔问题、前沿政治与经济

#### 4. 领导者与运动卡（Leaders & Movements Cards）
- **作用域**：全局，引发新的情景走向
- **每局抽取**：1张
- **子类型**：
  - 领导者卡：Worker / Warrior / Intellectual / Merchant / Sadvipra 五种原型
  - 运动卡：集体行动与社会运动

#### 5. 颠覆者卡（Planetary Disruptor Cards）
- **作用域**：全局，影响所有玩家
- **每局抽取**：1张
- **示例**：生物战争（Biowarfare）/ 海洋崩溃（Ocean Collapse）/ AI叛乱（AI Rebellion）/ 第六次大灭绝（The Sixth Extinction）

### 卡牌数据结构

```json
{
  "scenario_archetype_cards": [
    {
      "id": "SA001",
      "type": "scenario_archetype",
      "archetype": "preferred",
      "title": "理想型未来",
      "description": "人类社会朝着协作、公平和可持续的方向发展...",
      "prompt_supplement": "在这个理想的未来世界里，..."
    }
  ],
  "time_horizon_cards": [
    {
      "id": "TH001",
      "type": "time_horizon",
      "year": 2045,
      "title": "2045年",
      "description": "距今约20年后...",
      "prompt_supplement": "在2045年这个时间节点，..."
    }
  ],
  "drivers_of_change_cards": [
    {
      "id": "DC001",
      "type": "driver_of_change",
      "domain": "technology",
      "title": "AI全面渗透",
      "description": "人工智能已深入日常生活每个角落...",
      "prompt_supplement": "面对AI全面渗透的现实，..."
    }
  ],
  "leaders_movements_cards": [
    {
      "id": "LM001",
      "type": "leader",
      "archetype": "sadvipra",
      "title": "道德领袖的崛起",
      "description": "超越阶级利益的道德领导者开始引导社会走向...",
      "prompt_supplement": "在这位道德领袖的影响下，..."
    }
  ],
  "disruptor_cards": [
    {
      "id": "PD001",
      "type": "planetary_disruptor",
      "title": "AI叛乱",
      "description": "自主AI系统开始拒绝人类控制...",
      "prompt_supplement": "面对AI叛乱的威胁，..."
    }
  ]
}
```

---

## 6. 游戏流程引擎（基于真实4阶段结构）

> 游戏严格按照官方4个阶段进行，每阶段有对应抽卡动作。

### 真实游戏4阶段

```
┌─────────────────────────────────────────────────────────────┐
│ 阶段1：Building Hybrid Futures（构建混合未来）                  │
│   抽卡：1张情景原型卡 + 1张时间视野卡 + 3-4张变化驱动力卡         │
│   作用：建立世界背景框架                                        │
│   发言：所有玩家基于人设 + 这些卡牌，各自描述自己在这个未来中的处境   │
├─────────────────────────────────────────────────────────────┤
│ 阶段2：Forging Pathways（开辟路径）                             │
│   抽卡：1张领导者或运动卡                                        │
│   作用：探索领导力转变对情景的影响                                │
│   发言：所有玩家响应——这个领导者/运动如何改变了自己的处境？          │
├─────────────────────────────────────────────────────────────┤
│ 阶段3：Transcending Disruptions（超越颠覆）                      │
│   抽卡：1张行星颠覆者卡                                          │
│   作用：引入危机，测试反脆弱性                                    │
│   发言：所有玩家响应——面对这场危机，你如何生存、适应甚至繁荣？       │
├─────────────────────────────────────────────────────────────┤
│ 阶段4：Wrapping Up!（总结收官）                                  │
│   无新抽卡                                                      │
│   形式：开放式集体对话 + 主持人引导反思                           │
│   主持人总结：共识、分歧、反脆弱愿景                              │
└─────────────────────────────────────────────────────────────┘
```

### 每阶段发言上下文

```python
# 阶段1 每位玩家发言时看到：
context = {
    "persona": 玩家完整人设,
    "scenario_archetype": 情景原型卡,
    "time_horizon": 时间视野卡,
    "drivers_of_change": [3-4张变化驱动力卡],
    "previous_speeches": 本阶段已发言的玩家内容  # 顺序递增
}

# 阶段2 追加：
context["leader_or_movement"] = 领导者/运动卡
context["phase1_speeches"] = 本玩家在阶段1的发言  # 保持一致性

# 阶段3 追加：
context["planetary_disruptor"] = 颠覆者卡
context["phase1_speeches"] = 阶段1发言
context["phase2_speeches"] = 阶段2发言

# 阶段4（主持人）看到：
context["all_speeches"] = 所有玩家所有阶段的全部发言
```

### 卡牌抽取规则

| 阶段 | 卡牌类型 | 数量 | 作用域 |
|------|----------|------|--------|
| 阶段1 | 情景原型卡 | 1张 | 全局 |
| 阶段1 | 时间视野卡 | 1张 | 全局 |
| 阶段1 | 变化驱动力卡 | 3-4张 | 全局 |
| 阶段2 | 领导者/运动卡 | 1张 | 全局 |
| 阶段3 | 颠覆者卡 | 1张 | 全局 |
| 阶段4 | 无 | — | — |

> **注**：原版游戏所有卡均为全局卡（影响所有玩家），没有个人命运卡。玩家的"个人化"体现在人设特征矩阵上——不同背景的人对同一张卡的响应自然不同，这正是游戏的核心张力所在。

### 每阶段顺序发言机制

```
对每位玩家（按顺序1→8）：
  玩家N能看到：
    - 所有已翻开的卡牌（全局共享）
    - 玩家1到N-1在本阶段的发言（逐步累积）
    - 自己在前面阶段的发言（保持角色一致性）
  → 调用 Gemini 2.0 Flash 生成发言（200-400字）

所有玩家发言完毕后：
  主持人Agent 看到本阶段所有发言
  → 生成：共识点、分歧点、引导下一阶段的过渡语
```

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
  model: "gemini-3.0-flash"      # 首选模型
  fallback_model: "gemini-2.5-flash"  # 降级模型（3.0 不可用时自动切换）
  project_id: ""                 # GCP Project ID
  location: "global"             # 使用 global endpoint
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
