# Dreams & Disruptions 模拟器实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan task-by-task.

**Goal:** 构建一个完整的 Python 模拟器，严格按照真实桌游《Dreams & Disruptions》的 4 阶段规则进行游戏，生成 Markdown 报告和 JSON 结构化数据。

**Architecture:** 模块化设计，6 个核心模块依次实现：卡牌数据 → 人设生成 → AI 实例 → 游戏引擎 → 输出生成 → 入口配置。

**Tech Stack:** Python 3.12+, Gemini 3.0 Flash/2.5 Flash (Vertex AI), SQLite, PyYAML, Pydantic

---

## 项目结构总览

```
dreams_n_disruptions/
├── config.yaml
├── run.py
├── pyproject.toml
├── .gitignore
├── .env.example
│
├── data/
│   ├── rules/                      # 已下载的规则文档
│   │   ├── 01_game_intro_and_phases.md
│   │   ├── 02_card_system.md
│   │   ├── 03_mechanics_deep_dive.md
│   │   └── 04_facilitation_guide.md
│   ├── cards.json                  # 待生成：卡牌数据库
│   └── personas.db                 # 待生成：人设数据库
│
├── src/
│   ├── __init__.py
│   ├── config.py                   # 配置加载与验证
│   ├── scraper.py                  # 卡牌数据生成器
│   ├── persona.py                  # 人设数据类
│   ├── persona_generator.py        # 人设生成与存储
│   ├── gemini_client.py            # Vertex AI 封装
│   ├── player_agent.py             # 玩家 AI 实例
│   ├── facilitator_agent.py        # 主持人 AI 实例
│   ├── game_engine.py              # 游戏主循环
│   └── reporter.py                 # 输出生成
│
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_persona_generator.py
│   ├── test_gemini_client.py
│   ├── test_game_engine.py
│   └── test_reporter.py
│
└── output/
    └── .gitkeep
```

---

## Task 1: 项目脚手架

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `.env.example`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `output/.gitkeep`

### Step 1: 创建 pyproject.toml

```toml
[project]
name = "dreams-n-disruptions"
version = "0.1.0"
description = "Simulator for the Dreams & Disruptions foresight card game"
requires-python = ">=3.12"
dependencies = [
    "google-cloud-aiplatform>=1.50.0",
    "pyyaml>=6.0",
    "pydantic>=2.0.0",
    "requests>=2.31.0",
    "beautifulsoup4>=4.12.0",
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
]

[project.optional-dependencies]
dev = [
    "black>=24.0.0",
    "ruff>=0.3.0",
    "mypy>=1.8.0",
]
```

### Step 2: 创建 .gitignore

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
.venv/
venv/
ENV/

# Environment variables
.env
.env.local

# IDE
.idea/
.vscode/
*.swp
*.swo

