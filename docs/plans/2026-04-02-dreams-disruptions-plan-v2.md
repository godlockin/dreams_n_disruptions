# Dreams & Disruptions 模拟器实现计划 v2

> **For Claude:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** 构建完整的 D&D 模拟器，严格按 4 阶段规则运行，输出 Markdown 报告 + JSON 数据 + 洞见分析。

**Architecture:** 模块化设计，AI Provider 抽象层，状态机游戏引擎，并发生成人设。

**Tech Stack:** Python 3.12+, uv, Gemini 3.0 Flash (Vertex AI, location=global), SQLite, Pydantic

---

## 前置要求

### 1. GCP 配置（必需）

```bash
# 确认 gcp-auth.json 存在
ls -la /Users/chenchen/working/sourcecode/games/dreams_n_disruptions/gcp-auth.json

# 设置环境变量（添加到 ~/.zshrc）
export GCP_PROJECT_ID=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=/Users/chenchen/working/sourcecode/games/dreams_n_disruptions/gcp-auth.json
```

### 2. 安装 uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Task 1: uv 项目初始化

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `README.md`

### Step 1: 创建 pyproject.toml

```toml
[project]
name = "dreams-n-disruptions"
version = "0.1.0"
description = "Simulator for Dreams & Disruptions foresight card game"
requires-python = ">=3.12"
dependencies = [
    "google-cloud-aiplatform>=1.50.0,<2.0.0",
    "pyyaml>=6.0",
    "pydantic>=2.0.0",
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
]

[project.optional-dependencies]
dev = [
    "black>=24.0.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
]

[project.scripts]
dnd = "run:main"

[tool.uv]
dev-dependencies = [
    "black>=24.0.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
]

[tool.black]
line-length = 100
target-version = ["py312"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.mypy]
python_version = "3.12"
strict = true
```

### Step 2: 创建 .gitignore

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
.venv/
venv/

# Environment
.env
*.env.local

# GCP Auth（敏感文件）
gcp-auth.json
service-account-key.json

