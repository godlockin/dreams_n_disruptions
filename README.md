# Dreams & Disruptions Simulator

桌游《Dreams & Disruptions》的 Python 模拟器。使用 AI 生成多元化人角色，模拟不同背景的人群对 AI 议题的讨论。

## 功能特点

- **AI 生成议题** - 每次游戏前调用 AI 根据当前时事生成独特的讨论议题
- **多元化人** - 从 110+ 预设人设中抽取，支持 14 种职业、6 个年龄段、多国别
- **名人召唤** - 支持召唤历史人物和名人参与讨论（如马云、特朗普、秦始皇等）
- **别名匹配** - 支持昵称搜索（如 `川普` → `Trump`，`佛祖` → `释迦牟尼`）
- **多 AI 提供商** - 支持 Vertex AI (Gemini)、Anthropic Claude、Mock AI

## 快速开始

### 安装

```bash
# 安装 uv (如果尚未安装)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 安装依赖
uv sync

# 激活虚拟环境
source .venv/bin/activate
```

### 配置 AI

#### Vertex AI (Gemini) - 默认

```bash
# 设置 GCP 项目和服务账号
export GCP_PROJECT_ID=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=$(pwd)/gcp-auth.json
```

#### Anthropic Claude

```bash
export ANTHROPIC_API_KEY=your-api-key
```

### 运行游戏

```bash
# 基础运行（8 个随机人设）
python main.py

# 指定 AI 提供商
python main.py --provider mock      # Mock AI (测试用)
python main.py --provider vertexai  # Vertex AI (默认)
python main.py --provider anthropic # Anthropic Claude

# 召唤名人参与
python main.py --custom 马云 特朗普 秦始皇

# 指定议题
python main.py --topic "AI 会取代人类工作吗？"

# 筛选人设
python main.py --personas 10 \
  --age-group 26-35 岁 36-50 岁 \
  --education 大学本科 \
  --gender 男 \
  --country-exclude 美国
```

## CLI 参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--provider` | AI 提供商 (`vertexai`/`anthropic`/`mock`) | config.yaml |
| `--personas` | 参与人设数量 | 8 |
| `--custom` | 召唤特定名人（支持别名） | - |
| `--topic` | 自定义议题 | AI 生成 |
| `--skip-topic-generation` | 使用 config.yaml 中的议题 | - |
| `--age-group` | 筛选年龄段 | - |
| `--education` | 筛选教育水平 | - |
| `--gender` | 筛选性别 | - |
| `--country-exclude` | 排除国家 | - |
| `--more` | 偏好职业关键词 | - |
| `--fewer` | 排除职业关键词 | - |
| `--output` | 输出目录 | ./output |

## 名人别名支持

系统内置别名映射，支持昵称搜索：

| 别名 | 解析为 |
|------|--------|
| 川普、特朗普、懂王 | Trump |
| 毛主席、润之 | 毛泽东 |
| 马斯克、Elon、马老板 | Musk |
| 佛祖、如来、佛陀 | 释迦牟尼 |
| 太上老君 | 道德天尊 |
| Jack Ma | 马云 |

## 输出文件

- `output/game_YYYYMMDD_HHMMSS.md` - Markdown 格式完整报告
- `output/game_YYYYMMDD_HHMMSS.json` - JSON 结构化数据

## 项目结构

```
.
├── main.py                 # CLI 入口
├── run.py                  # 简化运行脚本
├── config.yaml             # 配置文件
├── src/
│   ├── ai_provider/        # AI 提供商实现
│   │   ├── base.py
│   │   ├── vertex_ai.py
│   │   ├── anthropic_api.py
│   │   └── mock_ai.py
│   ├── card.py             # 卡牌系统
│   ├── config.py           # 配置加载
│   ├── game_engine.py      # 游戏引擎
│   ├── persona.py          # 人设数据类
│   ├── persona_factory.py  # 人设生成
│   ├── persona_repository.py # 人设存储/检索
│   └── reporter.py         # 报告生成
├── data/
│   ├── cards.json          # 卡牌数据库
│   ├── personas.db         # 人设数据库
│   └── rules/              # 游戏规则文档
├── scripts/                # 辅助脚本
├── tests/                  # 单元测试
└── output/                 # 游戏输出
```

## 开发

```bash
# 运行测试
uv run pytest

# 代码格式化
uv run black src/ tests/
uv run ruff check src/ tests/

# 类型检查
uv run mypy src/
```

## 示例

### 帝王局
```bash
python main.py --provider vertexai \
  --custom 秦始皇 项羽 曹操 诸葛亮 朱元璋 成吉思汗 \
  --personas 8 \
  --topic "当 AI 技术可以完美复刻古代帝王的决策智慧，我们是否应该让历史伟人'参与'现代国家治理？"
```

### 商业巨头局
```bash
python main.py --custom 马云 马斯克 巴菲特 坎普拉德 \
  --topic "AI 时代，企业家的价值何在？"
```