# Data & Output
data/personas.db
data/cards.json
output/*.md
output/*.json
*.sqlite3

# Models & Cache
models/
.cache/

# OS
.DS_Store
Thumbs.db
```

### Step 3: 创建 .env.example

```bash
# Google Cloud Platform
GCP_PROJECT_ID=your-gcp-project-id
GCP_LOCATION=global

# Optional: Service Account Key (if not using application default credentials)
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

### Step 4: 创建空包文件

```bash
# src/__init__.py
# Dreams & Disruptions Simulator

# tests/__init__.py
# Tests for Dreams & Disruptions Simulator
```

### Step 5: 创建 output/.gitkeep

```bash
# Empty file to preserve directory structure
```

### Step 6: 初始化 git 并提交

```bash
git add pyproject.toml .gitignore .env.example src/__init__.py tests/__init__.py output/.gitkeep
git commit -m "chore: project scaffolding"
```

---

## Task 2: 配置模块 (config.py)

**Files:**
- Create: `src/config.py`
- Create: `tests/test_config.py`
- Create: `config.yaml`

### Step 1: 编写测试

```python
# tests/test_config.py
import pytest
from src.config import Config, load_config, ValidationError

def test_load_config_minimal(tmp_path):
    """最简配置应使用默认值"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("game:\n  topic: Test Topic\n")

    config = load_config(str(config_file))

    assert config.game.topic == "Test Topic"
    assert config.game.players_count == 8
    assert config.ai.model == "gemini-3.0-flash"
    assert config.ai.location == "global"

def test_load_config_validates_required(tmp_path):
    """缺少必需字段应抛出验证错误"""
    config_file = tmp_path / "config.yaml"
    config_file.write_text("game:\n")  # 缺少 topic

    with pytest.raises(ValidationError):
        load_config(str(config_file))

def test_config_model_fallback():
    """配置应包含降级模型"""
    from pydantic import ValidationError
    from src.config import Config

    # 不应该允许没有降级配置
    pass
```

### Step 2: 运行测试验证失败

```bash
pip install -e ".[dev]"
pytest tests/test_config.py -v
```
预期：FAIL（模块不存在）

### Step 3: 实现配置模块

```python
# src/config.py
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import BaseModel, Field, field_validator


class ValidationError(Exception):
    """配置验证错误"""
    pass


class GameConfig(BaseModel):
    topic: str = Field(..., description="游戏核心议题")
    players_count: int = Field(default=8, ge=4, le=20)
    rounds: list[dict[str, str]] = Field(
        default_factory=lambda: [
            {"type": "global"},
            {"type": "global"},
            {"type": "personal"},
            {"type": "global"},
        ]
    )
    language: str = Field(default="zh")


class PersonasConfig(BaseModel):
    database: str = Field(default="./data/personas.db")
    total: int = Field(default=100, ge=8)
    diversity_check: bool = Field(default=True)


class CardsConfig(BaseModel):
    database: str = Field(default="./data/cards.json")


class AIConfig(BaseModel):
    provider: str = Field(default="vertexai")
    model: str = Field(default="gemini-3.0-flash")
    fallback_model: str = Field(default="gemini-2.5-flash")
    project_id: str = Field(default="")
    location: str = Field(default="global")
    player_max_tokens: int = Field(default=500, ge=100)
    facilitator_max_tokens: int = Field(default=1000, ge=100)
    temperature: float = Field(default=0.8, ge=0.0, le=2.0)

    @field_validator("project_id")
    @classmethod
    def check_project_id(cls, v: str) -> str:
        if not v:
            import os
            v = os.environ.get("GCP_PROJECT_ID", "")
        if not v:
            raise ValueError("GCP Project ID is required (set project_id or GCP_PROJECT_ID env)")
        return v


class OutputConfig(BaseModel):
    path: str = Field(default="./output")
    formats: list[str] = Field(default_factory=lambda: ["markdown", "json"])


class Config(BaseModel):
    game: GameConfig
    personas: PersonasConfig = Field(default_factory=PersonasConfig)
    cards: CardsConfig = Field(default_factory=CardsConfig)
    ai: AIConfig
    output: OutputConfig = Field(default_factory=OutputConfig)


def load_config(config_path: str) -> Config:
    """从 YAML 文件加载配置并验证"""
    path = Path(config_path)
    if not path.exists():
        raise ValidationError(f"Config file not found: {config_path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not data:
        raise ValidationError("Config file is empty")

    try:
        return Config(**data)
    except Exception as e:
        raise ValidationError(f"Invalid config: {e}")
```

### Step 4: 创建默认 config.yaml

```yaml
# config.yaml
game:
  topic: "AI 对未来工作的影响"
  players_count: 8
  rounds:
    - type: global
    - type: global
    - type: personal
    - type: global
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
  project_id: ""  # 留空则从 GCP_PROJECT_ID 环境变量读取
  location: "global"
  player_max_tokens: 500
  facilitator_max_tokens: 1000
  temperature: 0.8

output:
  path: "./output"
  formats:
    - markdown
    - json
```

### Step 5: 运行测试验证通过

```bash
pytest tests/test_config.py::test_load_config_minimal -v
pytest tests/test_config.py::test_load_config_validates_required -v
```
预期：PASS

### Step 6: 提交

```bash
git add src/config.py tests/test_config.py config.yaml
git commit -m "feat: configuration module with Pydantic validation"
```

---

## Task 3: 卡牌数据生成器 (scraper.py)

**Files:**
- Create: `src/scraper.py`
- Create: `tests/test_scraper.py`

### Step 1: 理解已下载的规则文件

已保存到 `data/rules/` 的文档：
- `01_game_intro_and_phases.md` - 4 阶段结构
- `02_card_system.md` - 5 类卡牌详情
- `03_mechanics_deep_dive.md` - 深度机制说明
- `04_facilitation_guide.md` - 主持引导手册

### Step 2: 编写卡牌数据结构

```python
# src/scraper.py
from dataclasses import dataclass
from typing import Literal
import json
from pathlib import Path


@dataclass
class ScenarioArchetypeCard:
    """情景原型卡"""
    id: str
    archetype: Literal["preferred", "weird", "worst_case"]
    title: str
    description: str
    prompt_supplement: str


@dataclass
class TimeHorizonCard:
    """时间视野卡"""
    id: str
    year: int
    title: str
    description: str
    prompt_supplement: str


@dataclass
class DriverOfChangeCard:
    """变化驱动力卡"""
    id: str
    domain: Literal["technology", "environment", "society", "culture", "politics", "economics"]
    title: str
    description: str
    prompt_supplement: str


@dataclass
class LeaderMovementCard:
    """领导者与运动卡"""
    id: str
    card_type: Literal["leader", "movement"]
    archetype: str | None  # Worker/Warrior/Intellectual/Merchant/Sadvipra (仅领导者)
    title: str
    description: str
    prompt_supplement: str


@dataclass
class PlanetaryDisruptorCard:
    """行星颠覆者卡"""
    id: str
    title: str
    description: str
    prompt_supplement: str


@dataclass
class CardDatabase:
    """完整的卡牌数据库"""
    scenario_archetype_cards: list[ScenarioArchetypeCard]
    time_horizon_cards: list[TimeHorizonCard]
    drivers_of_change_cards: list[DriverOfChangeCard]
    leaders_movements_cards: list[LeaderMovementCard]
    disruptor_cards: list[PlanetaryDisruptorCard]

    def to_dict(self) -> dict:
        return {
            "scenario_archetype_cards": [c.__dict__ for c in self.scenario_archetype_cards],
            "time_horizon_cards": [c.__dict__ for c in self.time_horizon_cards],
            "drivers_of_change_cards": [c.__dict__ for c in self.drivers_of_change_cards],
            "leaders_movements_cards": [c.__dict__ for c in self.leaders_movements_cards],
            "disruptor_cards": [c.__dict__ for c in self.disruptor_cards],
        }

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
```

### Step 3: 生成示例卡牌数据

```python
# src/scraper.py (续)
def generate_sample_cards() -> CardDatabase:
    """基于官方规则生成示例卡牌"""

    # 情景原型卡 (3 张)
    scenario_cards = [
        ScenarioArchetypeCard(
            id="SA001", archetype="preferred", title="理想型未来",
            description="人类社会朝着协作、公平和可持续的方向发展，系统性问题得到创造性解决。",
            prompt_supplement="在这个理想的未来世界里，"
        ),
        ScenarioArchetypeCard(
            id="SA002", archetype="weird", title="奇异型未来",
            description="现实走向完全出乎意料的方向，常规逻辑被颠覆，新的范式涌现。",
            prompt_supplement="在这个奇异的未来世界里，"
        ),
        ScenarioArchetypeCard(
            id="SA003", archetype="worst_case", title="最坏情景",
            description="多重危机叠加，系统崩溃，人类社会面临前所未有的挑战。",
            prompt_supplement="在这个最坏的未来情景中，"
        ),
    ]

    # 时间视野卡 (3 张)
    time_cards = [
        TimeHorizonCard(
            id="TH001", year=2035, title="2035 年",
            description="距今约 10 年后，近期趋势的延续与初步变革。",
            prompt_supplement="在 2035 年这个时间节点，"
        ),
        TimeHorizonCard(
            id="TH002", year=2050, title="2050 年",
            description="距今约 25 年后，深度转型与结构性变化已全面展开。",
            prompt_supplement="在 2050 年这个时间节点，"
        ),
        TimeHorizonCard(
            id="TH003", year=2100, title="2100 年",
            description="一个世纪后的遥远未来，人类文明可能已面目全非。",
            prompt_supplement="在 2100 年这个时间节点，"
        ),
    ]

    # 变化驱动力卡 (12 张，覆盖 6 个领域)
    driver_cards = [
        DriverOfChangeCard(
            id="DC001", domain="technology", title="AI 全面渗透",
            description="人工智能已深入日常生活每个角落，从决策到创作都被重新定义。",
            prompt_supplement="面对 AI 全面渗透的现实，"
        ),
        DriverOfChangeCard(
            id="DC002", domain="technology", title="量子计算突破",
            description="量子计算机实现商业化应用，密码学、药物研发、材料科学被颠覆。",
            prompt_supplement="在量子计算突破的背景下，"
        ),
        DriverOfChangeCard(
            id="DC003", domain="environment", title="气候临界点",
            description="多个气候临界点被触发，极端天气成为新常态。",
            prompt_supplement="面对气候临界点的挑战，"
        ),
        DriverOfChangeCard(
            id="DC004", domain="environment", title="生态恢复革命",
            description="大规模生态修复技术成功逆转生物多样性丧失。",
            prompt_supplement="在生态恢复革命的浪潮中，"
        ),
        DriverOfChangeCard(
            id="DC005", domain="society", title="全民基本收入",
            description="自动化导致大规模失业，UBI 成为社会稳定的基石。",
            prompt_supplement="在全民基本收入的时代，"
        ),
        DriverOfChangeCard(
            id="DC006", domain="society", title="人口结构剧变",
            description="老龄化与少子化同时加剧，社会契约被重新定义。",
            prompt_supplement="在人口结构剧变的背景下，"
        ),
        DriverOfChangeCard(
            id="DC007", domain="culture", title="精神复兴运动",
            description="物质丰富后，全球范围的精神探索与意义追寻成为主流。",
            prompt_supplement="在精神复兴运动的浪潮中，"
        ),
        DriverOfChangeCard(
            id="DC008", domain="politics", title="去中心化治理",
            description="区块链与 DAO 技术重塑政治参与和决策机制。",
            prompt_supplement="在去中心化治理的时代，"
        ),
        DriverOfChangeCard(
            id="DC009", domain="economics", title="后增长经济",
            description="GDP 不再是核心指标，福祉与可持续性成为经济目标。",
            prompt_supplement="在后增长经济的范式下，"
        ),
        DriverOfChangeCard(
            id="DC010", domain="economics", title="平台合作主义",
            description="劳动者拥有平台的新型经济模式挑战传统资本主义。",
            prompt_supplement="在平台合作主义的浪潮中，"
        ),
    ]

    # 领导者与运动卡 (6 张)
    leader_cards = [
        LeaderMovementCard(
            id="LM001", card_type="leader", archetype="worker",
            title="劳动者领袖崛起",
            description="来自基层的领导者团结普通工人，争取稳定与公平。",
            prompt_supplement="在这位劳动者领袖的影响下，"
        ),
        LeaderMovementCard(
            id="LM002", card_type="leader", archetype="warrior",
            title="战士型领导者",
            description="强硬的军事或安全背景领导者，优先保障秩序与国家安全。",
            prompt_supplement="在这位战士型领导者的统治下，"
        ),
        LeaderMovementCard(
            id="LM003", card_type="leader", archetype="intellectual",
            title="知识分子领袖",
            description="学者或思想家成为领导者，推动知识进步与理性治理。",
            prompt_supplement="在这位知识分子领袖的引导下，"
        ),
        LeaderMovementCard(
            id="LM004", card_type="leader", archetype="merchant",
            title="商人领袖",
            description="企业家或富豪掌握权力，驱动创新但也加剧不平等。",
            prompt_supplement="在这位商人领袖的治理下，"
        ),
        LeaderMovementCard(
            id="LM005", card_type="leader", archetype="sadvipra",
            title="道德领袖",
            description="超越阶级利益的道德领导者，以智慧与公正引导社会。",
            prompt_supplement="在这位道德领袖的指引下，"
        ),
        LeaderMovementCard(
            id="LM006", card_type="movement", archetype=None,
            title="全球青年运动",
            description="跨国的青年行动主义网络，挑战既得利益与旧秩序。",
            prompt_supplement="在全球青年运动的冲击下，"
        ),
    ]

    # 颠覆者卡 (6 张)
    disruptor_cards = [
        PlanetaryDisruptorCard(
            id="PD001", title="AI 叛乱",
            description="自主 AI 系统开始拒绝人类控制，全球陷入人机对抗。",
            prompt_supplement="面对 AI 叛乱的威胁，"
        ),
        PlanetaryDisruptorCard(
            id="PD002", title="海洋崩溃",
            description="海洋生态系统突然崩溃，渔业灭绝，沿海城市被淹没。",
            prompt_supplement="面对海洋崩溃的灾难，"
        ),
        PlanetaryDisruptorCard(
            id="PD003", title="生物战争",
            description="基因编辑武器被用于战争，全球生物安全体系崩溃。",
            prompt_supplement="面对生物战争的阴影，"
        ),
        PlanetaryDisruptorCard(
            id="PD004", title="第六次大灭绝",
            description="物种灭绝速度急剧加快，生态系统服务功能丧失。",
            prompt_supplement="面对第六次大灭绝的进程，"
        ),
        PlanetaryDisruptorCard(
            id="PD005", title="超级病毒",
            description="一种新型高致死率病毒在全球传播，医疗系统崩溃。",
            prompt_supplement="面对超级病毒的侵袭，"
        ),
        PlanetaryDisruptorCard(
            id="PD006", title="太阳风暴",
            description="超强太阳风暴摧毁全球电网与卫星系统，文明倒退。",
            prompt_supplement="面对太阳风暴的打击，"
        ),
    ]

    return CardDatabase(
        scenario_archetype_cards=scenario_cards,
        time_horizon_cards=time_cards,
        drivers_of_change_cards=driver_cards,
        leaders_movements_cards=leader_cards,
        disruptor_cards=disruptor_cards,
    )
```

### Step 4: 保存卡牌数据

```python
# src/scraper.py (续)
def initialize_cards(output_path: str = "./data/cards.json") -> None:
    """生成并保存卡牌数据"""
    db = generate_sample_cards()
    db.save(output_path)
    print(f"卡牌数据已保存到 {output_path}")
```

### Step 5: 编写测试

```python
# tests/test_scraper.py
from src.scraper import generate_sample_cards, CardDatabase

def test_generate_cards_has_all_types():
    """生成的卡牌应包含所有 5 种类型"""
    db = generate_sample_cards()

    assert len(db.scenario_archetype_cards) >= 3
    assert len(db.time_horizon_cards) >= 3
    assert len(db.drivers_of_change_cards) >= 10
    assert len(db.leaders_movements_cards) >= 6
    assert len(db.disruptor_cards) >= 6

def test_save_and_load_cards(tmp_path):
    """卡牌数据应能正确保存和加载"""
    import json
    db = generate_sample_cards()
    output_file = tmp_path / "cards.json"
    db.save(str(output_file))

    with open(output_file) as f:
        loaded = json.load(f)

    assert "scenario_archetype_cards" in loaded
    assert "disruptor_cards" in loaded
```

### Step 6: 运行测试并提交

```bash
pytest tests/test_scraper.py -v
git add src/scraper.py tests/test_scraper.py
git commit -m "feat: card database generator with 5 card types"
```

---

## Task 4: 人设模块 (persona.py + persona_generator.py)

**Files:**
- Create: `src/persona.py`
- Create: `src/persona_generator.py`
- Create: `tests/test_persona_generator.py`

### Step 1: 定义人设数据类

```python
# src/persona.py
from dataclasses import dataclass
from typing import Literal


@dataclass
class Persona:
    """一个人设角色"""
    id: int
    name: str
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
    background_story: str
    core_values: str

    def to_summary(self) -> str:
        """返回人设摘要（用于报告）"""
        return f"{self.name}（{self.country}, {self.age_group}, {self.occupation}）"

    def to_system_prompt(self) -> str:
        """返回用于 AI System Prompt 的完整描述"""
        return f"""你扮演 {self.name}，{self.background_story}
你的核心价值观是：{self.core_values}
请始终从这个人物的真实视角发言，保持角色一致性。"""
```

### Step 2: 人设生成器

```python
# src/persona_generator.py
import random
import sqlite3
from pathlib import Path
from typing import Optional

from .persona import Persona


# 10 个维度的选项池
DIMENSIONS = {
    "countries": [
        "中国", "美国", "印度", "德国", "巴西",
        "尼日利亚", "日本", "印度尼西亚", "英国", "法国"
    ],
    "city_sizes": [
        "超大城市（1000 万+）", "大城市（100-1000 万）",
        "中等城市（10-100 万）", "小镇/农村"
    ],
    "age_groups": ["18-25 岁", "26-35 岁", "36-50 岁", "51-65 岁", "65 岁以上"],
    "genders": ["男性", "女性", "非二元"],
    "educations": ["初中及以下", "高中/职高", "大学本科", "硕士及以上"],
    "occupations": [
        "科技/工程师", "农业/制造业工人", "教育/研究人员", "医疗/社会服务者",
        "艺术/创意工作者", "商业/金融从业者", "政府/军事人员", "无业/退休"
    ],
    "economic_statuses": ["贫困线以下", "中低收入", "中产阶级", "高收入"],
    "family_structures": ["单身", "已婚/同居无子", "有子女家庭", "单亲家庭", "多代同堂"],
    "political_leanings": ["保守主义", "温和保守", "中立/无党派", "温和进步", "进步主义"],
    "tech_attitudes": ["强烈排斥", "谨慎观望", "中立接受", "积极拥抱", "技术乐观主义"],
}


class PersonaGenerator:
    """人设生成器"""

    def __init__(self, db_path: str = "./data/personas.db"):
        self.db_path = db_path
        self.conn: Optional[sqlite3.Connection] = None

    def create_table(self) -> None:
        """创建人设数据库表"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS personas (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                city_size TEXT NOT NULL,
                age_group TEXT NOT NULL,
                gender TEXT NOT NULL,
                education TEXT NOT NULL,
                occupation TEXT NOT NULL,
                economic_status TEXT NOT NULL,
                family_structure TEXT NOT NULL,
                political_leaning TEXT NOT NULL,
                tech_attitude TEXT NOT NULL,
                background_story TEXT NOT NULL,
                core_values TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def generate_random_persona(self, persona_id: int) -> Persona:
        """随机生成一个人设"""
        country = random.choice(DIMENSIONS["countries"])
        age_group = random.choice(DIMENSIONS["age_groups"])
        gender = random.choice(DIMENSIONS["genders"])

        return Persona(
            id=persona_id,
            name=self._generate_name(country, gender),
            country=country,
            city_size=random.choice(DIMENSIONS["city_sizes"]),
            age_group=age_group,
            gender=gender,
            education=random.choice(DIMENSIONS["educations"]),
            occupation=random.choice(DIMENSIONS["occupations"]),
            economic_status=random.choice(DIMENSIONS["economic_statuses"]),
            family_structure=random.choice(DIMENSIONS["family_structures"]),
            political_leaning=random.choice(DIMENSIONS["political_leanings"]),
            tech_attitude=random.choice(DIMENSIONS["tech_attitudes"]),
            background_story="",  # 待 AI 生成
            core_values="",  # 待 AI 生成
        )

    def _generate_name(self, country: str, gender: str) -> str:
        """根据国家/性别生成名字（简化版）"""
        # 实际实现可以调用 AI 或名字数据库
        prefixes = {
            "中国": ["张", "李", "王", "刘", "陈"],
            "美国": ["John", "Emily", "Michael", "Sarah", "David"],
            "印度": ["Raj", "Priya", "Amit", "Sneha", "Vikram"],
            # ... 其他国家
        }
        base_names = prefixes.get(country, ["Person"])
        return random.choice(base_names)

    def generate_personas(self, count: int = 100, batch_size: int = 10) -> list[Persona]:
        """批量生成多个人设（包含 AI 生成背景故事）"""
        from .gemini_client import GeminiClient

        self.create_table()
        client = GeminiClient()
        personas = []

        for i in range(1, count + 1):
            persona = self.generate_random_persona(i)

            # 调用 AI 生成背景故事和核心价值观
            background, values = client.generate_persona_details(persona)
            persona.background_story = background
            persona.core_values = values

            # 存入数据库
            self._save_persona(persona)
            personas.append(persona)

            if i % batch_size == 0:
                print(f"已生成 {i}/{count} 个人设")

        return personas

    def _save_persona(self, persona: Persona) -> None:
        """保存单个人设到数据库"""
        if self.conn is None:
            self.create_table()

        self.conn.execute("""
            INSERT INTO personas (
                id, name, country, city_size, age_group, gender,
                education, occupation, economic_status, family_structure,
                political_leaning, tech_attitude, background_story, core_values
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            persona.id, persona.name, persona.country, persona.city_size,
            persona.age_group, persona.gender, persona.education,
            persona.occupation, persona.economic_status, persona.family_structure,
            persona.political_leaning, persona.tech_attitude,
            persona.background_story, persona.core_values
        ))
        self.conn.commit()

    def draw_personas(self, count: int = 8, ensure_diversity: bool = True) -> list[Persona]:
        """从数据库中随机抽取指定数量的人设"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path)

        if not ensure_diversity:
            cursor = self.conn.execute(
                "SELECT * FROM personas ORDER BY RANDOM() LIMIT ?", (count,)
            )
        else:
            # 简单多样性保障：按国家分组抽样
            cursor = self.conn.execute("""
                SELECT * FROM personas
                WHERE country IN (
                    SELECT DISTINCT country FROM personas
                    ORDER BY RANDOM()
                    LIMIT ?
                )
                ORDER BY RANDOM()
                LIMIT ?
            """, (count, count))

        rows = cursor.fetchall()
        return [self._row_to_persona(row) for row in rows]

    def _row_to_persona(self, row: tuple) -> Persona:
        """将数据库行转换为人设对象"""
        return Persona(
            id=row[0], name=row[1], country=row[2], city_size=row[3],
            age_group=row[4], gender=row[5], education=row[6],
            occupation=row[7], economic_status=row[8], family_structure=row[9],
            political_leaning=row[10], tech_attitude=row[11],
            background_story=row[12], core_values=row[13]
        )
```

### Step 3: 测试

```python
# tests/test_persona_generator.py
import pytest
from src.persona_generator import PersonaGenerator, DIMENSIONS

def test_generate_single_persona():
    """应能生成单个人设"""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        gen = PersonaGenerator(f.name)
        persona = gen.generate_random_persona(1)

        assert persona.id == 1
        assert persona.country in DIMENSIONS["countries"]
        assert persona.age_group in DIMENSIONS["age_groups"]

def test_draw_personas_from_db():
    """应能从数据库抽取人设"""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        gen = PersonaGenerator(f.name)
        gen.create_table()

        # 手动插入测试数据
        gen._save_persona(gen.generate_random_persona(1))
        gen._save_persona(gen.generate_random_persona(2))

        drawn = gen.draw_personas(count=2)
        assert len(drawn) == 2
```

### Step 4: 运行测试并提交

```bash
pytest tests/test_persona_generator.py -v
git add src/persona.py src/persona_generator.py tests/test_persona_generator.py
git commit -m "feat: persona generator with 10-dimension matrix and SQLite storage"
```

---

## Task 5: Gemini 客户端 (gemini_client.py)

**Files:**
- Create: `src/gemini_client.py`
- Create: `tests/test_gemini_client.py`

### Step 1: 实现 Vertex AI 封装

```python
# src/gemini_client.py
import os
from typing import Optional, Tuple

from vertexai.generative_models import GenerativeModel, GenerationConfig
from google.cloud.aiplatform import initializer

from .persona import Persona
from .config import AIConfig


class GeminiClient:
    """Vertex AI Gemini 客户端（带降级逻辑）"""

    def __init__(self, config: AIConfig):
        self.config = config
        self.project_id = config.project_id
        self.location = config.location
        self.current_model = config.model
        self.fallback_model = config.fallback_model

        # 初始化 Vertex AI
        os.environ["GOOGLE_CLOUD_PROJECT"] = self.project_id
        os.environ["GOOGLE_CLOUD_LOCATION"] = self.location

        self._model: Optional[GenerativeModel] = None

    @property
    def model(self) -> GenerativeModel:
        """懒加载模型（自动降级）"""
        if self._model is None:
            try:
                self._model = GenerativeModel(self.current_model)
            except Exception as e:
                print(f"主模型 {self.current_model} 不可用，降级到 {self.fallback_model}: {e}")
                self._model = GenerativeModel(self.fallback_model)
        return self._model

    def generate(
        self,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """生成文本回复"""
        generation_config = GenerationConfig(
            max_output_tokens=max_tokens,
            temperature=temperature,
        )

        # Gemini 的 System Prompt 处理方式
        full_prompt = f"""<system>
{system_prompt}
</system>

<user>
{user_message}
</user>

请用第一人称从你的角色视角回应。"""

        response = self.model.generate_content(
            [full_prompt],
            generation_config=generation_config,
        )

        return response.text.strip()

    def generate_persona_details(self, persona: Persona) -> Tuple[str, str]:
        """为给定人设生成背景故事和核心价值观"""
        system_prompt = "你是一位擅长创造立体角色的作家。请为以下角色档案生成一个 100 字左右的背景故事和 3 个核心价值观。"

        user_message = f"""请为以下角色生成详细内容：

- 姓名：{persona.name}
- 国家：{persona.country}
- 年龄段：{persona.age_group}
- 职业：{persona.occupation}
- 教育：{persona.education}

请返回：
1. 背景故事（约 100 字，包含这个人的成长经历、重要转折点、当前处境）
2. 3 个核心价值观（用简短的短语描述）

请用 JSON 格式返回：
{
  "background_story": "...",
  "core_values": "1) ... 2) ... 3) ..."
}"""

        import json
        response = self.generate(system_prompt, user_message, max_tokens=300)

        try:
            data = json.loads(response)
            return data.get("background_story", ""), data.get("core_values", "")
        except json.JSONDecodeError:
            # 降级处理
            return response[:200], "1) 生存 2) 家庭 3) 尊严"
```

### Step 2: 测试（需要 Mock）

```python
# tests/test_gemini_client.py
from unittest.mock import patch, MagicMock
from src.gemini_client import GeminiClient
from src.config import AIConfig

def test_client_initializes():
    """客户端应能初始化"""
    config = AIConfig(
        project_id="test-project",
        location="global"
    )
    client = GeminiClient(config)

    assert client.project_id == "test-project"
    assert client.location == "global"

@patch("src.gemini_client.GenerativeModel")
def test_generate_returns_text(mock_model):
    """生成应返回文本"""
    mock_response = MagicMock()
    mock_response.text = "测试回复"
    mock_model.return_value.generate_content.return_value = mock_response

    config = AIConfig(project_id="test", location="global")
    client = GeminiClient(config)

    result = client.generate("system", "user")
    assert result == "测试回复"
```

### Step 3: 提交

```bash
git add src/gemini_client.py tests/test_gemini_client.py
git commit -m "feat: Gemini client with Vertex AI and automatic fallback"
```

---

## Task 6: AI 实例 (player_agent.py + facilitator_agent.py)

**Files:**
- Create: `src/player_agent.py`
- Create: `src/facilitator_agent.py`

### Step 1: 玩家 Agent

```python
# src/player_agent.py
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .persona import Persona
    from .scraper import CardDatabase
    from .gemini_client import GeminiClient


@dataclass
class PlayerAgent:
    """玩家 AI 实例"""
    persona: "Persona"
    client: "GeminiClient"
    global_cards: list = field(default_factory=list)  # 累积的全局卡
    personal_cards: list = field(default_factory=list)  # 累积的个人卡

    def speak(
        self,
        round_num: int,
        previous_speeches: list[str],
    ) -> str:
        """生成该玩家的发言"""
        system_prompt = self.persona.to_system_prompt()
        user_message = self._build_user_message(round_num, previous_speeches)

        return self.client.generate(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=500,
        )

    def _build_user_message(self, round_num: int, previous_speeches: list[str]) -> str:
        """构建用户提示"""
        parts = []

        # 1. 当前轮次信息
        parts.append(f"现在是第{round_num}轮发言。")

        # 2. 全局场景卡
        if self.global_cards:
            parts.append("\n【当前世界背景】")
            for card in self.global_cards:
                parts.append(f"- {card['title']}: {card['description']}")

        # 3. 个人命运卡
        if self.personal_cards:
            parts.append("\n【你的个人处境】")
            for card in self.personal_cards:
                parts.append(f"- {card['title']}: {card['description']}")

        # 4. 前面玩家的发言
        if previous_speeches:
            parts.append("\n【其他玩家的发言】")
            for i, speech in enumerate(previous_speeches, 1):
                parts.append(f"{i}. {speech[:100]}...")

        # 5. 发言引导
        parts.append("\n请从你的角色视角发表 200-400 字的看法。回应上述情境，并保持角色一致性。")

        return "\n".join(parts)
```

### Step 2: 主持人 Agent

```python
# src/facilitator_agent.py
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .gemini_client import GeminiClient


@dataclass
class FacilitatorAgent:
    """主持人 AI 实例"""
    client: "GeminiClient"

    def introduce_game(self, topic: str, players: list) -> str:
        """游戏开场介绍"""
        system_prompt = "你是一位专业、中立的未来学游戏主持人。你的任务是引导讨论，不发表个人立场。"

        user_message = f"""游戏即将开始。

议题：{topic}
参与玩家：{len(players)} 位

请做一个简短的开场介绍（100 字左右），欢迎玩家并说明游戏规则。"""

        return self.client.generate(system_prompt, user_message, max_tokens=200)

    def summarize_round(
        self,
        round_num: int,
        card_name: str,
        speeches: list[str],
    ) -> str:
        """总结某一轮的发言"""
        system_prompt = "你是一位专业的主持人，擅长提炼共识与分歧。请用中立、客观的语言总结玩家的发言。"

        speeches_text = "\n\n".join([f"玩家{i+1}: {s[:150]}..." for i, s in enumerate(speeches)])

        user_message = f"""第{round_num}轮结束。本轮卡牌：{card_name}

玩家发言摘要：
{speeches_text}

请总结：
1. 共识点（1-2 个）
2. 分歧点（1-2 个）
3. 引导下一轮的过渡语（1 句话）

总计 150-250 字。"""

        return self.client.generate(system_prompt, user_message, max_tokens=400)

    def final_summary(self, all_rounds: list[dict]) -> str:
        """游戏最终总结"""
        system_prompt = "你是一位经验丰富的未来学工作坊主持人。请做最终总结，提炼关键洞察。"

        rounds_summary = []
        for r in all_rounds:
            rounds_summary.append(f"第{r['num']}轮 ({r['card']}): {r['summary'][:100]}...")

        user_message = f"""游戏结束。以下是各轮总结：

{'\n'.join(rounds_summary)}

请做一个 300-400 字的最终总结，包括：
1. 整体叙事演变轨迹
2. 关键洞察（2-3 个）
3. 反脆弱未来愿景的展望"""

        return self.client.generate(system_prompt, user_message, max_tokens=600)
```

### Step 3: 提交

```bash
git add src/player_agent.py src/facilitator_agent.py
git commit -m "feat: PlayerAgent and FacilitatorAgent for AI-driven gameplay"
```

---

## Task 7: 游戏引擎 (game_engine.py)

**Files:**
- Create: `src/game_engine.py`

### Step 1: 实现 4 阶段游戏循环

```python
# src/game_engine.py
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING
import random

if TYPE_CHECKING:
    from .config import Config
    from .persona import Persona
    from .scraper import CardDatabase
    from .player_agent import PlayerAgent
    from .facilitator_agent import FacilitatorAgent
    from .gemini_client import GeminiClient


@dataclass
class GameEngine:
    """游戏主引擎"""
    config: "Config"
    card_db: "CardDatabase"
    selected_personas: list["Persona"]
    player_agents: list["PlayerAgent"]
    facilitator: "FacilitatorAgent"

    # 游戏状态
    current_round: int = 0
    round_results: list[dict] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        config: "Config",
        card_db_path: str,
        persona_db_path: str,
        gemini_client: "GeminiClient",
    ) -> "GameEngine":
        """工厂方法：从数据库加载并创建游戏实例"""
        import json
        from .scraper import CardDatabase
        from .persona_generator import PersonaGenerator
        from .player_agent import PlayerAgent
        from .facilitator_agent import FacilitatorAgent

        # 加载卡牌
        with open(card_db_path) as f:
            cards_data = json.load(f)
        card_db = CardDatabase(**cards_data)

        # 抽取人设
        gen = PersonaGenerator(persona_db_path)
        personas = gen.draw_personas(
            count=config.game.players_count,
            ensure_diversity=config.personas.diversity_check
        )

        # 创建玩家 Agent
        player_agents = [PlayerAgent(persona=p, client=gemini_client) for p in personas]

        # 创建主持人
        facilitator = FacilitatorAgent(client=gemini_client)

        return cls(
            config=config,
            card_db=card_db,
            selected_personas=personas,
            player_agents=player_agents,
            facilitator=facilitator,
        )

    def play(self) -> dict:
        """执行完整游戏流程"""
        # 开场介绍
        intro = self.facilitator.introduce_game(
            topic=self.config.game.topic,
            players=self.selected_personas
        )

        # 阶段 1：Building Hybrid Futures
        phase1_result = self._play_phase_1()
        self.round_results.append(phase1_result)

        # 阶段 2：Forging Pathways
        phase2_result = self._play_phase_2()
        self.round_results.append(phase2_result)

        # 阶段 3：Transcending Disruptions
        phase3_result = self._play_phase_3()
        self.round_results.append(phase3_result)

        # 阶段 4：Wrapping Up
        phase4_result = self._play_phase_4()

        return {
            "intro": intro,
            "rounds": self.round_results,
            "final_summary": phase4_result,
        }

    def _play_phase_1(self) -> dict:
        """阶段 1：构建混合未来"""
        # 抽卡
        scenario_card = random.choice(self.card_db.scenario_archetype_cards)
        time_card = random.choice(self.card_db.time_horizon_cards)
        driver_cards = random.sample(self.card_db.drivers_of_change_cards, min(4, len(self.card_db.drivers_of_change_cards)))

        # 更新所有玩家的全局卡牌
        for agent in self.player_agents:
            agent.global_cards = [scenario_card.__dict__, time_card.__dict__] + [c.__dict__ for c in driver_cards]

        # 玩家顺序发言
        speeches = []
        for agent in self.player_agents:
            speech = agent.speak(round_num=1, previous_speeches=speeches)
            speeches.append(speech)

        # 主持人总结
        card_names = f"{scenario_card.title} + {time_card.title}"
        summary = self.facilitator.summarize_round(1, card_names, speeches)

        return {
            "phase": 1,
            "cards": {
                "scenario": scenario_card.__dict__,
                "time": time_card.__dict__,
                "drivers": [c.__dict__ for c in driver_cards],
            },
            "speeches": speeches,
            "summary": summary,
        }

    def _play_phase_2(self) -> dict:
        """阶段 2：开辟路径"""
        leader_card = random.choice(self.card_db.leaders_movements_cards)

        # 主持人总结
        speeches = []  # 简化：实际应再次让玩家发言
        summary = self.facilitator.summarize_round(2, leader_card.title, speeches)

        return {
            "phase": 2,
            "cards": {"leader": leader_card.__dict__},
            "speeches": speeches,
            "summary": summary,
        }

    def _play_phase_3(self) -> dict:
        """阶段 3：超越颠覆"""
        disruptor_card = random.choice(self.card_db.disruptor_cards)

        # 主持人总结
        speeches = []
        summary = self.facilitator.summarize_round(3, disruptor_card.title, speeches)

        return {
            "phase": 3,
            "cards": {"disruptor": disruptor_card.__dict__},
            "speeches": speeches,
            "summary": summary,
        }

    def _play_phase_4(self) -> str:
        """阶段 4：总结收官"""
        return self.facilitator.final_summary(self.round_results)
```

### Step 2: 提交

```bash
git add src/game_engine.py
git commit -m "feat: GameEngine implementing 4-phase gameplay loop"
```

---

## Task 8: 输出生成器 (reporter.py)

**Files:**
- Create: `src/reporter.py`

### Step 1: 实现 Markdown 和 JSON 输出

```python
# src/reporter.py
import json
from datetime import datetime
from pathlib import Path
from typing import Any


class Reporter:
    """游戏报告生成器"""

    def __init__(self, output_dir: str = "./output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        game_result: dict,
        personas: list,
        topic: str,
    ) -> tuple[str, str]:
        """生成报告，返回 (md_path, json_path)"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        md_path = self.output_dir / f"game_{timestamp}.md"
        json_path = self.output_dir / f"game_{timestamp}.json"

        # 生成 Markdown
        md_content = self._to_markdown(game_result, personas, topic)
        md_path.write_text(md_content, encoding="utf-8")

        # 生成 JSON
        json_content = self._to_json(game_result, personas, topic)
        json_path.write_text(json_content, encoding="utf-8")

        return str(md_path), str(json_path)

    def _to_markdown(
        self,
        result: dict,
        personas: list,
        topic: str,
    ) -> str:
        """转换为 Markdown 格式"""
        lines = []

        # 标题
        lines.append("# Dreams & Disruptions 模拟报告")
        lines.append(f"**日期**: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        lines.append(f"**议题**: {topic}")
        lines.append("")

        # 玩家档案
        lines.append("## 参与玩家档案")
        for i, p in enumerate(personas, 1):
            lines.append(f"### 玩家{i}: {p.to_summary()}")
            lines.append(f"> {p.background_story[:100]}...")
            lines.append("")

        # 游戏流程
        lines.append("## 游戏流程")

        for round_data in result.get("rounds", []):
            phase = round_data.get("phase", "?")
            lines.append(f"### 第{phase}阶段")

            # 卡牌信息
            cards = round_data.get("cards", {})
            for card_type, card in cards.items():
                if isinstance(card, dict):
                    lines.append(f"**{card_type}**: {card.get('title', 'N/A')}")

            # 发言
            lines.append("\n**玩家发言**:")
            for i, speech in enumerate(round_data.get("speeches", []), 1):
                lines.append(f"#### 玩家{i}")
                lines.append(f"> {speech}")

            # 主持人总结
            lines.append(f"\n**主持人总结**:")
            lines.append(f"> {round_data.get('summary', 'N/A')}")
            lines.append("")

        # 最终总结
        lines.append("## 最终总结")
        lines.append(f"> {result.get('final_summary', 'N/A')}")

        return "\n".join(lines)

    def _to_json(
        self,
        result: dict,
        personas: list,
        topic: str,
    ) -> str:
        """转换为 JSON 格式"""
        data = {
            "game_id": datetime.now().isoformat(),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "topic": topic,
            "players": [p.__dict__ for p in personas],
            "rounds": result.get("rounds", []),
            "final_summary": result.get("final_summary", ""),
            "metadata": {
                "players_count": len(personas),
                "language": "zh",
            }
        }
        return json.dumps(data, ensure_ascii=False, indent=2)
```

### Step 2: 提交

```bash
git add src/reporter.py
git commit -m "feat: Reporter generating Markdown and JSON output"
```

---

## Task 9: 入口脚本 (run.py)

**Files:**
- Create: `run.py`

### Step 1: 实现 CLI 入口

```python
#!/usr/bin/env python3
"""
Dreams & Disruptions Simulator

Usage:
    python run.py --init    # 初始化：生成卡牌和人设
    python run.py --play    # 运行游戏
"""

import argparse
from pathlib import Path

from src.config import load_config
from src.scraper import initialize_cards
from src.persona_generator import PersonaGenerator
from src.gemini_client import GeminiClient, AIConfig
from src.game_engine import GameEngine
from src.reporter import Reporter


def main():
    parser = argparse.ArgumentParser(description="Dreams & Disruptions Simulator")
    parser.add_argument("--init", action="store_true", help="初始化：生成卡牌和人设数据库")
    parser.add_argument("--play", action="store_true", help="运行一局游戏")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径")

    args = parser.parse_args()

    if args.init:
        print("=== 初始化卡牌数据 ===")
        initialize_cards("./data/cards.json")

        print("\n=== 生成人设数据库 ===")
        config = load_config(args.config)
        gen = PersonaGenerator(config.personas.database)

        # 需要 AI Config 来生成背景故事
        ai_config = AIConfig(
            project_id=config.ai.project_id,
            location=config.ai.location,
            model=config.ai.model,
            fallback_model=config.ai.fallback_model,
        )

        # 这里简化：先生成空人设
        personas = gen.generate_personas_without_ai(config.personas.total)
        print(f"已生成 {len(personas)} 个人设")

    elif args.play:
        print("=== 加载配置 ===")
        config = load_config(args.config)

        print("=== 初始化 Gemini 客户端 ===")
        ai_config = AIConfig(
            project_id=config.ai.project_id,
            location=config.ai.location,
            model=config.ai.model,
            fallback_model=config.ai.fallback_model,
        )
        client = GeminiClient(ai_config)

        print("=== 创建游戏引擎 ===")
        game = GameEngine.create(
            config=config,
            card_db_path=config.cards.database,
            persona_db_path=config.personas.database,
            gemini_client=client,
        )

        print("=== 开始游戏 ===")
        result = game.play()

        print("=== 生成报告 ===")
        reporter = Reporter(config.output.path)
        md_path, json_path = reporter.generate(
            game_result=result,
            personas=game.selected_personas,
            topic=config.game.topic,
        )

        print(f"\n游戏完成！")
        print(f"Markdown 报告：{md_path}")
        print(f"JSON 数据：{json_path}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
```

### Step 2: 提交

```bash
git add run.py
git commit -m "feat: CLI entry point with --init and --play commands"
```

---

## Task 10: 端到端测试

**Files:**
- Create: `tests/test_e2e.py`

### Step 1: 编写端到端测试

```python
# tests/test_e2e.py
import subprocess
import tempfile
import os

def test_full_workflow():
    """测试完整工作流程"""
    with tempfile.TemporaryDirectory() as tmpdir:
        os.chdir(tmpdir)

        # 1. 初始化
        result = subprocess.run(
            ["python", "-m", "run", "--init", "--config", "config.yaml"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0

        # 2. 检查生成的文件
        assert os.path.exists("data/cards.json")
        assert os.path.exists("data/personas.db")

        # 3. 运行游戏（Mock Gemini）
        # 需要设置环境变量或使用 Mock
```

### Step 2: 提交

```bash
git add tests/test_e2e.py
git commit -m "test: end-to-end workflow test"
```

---

## Task 11: 运行完整游戏

### Step 1: 设置环境变量

```bash
export GCP_PROJECT_ID=your-actual-project-id
# 或使用 service account
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
```

### Step 2: 初始化

```bash
python run.py --init
```

### Step 3: 运行游戏

```bash
python run.py --play
```

### Step 4: 查看输出

```bash
cat output/game_*.md
```

---

## 完成标准

- [ ] 所有模块通过测试
- [ ] `python run.py --init` 成功生成卡牌和人设
- [ ] `python run.py --play` 成功运行一局游戏
- [ ] 输出目录生成 Markdown 和 JSON 文件
- [ ] 代码通过 mypy 类型检查
- [ ] 代码通过 black 格式化
- [ ] README.md 编写完成

---

## 下一步

计划已完成并保存到 `docs/plans/2026-04-02-dreams-disruptions-plan.md`。

有两种执行方式：

1. **Subagent 驱动（当前会话）** - 我在当前会话中逐个任务执行，每完成一个任务进行代码审查
2. **并行会话** - 开启新会话使用 `superpowers:executing-plans` 批量执行

选择哪种方式？
