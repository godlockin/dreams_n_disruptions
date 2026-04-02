# Dreams & Disruptions 模拟器 — 设计文档 v2

**日期**：2026-04-02
**状态**：专家组评审通过

> 评审团队：产品经理 ×1、架构师 ×1、资深研发 ×1
> 评审意见：整体可行，需调整模块职责、增强错误处理、优化用户体验

---

## 1. 项目目标（v2 修订）

构建一个可配置的 Python 工具，完整模拟桌游《Dreams & Disruptions》的 4 阶段游戏流程。

**核心功能**：
1. ✅ 静态卡牌数据（5 类卡牌，硬编码）
2. ✅ 人设生成（10 维度矩阵 → 100 人 → SQLite）
3. ✅ 多样性抽取（8 人，确保国家/年龄/职业分布）
4. ✅ 4 阶段游戏引擎（状态机实现）
5. ✅ 输出 Markdown 报告 + JSON 结构化数据
6. 🔧 新增：启动时环境验证
7. 🔧 新增：AI 调用重试与降级

**明确不做（YAGNI）**：
- ❌ 网页爬取卡牌（规则固定，硬编码更可靠）
- ❌ 个人命运卡（真实游戏所有卡都是全局卡）
- ❌ 多人联机支持（单机单进程足够）

---

## 2. 整体架构（v2 修订）

```
dreams_n_disruptions/
├── pyproject.toml               # uv 管理，锁定依赖
├── config.yaml                  # 主配置文件
├── run.py                       # 入口脚本
├── gcp-auth.json                # GCP 服务账号密钥（.gitignore 排除）
├── .env                         # 环境变量（排除）
│
├── data/
│   ├── rules/                   # 官方规则文档（已下载）
│   ├── cards.json               # 卡牌数据（硬编码）
│   └── personas.db              # SQLite：100 个人设
│
├── src/
│   ├── __init__.py
│   ├── config.py                # 配置加载 + 环境验证
│   ├── card.py                  # 卡牌数据类 + Deck 抽取逻辑
│   ├── persona.py               # 人设数据类
│   ├── persona_factory.py       # 人设生成（调用 AI）
│   ├── persona_repository.py    # SQLite CRUD
│   ├── ai_provider.py           # AI Provider 抽象层
│   │   ├── vertex_ai.py         # Vertex AI 实现（gemini-3.0-flash）
│   │   └── mock_ai.py           # Mock 实现（测试用）
│   ├── player_agent.py          # 玩家 AI 实例
│   ├── facilitator_agent.py     # 主持人 AI 实例
│   ├── game_engine.py           # 4 阶段状态机
│   └── reporter.py              # Markdown + JSON 输出
│
├── tests/
│   ├── test_config.py
│   ├── test_card.py
│   ├── test_persona_*.py
│   ├── test_ai_provider.py      # 新增：AI 错误处理测试
│   ├── test_game_engine.py      # 新增：状态流转测试
│   └── test_e2e_mock.py         # 新增：Mock AI 端到端测试
│
├── docs/
│   ├── rules/                   # 官方规则（已下载）
│   ├── plans/
│   │   ├── 2026-04-02-design.md
│   │   └── 2026-04-02-plan.md
│   └── GCP_SETUP.md             # 新增：GCP 配置指南
│
└── output/
    └── game_YYYYMMDD_HHMMSS.{md,json}
```

### 模块职责边界（评审后明确）

| 模块 | 职责 | 不职责 |
|------|------|--------|
| `card.py` | 卡牌数据类、Deck 抽取规则 | 不包含卡牌生成逻辑 |
| `persona_factory.py` | 调用 AI 生成人设细节 | 不负责数据库存储 |
| `persona_repository.py` | SQLite CRUD、多样性查询 | 不负责生成逻辑 |
| `ai_provider.py` | 抽象接口、重试、降级 | 不包含业务逻辑 |
| `game_engine.py` | 4 阶段状态流转、发言顺序 | 不负责 Prompt 构建 |
| `player_agent.py` | 构建玩家 Prompt、调用 AI | 不负责游戏状态 |

---

## 3. 技术栈（v2 修订）

| 组件 | 技术 | 说明 |
|------|------|------|
| 包管理 | **uv** | 快速、可靠的依赖锁定 |
| 语言 | Python 3.12+ | 目标用户环境较新 |
| AI 模型 | **Gemini 3.0 Flash** | Vertex AI `global` endpoint |
| AI 降级 | Gemini 2.5 Flash | 3.0 不可用时自动切换 |
| AI SDK | `google-cloud-aiplatform>=1.50.0,<2.0.0` | 锁定主版本 |
| AI 抽象 | 自研 `AIProvider` 接口 | 便于未来扩展 |
| 数据库 | SQLite（`sqlite3` 标准库） | 单机足够 |
| 配置 | `pyyaml` + `pydantic` | 类型安全验证 |
| 测试 | `pytest` + `pytest-asyncio` | 单元测试 + e2e |