# Data & Output
data/personas.db
data/cards.json
output/*.md
output/*.json
*.sqlite3

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
```

### Step 3: 创建 .env.example

```bash
# GCP 认证（必需）
GCP_PROJECT_ID=your-gcp-project-id
GOOGLE_APPLICATION_CREDENTIALS=/absolute/path/to/gcp-auth.json

# 可选：覆盖 config.yaml 配置
# DND_AI_MODEL=gemini-3.0-flash
# DND_AI_LOCATION=global
```

### Step 4: 创建 README.md

```markdown
# Dreams & Disruptions Simulator

桌游《Dreams & Disruptions》的 Python 模拟器。

## 前置要求

1. Python 3.12+
2. uv（包管理）
3. GCP 项目 + Vertex AI API 访问权限

## 安装

```bash
# 安装依赖
uv sync

# 开发模式
uv sync --extra dev
```

## GCP 配置

1. 创建 GCP 项目并启用 Vertex AI API
2. 创建服务账号，下载密钥到 `gcp-auth.json`
3. 设置环境变量：
   ```bash
   export GCP_PROJECT_ID=your-project-id
   export GOOGLE_APPLICATION_CREDENTIALS=$(pwd)/gcp-auth.json
   ```

## 使用

```bash
# 初始化（生成卡牌和人设）
uv run python run.py --init

# 运行游戏
uv run python run.py --play
```

## 输出

- `output/game_YYYYMMDD_HHMMSS.md` - Markdown 报告
- `output/game_YYYYMMDD_HHMMSS.json` - 结构化数据
```

### Step 5: 初始化 uv 并提交

```bash
uv sync
git add pyproject.toml .gitignore .env.example README.md
git commit -m "chore: uv project initialization"
```

---

## Task 2: 配置模块 + 环境验证

**Files:**
- Create: `src/__init__.py`
- Create: `src/config.py`
- Create: `tests/test_config.py`
- Create: `config.yaml`

### Step 1: 创建 src/__init__.py

```python
"""Dreams & Disruptions Simulator"""
__version__ = "0.1.0"
```

### Step 2: 创建配置模块

```python
# src/config.py
import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, field_validator


class ValidationError(Exception):
    pass


class GameConfig(BaseModel):
    topic: str = Field(..., description="游戏核心议题")
    players_count: int = Field(default=8, ge=4, le=20)
    language: Literal["zh", "en"] = Field(default="zh")


class PersonasConfig(BaseModel):
    database: str = Field(default="./data/personas.db")
    total: int = Field(default=100, ge=8)
    diversity_check: bool = Field(default=True)


class CardsConfig(BaseModel):
    database: str = Field(default="./data/cards.json")


class AIConfig(BaseModel):
    provider: Literal["vertexai"] = Field(default="vertexai")
    model: str = Field(default="gemini-3.0-flash")
    fallback_model: str = Field(default="gemini-2.5-flash")
    project_id: str = Field(default="")
    location: str = Field(default="global")
    max_retries: int = Field(default=3, ge=1)
    max_tokens: int = Field(default=500, ge=100)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)

    @field_validator("project_id")
    @classmethod
    def use_env_project_id(cls, v: str) -> str:
        if v:
            return v
        return os.environ.get("GCP_PROJECT_ID", "")


class OutputConfig(BaseModel):
    path: str = Field(default="./output")
    formats: list[Literal["markdown", "json"]] = Field(
        default_factory=lambda: ["markdown", "json"]
    )


class Config(BaseModel):
    game: GameConfig
    personas: PersonasConfig = Field(default_factory=PersonasConfig)
    cards: CardsConfig = Field(default_factory=CardsConfig)
    ai: AIConfig
    output: OutputConfig = Field(default_factory=OutputConfig)

    model_config = {"protected_namespaces": ()}


def load_config(config_path: str = "config.yaml") -> Config:
    path = Path(config_path)
    if not path.exists():
        raise ValidationError(f"Config file not found: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data:
        raise ValidationError("Config file is empty")

    return Config(**data)


def validate_environment(config: Config) -> list[str]:
    """验证运行时环境，返回错误列表"""
    errors = []

    # GCP 项目
    if not config.ai.project_id:
        errors.append("Missing GCP_PROJECT_ID (set in config or env)")

    # 服务账号密钥
    creds_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if creds_path and not Path(creds_path).exists():
        errors.append(f"Service account key not found: {creds_path}")
    elif not creds_path:
        # 尝试默认路径
        default_key = Path("gcp-auth.json")
        if not default_key.exists():
            errors.append("Set GOOGLE_APPLICATION_CREDENTIALS or place gcp-auth.json in project root")

    # 卡牌数据库
    if not Path(config.cards.database).exists():
        errors.append("Card database not found. Run `python run.py --init` first.")

    # 人设数据库
    if not Path(config.personas.database).exists():
        errors.append("Persona database not found. Run `python run.py --init` first.")

    return errors
```

### Step 3: 创建 config.yaml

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

### Step 4: 创建测试

```python
# tests/test_config.py
import os
import pytest
import tempfile
from pathlib import Path

from src.config import load_config, Config, ValidationError, validate_environment


def test_load_config_minimal(tmp_path):
    """最简配置应使用默认值"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("game:\n  topic: Test\n")

    config = load_config(str(config_file))
    assert config.game.topic == "Test"
    assert config.game.players_count == 8
    assert config.ai.model == "gemini-3.0-flash"
    assert config.ai.location == "global"


def test_load_config_missing_file():
    """配置文件不存在应抛出错误"""
    with pytest.raises(ValidationError):
        load_config("/nonexistent/config.yaml")


def test_validate_environment_success(tmp_path):
    """环境正确时应返回空列表"""
    # 创建临时数据库文件
    cards_file = tmp_path / "cards.json"
    cards_file.write_text("{}")
    personas_file = tmp_path / "personas.db"
    personas_file.write_text("")

    os.environ["GCP_PROJECT_ID"] = "test-project"
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(tmp_path / "gcp-auth.json")
    Path(os.environ["GOOGLE_APPLICATION_CREDENTIALS"]).touch()

    config = Config(
        game={"topic": "Test"},
        cards={"database": str(cards_file)},
        personas={"database": str(personas_file)},
    )

    errors = validate_environment(config)
    assert len(errors) == 0
```

### Step 5: 运行测试并提交

```bash
uv run pytest tests/test_config.py -v
git add src/config.py tests/test_config.py config.yaml src/__init__.py
git commit -m "feat: config module with Pydantic validation and environment checks"
```

---

## Task 3: 卡牌模块

**Files:**
- Create: `src/card.py`
- Create: `tests/test_card.py`
- Create: `data/cards.json`

### Step 1: 卡牌数据类

```python
# src/card.py
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path
import random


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
    metadata: dict | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "prompt_supplement": self.prompt_supplement,
            "metadata": self.metadata or {},
        }


class Deck:
    """卡牌 deck，支持按类型抽取"""

    def __init__(self, cards: list[Card]):
        self._cards_by_type: dict[CardType, list[Card]] = self._group_by_type(cards)

    @classmethod
    def from_json(cls, path: str) -> "Deck":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        cards = [Card(**c) for c in data["cards"]]
        return cls(cards)

    def _group_by_type(self, cards: list[Card]) -> dict[CardType, list[Card]]:
        result: dict[CardType, list[Card]] = {}
        for card in cards:
            if card.type not in result:
                result[card.type] = []
            result[card.type].append(card)
        return result

    def draw_scenario_archetype(self) -> Card:
        return random.choice(self._cards_by_type[CardType.SCENARIO_ARCHETYPE])

    def draw_time_horizon(self) -> Card:
        return random.choice(self._cards_by_type[CardType.TIME_HORIZON])

    def draw_drivers_of_change(self, count: int = 4) -> list[Card]:
        cards = self._cards_by_type[CardType.DRIVER_OF_CHANGE]
        return random.sample(cards, min(count, len(cards)))

    def draw_leader_or_movement(self) -> Card:
        cards = self._cards_by_type[CardType.LEADER_MOVEMENT]
        return random.choice(cards)

    def draw_planetary_disruptor(self) -> Card:
        cards = self._cards_by_type[CardType.PLANETARY_DISRUPTOR]
        return random.choice(cards)

    def save(self, cards: list[Card], path: str) -> None:
        data = {"cards": [c.to_dict() for c in cards]}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
```

### Step 2: 生成示例卡牌数据

```python
# src/card_data.py (临时脚本，用于生成初始数据)
from src.card import Card, CardType, Deck


def generate_sample_cards() -> list[Card]:
    cards = []

    # 情景原型卡 (3 张)
    cards.extend([
        Card("SA001", CardType.SCENARIO_ARCHETYPE, "理想型未来", "人类社会朝着协作、公平和可持续的方向发展...", "在这个理想的未来世界里，", {"archetype": "preferred"}),
        Card("SA002", CardType.SCENARIO_ARCHETYPE, "奇异型未来", "现实走向完全出乎意料的方向...", "在这个奇异的未来世界里，", {"archetype": "weird"}),
        Card("SA003", CardType.SCENARIO_ARCHETYPE, "最坏情景", "多重危机叠加，系统崩溃...", "在这个最坏的未来情景中，", {"archetype": "worst_case"}),
    ])

    # 时间视野卡 (3 张)
    cards.extend([
        Card("TH001", CardType.TIME_HORIZON, "2035 年", "距今约 10 年后...", "在 2035 年这个时间节点，", {"year": 2035}),
        Card("TH002", CardType.TIME_HORIZON, "2050 年", "距今约 25 年后...", "在 2050 年这个时间节点，", {"year": 2050}),
        Card("TH003", CardType.TIME_HORIZON, "2100 年", "一个世纪后...", "在 2100 年这个时间节点，", {"year": 2100}),
    ])

    # 变化驱动力卡 (10 张)
    cards.extend([
        Card("DC001", CardType.DRIVER_OF_CHANGE, "AI 全面渗透", "人工智能已深入日常生活每个角落...", "面对 AI 全面渗透的现实，", {"domain": "technology"}),
        Card("DC002", CardType.DRIVER_OF_CHANGE, "量子计算突破", "量子计算机实现商业化应用...", "在量子计算突破的背景下，", {"domain": "technology"}),
        Card("DC003", CardType.DRIVER_OF_CHANGE, "气候临界点", "多个气候临界点被触发...", "面对气候临界点的挑战，", {"domain": "environment"}),
        Card("DC004", CardType.DRIVER_OF_CHANGE, "生态恢复革命", "大规模生态修复技术成功...", "在生态恢复革命的浪潮中，", {"domain": "environment"}),
        Card("DC005", CardType.DRIVER_OF_CHANGE, "全民基本收入", "自动化导致大规模失业，UBI 成为基石...", "在全民基本收入的时代，", {"domain": "society"}),
        Card("DC006", CardType.DRIVER_OF_CHANGE, "人口结构剧变", "老龄化与少子化同时加剧...", "在人口结构剧变的背景下，", {"domain": "society"}),
        Card("DC007", CardType.DRIVER_OF_CHANGE, "精神复兴运动", "全球范围的精神探索成为主流...", "在精神复兴运动的浪潮中，", {"domain": "culture"}),
        Card("DC008", CardType.DRIVER_OF_CHANGE, "去中心化治理", "区块链与 DAO 重塑政治...", "在去中心化治理的时代，", {"domain": "politics"}),
        Card("DC009", CardType.DRIVER_OF_CHANGE, "后增长经济", "GDP 不再是核心指标...", "在后增长经济的范式下，", {"domain": "economics"}),
        Card("DC010", CardType.DRIVER_OF_CHANGE, "平台合作主义", "劳动者拥有平台的新模式...", "在平台合作主义的浪潮中，", {"domain": "economics"}),
    ])

    # 领导者与运动卡 (6 张)
    cards.extend([
        Card("LM001", CardType.LEADER_MOVEMENT, "劳动者领袖", "来自基层的领导者团结工人...", "在这位劳动者领袖的影响下，", {"archetype": "worker", "card_type": "leader"}),
        Card("LM002", CardType.LEADER_MOVEMENT, "战士型领导者", "强硬的军事背景领导者...", "在这位战士型领导者的统治下，", {"archetype": "warrior", "card_type": "leader"}),
        Card("LM003", CardType.LEADER_MOVEMENT, "知识分子领袖", "学者成为领导者...", "在这位知识分子领袖的引导下，", {"archetype": "intellectual", "card_type": "leader"}),
        Card("LM004", CardType.LEADER_MOVEMENT, "商人领袖", "企业家掌握权力...", "在这位商人领袖的治理下，", {"archetype": "merchant", "card_type": "leader"}),
        Card("LM005", CardType.LEADER_MOVEMENT, "道德领袖", "超越阶级利益的道德领导者...", "在这位道德领袖的指引下，", {"archetype": "sadvipra", "card_type": "leader"}),
        Card("LM006", CardType.LEADER_MOVEMENT, "全球青年运动", "跨国青年行动主义网络...", "在全球青年运动的冲击下，", {"card_type": "movement"}),
    ])

    # 颠覆者卡 (6 张)
    cards.extend([
        Card("PD001", CardType.PLANETARY_DISRUPTOR, "AI 叛乱", "自主 AI 系统拒绝人类控制...", "面对 AI 叛乱的威胁，"),
        Card("PD002", CardType.PLANETARY_DISRUPTOR, "海洋崩溃", "海洋生态系统突然崩溃...", "面对海洋崩溃的灾难，"),
        Card("PD003", CardType.PLANETARY_DISRUPTOR, "生物战争", "基因编辑武器被用于战争...", "面对生物战争的阴影，"),
        Card("PD004", CardType.PLANETARY_DISRUPTOR, "第六次大灭绝", "物种灭绝速度急剧加快...", "面对第六次大灭绝的进程，"),
        Card("PD005", CardType.PLANETARY_DISRUPTOR, "超级病毒", "高致死率病毒全球传播...", "面对超级病毒的侵袭，"),
        Card("PD006", CardType.PLANETARY_DISRUPTOR, "太阳风暴", "超强太阳风暴摧毁电网...", "面对太阳风暴的打击，"),
    ])

    return cards


if __name__ == "__main__":
    cards = generate_sample_cards()
    Deck(None).save(cards, "data/cards.json")
    print(f"Generated {len(cards)} cards to data/cards.json")
```

### Step 3: 卡牌测试

```python
# tests/test_card.py
import pytest
import tempfile
from pathlib import Path

from src.card import Card, CardType, Deck


def test_deck_draw_cards():
    """Deck 应能正确抽取各类卡牌"""
    cards = [
        Card("SA001", CardType.SCENARIO_ARCHETYPE, "T", "D", "P"),
        Card("SA002", CardType.SCENARIO_ARCHETYPE, "T", "D", "P"),
        Card("TH001", CardType.TIME_HORIZON, "T", "D", "P"),
        Card("DC001", CardType.DRIVER_OF_CHANGE, "T", "D", "P"),
        Card("DC002", CardType.DRIVER_OF_CHANGE, "T", "D", "P"),
        Card("DC003", CardType.DRIVER_OF_CHANGE, "T", "D", "P"),
        Card("DC004", CardType.DRIVER_OF_CHANGE, "T", "D", "P"),
        Card("LM001", CardType.LEADER_MOVEMENT, "T", "D", "P"),
        Card("PD001", CardType.PLANETARY_DISRUPTOR, "T", "D", "P"),
    ]
    deck = Deck(cards)

    assert deck.draw_scenario_archetype().id == "SA001" or deck.draw_scenario_archetype().id == "SA002"
    assert deck.draw_time_horizon().id == "TH001"
    assert len(deck.draw_drivers_of_change(4)) == 4
    assert deck.draw_leader_or_movement().id == "LM001"
    assert deck.draw_planetary_disruptor().id == "PD001"


def test_deck_save_load(tmp_path):
    """Deck 应能正确保存和加载"""
    cards = [Card("C001", CardType.TIME_HORIZON, "T", "D", "P")]
    output = tmp_path / "cards.json"
    Deck(None).save(cards, str(output))

    deck = Deck.from_json(str(output))
    assert len(deck._cards_by_type[CardType.TIME_HORIZON]) == 1
```

### Step 4: 生成初始卡牌数据并提交

```bash
uv run python src/card_data.py
git add src/card.py src/card_data.py tests/test_card.py data/cards.json
git commit -m "feat: card module with Deck class and sample card data"
```

---

## Task 4: AI Provider 抽象层

**Files:**
- Create: `src/ai_provider/__init__.py`
- Create: `src/ai_provider/base.py`
- Create: `src/ai_provider/vertex_ai.py`
- Create: `src/ai_provider/mock_ai.py`
- Create: `tests/test_ai_provider.py`

### Step 1: 抽象基类

```python
# src/ai_provider/base.py
from abc import ABC, abstractmethod


class AIProvider(ABC):
    """AI Provider 抽象接口"""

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
    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """异步生成文本回复"""
        pass
```

### Step 2: Vertex AI 实现（带重试降级）

```python
# src/ai_provider/vertex_ai.py
import os
import time
from typing import Optional

from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable
from vertexai.generative_models import GenerativeModel, GenerationConfig

from .base import AIProvider


class VertexAIProvider(AIProvider):
    """Vertex AI Gemini Provider"""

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
        self._model: Optional[GenerativeModel] = None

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

    def _build_prompt(self, system_prompt: str, user_message: str) -> str:
        return f"""<system>
{system_prompt}
</system>

<user>
{user_message}
</user>

请用第一人称从你的角色视角回应。"""

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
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
                print(f"Rate limited, retrying in {delay}s... (attempt {attempt + 1}/{self.max_retries})")
                time.sleep(delay)
            except ServiceUnavailable as e:
                if attempt == self.max_retries - 1:
                    raise
                print(f"Service unavailable, retrying in 1s... (attempt {attempt + 1}/{self.max_retries})")
                time.sleep(1.0)

        raise RuntimeError("Unexpected error: all retries failed")

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        # 同步实现，异步时可改用 model.generate_content_async
        return self.generate(system_prompt, user_message, max_tokens, temperature)
```

### Step 3: Mock 实现（测试用）

```python
# src/ai_provider/mock_ai.py
from .base import AIProvider


class MockAIProvider(AIProvider):
    """Mock AI Provider for testing"""

    def __init__(self, response: str = "这是一个模拟回复。"):
        self.default_response = response
        self.call_count = 0
        self.last_prompts: tuple[str, str] = ("", "")

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        self.call_count += 1
        self.last_prompts = (system_prompt, user_message)
        return self.default_response

    async def generate_async(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return self.generate(system_prompt, user_message, max_tokens, temperature)

    def set_response(self, response: str) -> None:
        self.default_response = response
```

### Step 4: 测试

```python
# tests/test_ai_provider.py
import pytest
from src.ai_provider.mock_ai import MockAIProvider


def test_mock_provider():
    provider = MockAIProvider("test response")
    result = provider.generate("system", "user")
    assert result == "test response"
    assert provider.call_count == 1


def test_mock_provider_async():
    import asyncio
    provider = MockAIProvider("async response")
    result = asyncio.run(provider.generate_async("system", "user"))
    assert result == "async response"
```

### Step 5: 提交

```bash
git add src/ai_provider/ tests/test_ai_provider.py
git commit -m "feat: AI Provider abstraction with Vertex AI implementation + Mock"
```

---

## Task 5: 人设模块（分 factory + repository）

**Files:**
- Create: `src/persona.py`
- Create: `src/persona_factory.py`
- Create: `src/persona_repository.py`
- Create: `tests/test_persona_*.py`

### Step 1: 人设数据类

```python
# src/persona.py
from dataclasses import dataclass


@dataclass
class Persona:
    """人设角色"""
    id: int
    name: str
    country: str
    age_group: str
    occupation: str
    economic_status: str
    political_leaning: str
    tech_attitude: str

    # AI 生成内容
    background_story: str = ""
    core_values: str = ""

    # 新增：隐性假设与成长弧光
    hidden_assumptions: list[str] | None = None
    arc_trigger: str | None = None
    transformation: str | None = None

    def to_summary(self) -> str:
        return f"{self.name}（{self.country}, {self.age_group}, {self.occupation}）"

    def to_system_prompt(self) -> str:
        parts = [f"你扮演 {self.name}，{self.background_story}"]
        if self.core_values:
            parts.append(f"你的核心价值观是：{self.core_values}")
        if self.hidden_assumptions:
            parts.append(f"你潜意识里相信：{'；'.join(self.hidden_assumptions)}")
        parts.append("请始终从这个人物的真实视角发言，保持角色一致性。")
        return "\n".join(parts)
```

### Step 2: Factory（AI 生成）

```python
# src/persona_factory.py
import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .ai_provider.base import AIProvider
    from .persona import Persona


# 6 个核心维度选项池
DIMENSIONS = {
    "countries": ["中国", "美国", "印度", "德国", "巴西", "尼日利亚", "日本", "印度尼西亚", "英国", "法国"],
    "age_groups": ["18-25 岁", "26-35 岁", "36-50 岁", "51-65 岁", "65 岁以上"],
    "occupations": ["科技/工程师", "农业/制造业工人", "教育/研究人员", "医疗/社会服务者", "艺术/创意工作者", "商业/金融从业者", "政府/军事人员", "无业/退休"],
    "economic_statuses": ["贫困线以下", "中低收入", "中产阶级", "高收入"],
    "political_leanings": ["保守主义", "温和保守", "中立/无党派", "温和进步", "进步主义"],
    "tech_attitudes": ["强烈排斥", "谨慎观望", "中立接受", "积极拥抱", "技术乐观主义"],
}


class PersonaFactory:
    """人设生成工厂"""

    def __init__(self, ai_provider: "AIProvider"):
        self.ai_provider = ai_provider

    def generate_random(self, persona_id: int) -> "Persona":
        """随机生成基础人设"""
        from .persona import Persona

        return Persona(
            id=persona_id,
            name=self._generate_name(),
            country=random.choice(DIMENSIONS["countries"]),
            age_group=random.choice(DIMENSIONS["age_groups"]),
            occupation=random.choice(DIMENSIONS["occupations"]),
            economic_status=random.choice(DIMENSIONS["economic_statuses"]),
            political_leaning=random.choice(DIMENSIONS["political_leanings"]),
            tech_attitude=random.choice(DIMENSIONS["tech_attitudes"]),
        )

    def _generate_name(self) -> str:
        """生成名字（简化版）"""
        names = ["张伟", "李娜", "王强", "刘洋", "陈静", "John", "Emily", "Michael", "Sarah", "David"]
        return random.choice(names)

    async def enrich_persona(self, persona: "Persona") -> "Persona":
        """调用 AI 丰富人设细节"""
        system_prompt = "你是一位擅长创造立体角色的作家。请为以下角色档案生成背景故事、核心价值观和隐性假设。"

        user_message = f"""请为以下角色生成详细内容：
- 姓名：{persona.name}
- 国家：{persona.country}
- 年龄段：{persona.age_group}
- 职业：{persona.occupation}

请返回：
1. 背景故事（约 100 字）
2. 3 个核心价值观
3. 1-2 条隐性假设（这个人默认相信但未经检验的信念）

请用 JSON 格式返回：
{{
  "background_story": "...",
  "core_values": "1) ... 2) ... 3) ...",
  "hidden_assumptions": ["假设 1", "假设 2"]
}}"""

        import json

        response = await self.ai_provider.generate_async(system_prompt, user_message, max_tokens=400)

        try:
            data = json.loads(response)
            persona.background_story = data.get("background_story", "")
            persona.core_values = data.get("core_values", "")
            persona.hidden_assumptions = data.get("hidden_assumptions", [])
        except json.JSONDecodeError:
            # 降级处理
            persona.background_story = response[:200] if response else "普通人"
            persona.core_values = "1) 生存 2) 家庭 3) 尊严"
            persona.hidden_assumptions = ["明天会更好"]

        return persona
```

### Step 3: Repository（SQLite CRUD）

```python
# src/persona_repository.py
import sqlite3
from typing import Optional
from .persona import Persona


class PersonaRepository:
    """人设数据库仓库"""

    def __init__(self, db_path: str = "./data/personas.db"):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None

    def create_table(self) -> None:
        """创建人设表"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS personas (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                age_group TEXT NOT NULL,
                occupation TEXT NOT NULL,
                economic_status TEXT NOT NULL,
                political_leaning TEXT NOT NULL,
                tech_attitude TEXT NOT NULL,
                background_story TEXT NOT NULL DEFAULT '',
                core_values TEXT NOT NULL DEFAULT '',
                hidden_assumptions TEXT NOT NULL DEFAULT '[]',
                arc_trigger TEXT,
                transformation TEXT
            )
        """)
        self.conn.commit()

    def save(self, persona: Persona) -> None:
        """保存单个人设"""
        if self.conn is None:
            self.create_table()

        import json
        self.conn.execute("""
            INSERT OR REPLACE INTO personas (
                id, name, country, age_group, occupation, economic_status,
                political_leaning, tech_attitude, background_story, core_values,
                hidden_assumptions, arc_trigger, transformation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            persona.id, persona.name, persona.country, persona.age_group,
            persona.occupation, persona.economic_status, persona.political_leaning,
            persona.tech_attitude, persona.background_story, persona.core_values,
            json.dumps(persona.hidden_assumptions or []),
            persona.arc_trigger, persona.transformation
        ))
        self.conn.commit()

    def draw(self, count: int = 8, ensure_diversity: bool = True) -> list[Persona]:
        """随机抽取人设"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)

        import json

        if not ensure_diversity:
            cursor = self.conn.execute(
                "SELECT * FROM personas ORDER BY RANDOM() LIMIT ?", (count,)
            )
        else:
            # 简化多样性：确保不同国家
            cursor = self.conn.execute("""
                SELECT * FROM personas
                WHERE country IN (
                    SELECT DISTINCT country FROM personas ORDER BY RANDOM() LIMIT ?
                )
                ORDER BY RANDOM()
                LIMIT ?
            """, (count, count))

        import json
        return [
            Persona(
                id=row[0], name=row[1], country=row[2], age_group=row[3],
                occupation=row[4], economic_status=row[5], political_leaning=row[6],
                tech_attitude=row[7], background_story=row[8], core_values=row[9],
                hidden_assumptions=json.loads(row[10]),
                arc_trigger=row[11], transformation=row[12]
            )
            for row in cursor.fetchall()
        ]

    def count(self) -> int:
        """返回人设总数"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.execute("SELECT COUNT(*) FROM personas")
        return cursor.fetchone()[0]

    def close(self) -> None:
        if self.conn:
            self.conn.close()
```

### Step 4: 提交

```bash
git add src/persona.py src/persona_factory.py src/persona_repository.py tests/test_persona_*.py
git commit -m "feat: persona module split into factory (AI generation) + repository (SQLite)"
```

---

## Task 6: 游戏引擎（状态机）

**Files:**
- Create: `src/game_engine.py`

---

## Task 7: AI 实例（Player/Facilitator Agent）

**Files:**
- Create: `src/player_agent.py`
- Create: `src/facilitator_agent.py`

---

## Task 8: 输出生成器

**Files:**
- Create: `src/reporter.py`

---

## Task 9: 入口脚本 + CLI

**Files:**
- Create: `run.py`

---

## Task 10: 测试补充

---

## Task 11: e2e 测试

---

## Task 12: 运行游戏

---

**计划 v2 完成，等待确认执行方式。**