### GCP 认证配置

```bash
# 环境变量
export GOOGLE_APPLICATION_CREDENTIALS=/Users/chenchen/working/sourcecode/games/dreams_n_disruptions/gcp-auth.json
export GCP_PROJECT_ID=your-project-id

# Vertex AI 初始化
from vertexai.generative_models import GenerativeModel
model = GenerativeModel("gemini-3.0-flash", location="global")
```

---

## 4. 人设特征矩阵（v2 修订）

### 6 个核心维度（精简自 10 个）

> 评审意见：部分维度相关性弱，精简至核心 6 个

| 维度 | 选项 |
|------|------|
| **国家/地区** | 中国、美国、印度、德国、巴西、尼日利亚、日本、印度尼西亚、英国、法国 |
| **年龄段** | 18-25 岁、26-35 岁、36-50 岁、51-65 岁、65 岁以上 |
| **职业领域** | 科技/工程、农业/制造、教育/研究、医疗/社会服务、艺术/创意、商业/金融、政府/军事、无业/退休 |
| **经济状况** | 贫困线以下、中低收入、中产阶级、高收入 |
| **政治倾向** | 保守主义、温和保守、中立/无党派、温和进步、进步主义 |
| **对技术态度** | 强烈排斥、谨慎观望、中立接受、积极拥抱、技术乐观主义 |

### 人设数据字段（新增）

```python
@dataclass
class Persona:
    id: int
    name: str
    country: str
    age_group: str
    occupation: str
    economic_status: str
    political_leaning: str
    tech_attitude: str

    # AI 生成内容
    background_story: str           # 100 字背景故事
    core_values: str                # 3 个核心价值观

    # 新增（产品评审要求）
    hidden_assumptions: list[str]   # 1-2 条隐性假设（例如："技术总是进步的"）
    arc_trigger: str | None         # 什么人设事件会触发转变
    transformation: str | None      # 经历颠覆后的转变
```

---

## 5. 卡牌系统（v2 修订）

### 5 类卡牌 + 数据结构

```python
# src/card.py
from enum import Enum

class CardType(Enum):
    SCENARIO_ARCHETYPE = "scenario_archetype"
    TIME_HORIZON = "time_horizon"
    DRIVER_OF_CHANGE = "driver_of_change"
    LEADER_MOVEMENT = "leader_movement"
    PLANETARY_DISRUPTOR = "planetary_disruptor"

@dataclass
class Card:
    id: str
    type: CardType
    title: str
    description: str
    prompt_supplement: str
    metadata: dict  # 扩展字段
```

### 卡牌数量要求

| 类型 | 最小数量 | 每局抽取 |
|------|----------|----------|
| 情景原型卡 | 3 | 1 |
| 时间视野卡 | 3 | 1 |
| 变化驱动力卡 | 10 | 3-4 |
| 领导者/运动卡 | 6 | 1 |
| 颠覆者卡 | 6 | 1 |

---

## 6. 游戏流程引擎（v2 修订）

### 4 阶段状态机

```python
# src/game_engine.py
from enum import Enum

class Phase(Enum):
    BUILDING_HYBRID_FUTURES = 1      # 阶段 1
    FORGING_PATHWAYS = 2             # 阶段 2
    TRANSCENDING_DISRUPTIONS = 3     # 阶段 3
    WRAPPING_UP = 4                  # 阶段 4

@dataclass
class GameState:
    phase: Phase
    drawn_cards: dict[CardType, Card | list[Card]]
    speeches: dict[Phase, list[str]]  # 每阶段的发言列表
    current_player_index: int = 0

class GameEngine:
    def __init__(self, personas: list[Persona], deck: Deck, ai_provider: AIProvider):
        self.state = GameState(phase=Phase.BUILDING_HYBRID_FUTURES)
        self.deck = deck
        self.ai_provider = ai_provider
        self.player_agents = [PlayerAgent(p, ai_provider) for p in personas]
        self.facilitator = FacilitatorAgent(ai_provider)

    def run(self) -> dict:
        """执行完整游戏流程"""
        result = {"intro": self._intro(), "rounds": []}

        for phase in Phase:
            phase_result = self._run_phase(phase)
            result["rounds"].append(phase_result)

        result["final_summary"] = self.facilitator.final_summary(result["rounds"])
        return result
```

### 每阶段详细流程

```
阶段 1：BUILDING_HYBRID_FUTURES
  1. 抽卡：1 情景原型 + 1 时间视野 + 3-4 变化驱动力
  2. 更新所有玩家的 global_cards
  3. 玩家顺序发言（1→8）：看到卡牌 + 前面玩家发言
  4. 主持人总结

阶段 2：FORGING_PATHWAYS
  1. 抽卡：1 领导者/运动卡
  2. 玩家顺序发言：回应领导者/运动如何影响自己的处境
  3. 主持人总结

阶段 3：TRANSCENDING_DISRUPTIONS
  1. 抽卡：1 颠覆者卡
  2. 玩家顺序发言：面对危机如何生存/适应/繁荣
  3. 主持人总结

阶段 4：WRAPPING_UP
  1. 无抽卡
  2. 主持人综合总结所有阶段
```

### 新增：回应轮机制（产品评审要求）

```python
# 每阶段发言后，可选的回应轮
def _run_response_round(self, phase: Phase) -> list[str]:
    """回应轮：玩家可以选择回应前面的某个发言"""
    responses = []
    for i, agent in enumerate(self.player_agents[1:], 1):  # 从玩家 2 开始
        if random.random() < 0.3:  # 30% 概率触发回应
            response = agent.respond_to(self.state.speeches[phase][:i])
            if response:
                responses.append(response)
    return responses
```

---

## 7. AI Provider 设计（新增）

### 抽象接口

```python
# src/ai_provider.py
from abc import ABC, abstractmethod

class AIProvider(ABC):
    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """生成文本回复"""
        pass

    @abstractmethod
    def generate_persona_details(self, persona: Persona) -> tuple[str, str]:
        """生成背景故事和核心价值观"""
        pass
```

### Vertex AI 实现（带重试和降级）

```python
# src/ai_provider/vertex_ai.py
import os
import time
from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable
from vertexai.generative_models import GenerativeModel, GenerationConfig

class VertexAIProvider(AIProvider):
    def __init__(
        self,
        project_id: str,
        model: str = "gemini-3.0-flash",
        fallback_model: str = "gemini-2.5-flash",
        location: str = "global",
        max_retries: int = 3,
    ):
        self.project_id = project_id
        self.location = location
        self.model_name = model
        self.fallback_model_name = fallback_model
        self.max_retries = max_retries
        self._model: GenerativeModel | None = None

        os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
        os.environ["GOOGLE_CLOUD_LOCATION"] = location

    @property
    def model(self) -> GenerativeModel:
        if self._model is None:
            self._model = self._create_model(self.model_name)
        return self._model

    def _create_model(self, model_name: str) -> GenerativeModel:
        try:
            return GenerativeModel(model_name, location=self.location)
        except Exception as e:
            print(f"模型 {model_name} 不可用，降级到 {self.fallback_model_name}: {e}")
            return GenerativeModel(self.fallback_model_name, location=self.location)

    def generate(self, ...) -> str:
        for attempt in range(self.max_retries):
            try:
                response = self.model.generate_content(
                    [self._build_prompt(system_prompt, user_message)],
                    generation_config=GenerationConfig(
                        max_output_tokens=max_tokens,
                        temperature=temperature,
                    ),
                )
                return response.text.strip()
            except ResourceExhausted as e:
                if attempt == self.max_retries - 1:
                    raise
                delay = 1.0 * (2 ** attempt)
                print(f"Rate limited, retrying in {delay}s...")
                time.sleep(delay)
            except ServiceUnavailable as e:
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(1.0)
```

### Mock 实现（测试用）

```python
# src/ai_provider/mock_ai.py
class MockAIProvider(AIProvider):
    def generate(self, ...) -> str:
        return "这是一个模拟回复，用于测试。"

    def generate_persona_details(self, persona: Persona) -> tuple[str, str]:
        return "背景故事", "1) 价值 1  2) 价值 2  3) 价值 3"
```

---

## 8. 错误处理（新增）

### 环境验证

```python
# src/config.py
def validate_environment(config: Config) -> list[str]:
    errors = []

    if not os.environ.get("GCP_PROJECT_ID") and not config.ai.project_id:
        errors.append("Missing GCP_PROJECT_ID")

    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if creds and not Path(creds).exists():
        errors.append(f"Service account key not found: {creds}")

    if not Path(config.cards.database).exists():
        errors.append("Run --init first (cards.json)")

    if not Path(config.personas.database).exists():
        errors.append("Run --init first (personas.db)")

    return errors
```

### AI 调用失败场景处理

| 场景 | 处理 |
|------|------|
| 401 认证失败 | 启动时验证，明确错误提示 |
| 429 配额耗尽 | 指数退避重试（1s, 2s, 4s, 8s） |
| 503 模型不可用 | 自动降级到 fallback_model |
| 超时 | 30s 超时，重试 3 次 |
| 内容过滤 | 使用兜底文本 |
| JSON 解析失败 | 正则提取或默认值 |

---

## 9. 配置示例（v2 修订）

### config.yaml

```yaml
game:
  topic: "AI 对未来工作的影响"
  players_count: 8
  language: "zh"

personas:
  database: "./data/personas.db"
  total: 100
  diversity_check: true

cards:
  database: "./data/cards.json"

ai:
  provider: "vertexai"
  model: "gemini-3.0-flash"
  fallback_model: "gemini-2.5-flash"
  project_id: ""  # 从 GCP_PROJECT_ID 环境变量读取
  location: "global"
  max_retries: 3
  max_tokens: 500
  temperature: 0.8

output:
  path: "./output"
  formats: ["markdown", "json"]
```

### .env.example

```bash
# GCP 认证（必需）
GCP_PROJECT_ID=your-project-id
GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/gcp-auth.json

# 可选：覆盖 config.yaml 配置
# DND_AI_MODEL=gemini-3.0-flash
# DND_AI_LOCATION=global
```

---

## 10. 输出格式（v2 新增洞见章节）

### Markdown 报告结构（新增）

```markdown
# Dreams & Disruptions 模拟报告

## 游戏信息
日期 | 议题 | 玩家数

## 参与玩家档案
8 位玩家的简介

## 游戏流程
### 阶段 1：Building Hybrid Futures
卡牌 | 发言 | 主持人总结

### 阶段 2：Forging Pathways
...

### 阶段 3：Transcending Disruptions
...

## 最终总结
主持人综合总结

## 洞见分析（新增）
### 假设崩塌地图
- 被颠覆卡击碎的隐含假设列表

### 认知多样性热力图
- 不同国家/职业的人关注点差异

### 反脆弱策略库
- 从成功应对策略中提炼的模式
```

---

## 11. 测试策略（v2 修订）

### 测试覆盖要求

| 模块 | 覆盖率要求 | 关键测试 |
|------|------------|----------|
| config.py | 90%+ | 环境验证、配置加载 |
| card.py | 80%+ | 抽卡规则、多样性 |
| persona_*.py | 80%+ | 人设生成、多样性抽取 |
| ai_provider.py | 90%+ | 重试逻辑、降级、超时 |
| game_engine.py | 80%+ | 状态流转、上下文传递 |
| reporter.py | 70%+ | 输出格式验证 |

### e2e 测试

```python
# tests/test_e2e_mock.py
def test_full_game_with_mock_ai():
    """使用 Mock AI 跑通完整游戏流程"""
    provider = MockAIProvider()
    personas = [...]  # 8 个 Mock 人设
    deck = Deck(...)
    engine = GameEngine(personas, deck, provider)

    result = engine.run()

    assert len(result["rounds"]) == 4
    assert result["final_summary"]
```

---

## 12. 开发顺序（v2 调整）

根据研发评审，调整开发顺序：

```
1.  Task 1: 项目脚手架（uv 初始化）
2.  Task 2: 配置模块 + 环境验证
3.  Task 5: AI Provider（Vertex AI 实现 + 重试降级）  ← 提前
4.  Task 3: 卡牌模块（card.py + Deck）
5.  Task 6: AI 实例（Prompt 调试）
6.  Task 4: 人设模块（并发生成优化）
7.  Task 7: 游戏引擎（状态机）
8.  Task 8: 输出生成器
9.  Task 9: 入口脚本 + CLI
10. Task 10: 测试补充
11. Task 11: e2e 测试
12. Task 12: 运行游戏
```

---

## 13. 待决策事项

| 事项 | 选项 | 推荐 |
|------|------|------|
| 人设并发数 | 5 / 10 / 20 | 10（平衡速度和 API 限额） |
| 回应轮触发概率 | 30% / 50% / 100% | 30%（避免过度复杂） |
| 输出洞见分析 | AI 生成 / 规则引擎 | AI 生成（更灵活） |

---

## 附录：评审意见采纳情况

| 评审意见 | 采纳情况 |
|----------|----------|
| 增加集体对话环节 | ✅ 新增回应轮机制 |
| 人设增加隐性假设 | ✅ 新增 hidden_assumptions 字段 |
| 拆分 persona_generator | ✅ 拆分为 factory + repository |
| 增加独立卡牌模块 | ✅ 新增 card.py + Deck |
| 游戏引擎状态机化 | ✅ Phase 枚举 + GameState |
| 抽象 AI Provider | ✅ 新增抽象层 + Mock 实现 |
| 环境验证 | ✅ validate_environment() |
| 重试降级逻辑 | ✅ VertexAIProvider 内置 |
| 并发生成人设 | ✅ ThreadPoolExecutor |
