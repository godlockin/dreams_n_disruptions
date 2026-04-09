# Dreams & Disruptions Simulator

桌游《Dreams & Disruptions》的 Python 模拟器。使用 AI 生成多元化人角色，模拟不同背景的人群对 AI 议题的讨论。

## 功能特点

- **AI 生成议题** - 每次游戏前调用 AI 根据当前时事生成独特的讨论议题
- **多元化人** - 从 110+ 预设人设中抽取，支持 14 种职业、6 个年龄段、多国别
- **名人召唤** - 支持召唤历史人物和名人参与讨论（如马云、特朗普、秦始皇等）
- **别名匹配** - 支持昵称搜索（如 `川普` → `Trump`，`佛祖` → `释迦牟尼`）
- **多 AI 提供商** - 支持 Vertex AI (Gemini)、Anthropic Claude、OpenRouter、智谱（Zhipu）、Mock AI
- **多任务多模型** - 同时配置多个 Provider 与多档位模型，按任务阶段分配模型组，并支持组内降级/投票；支持专家点评后台生成不阻断主流程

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

项目会自动加载项目根目录的 `.env`（如果存在），推荐从 `.env.example` 复制一份再填入 key。

#### Vertex AI (Gemini) - 默认

```bash
# 设置 GCP 项目和服务账号
export GCP_PROJECT_ID=your-project-id
export GOOGLE_APPLICATION_CREDENTIALS=$(pwd)/gcp-auth.json
```

也可以使用 ADC（Application Default Credentials）：

```bash
gcloud auth application-default login
```

#### Anthropic Claude

```bash
export ANTHROPIC_API_KEY=your-api-key
```

#### OpenRouter

```bash
export OPENROUTER_API_KEY=your-openrouter-api-key
```

#### 智谱（Zhipu）

```bash
export ZHIPU_API_KEY=your-zhipu-api-key
```

### 初始化人设数据库

首次使用需要生成人设数据到数据库：

```bash
# 批量生成随机人设（默认 100 个）
python scripts/generate_personas.py

# 指定生成数量
python scripts/generate_personas.py --count 200

# 指定 AI 提供商
python scripts/generate_personas.py --provider mock      # Mock AI (测试)
python scripts/generate_personas.py --provider vertexai  # Vertex AI
python scripts/generate_personas.py --provider anthropic # Anthropic
python scripts/generate_personas.py --provider openrouter # OpenRouter
python scripts/generate_personas.py --provider zhipu      # 智谱
```

### 添加自定义名人

使用交互式脚本添加特定名人或角色，支持审核和重新生成：

```bash
# 生成名人（交互式审核）
python scripts/simulate_persona.py --name "马云"

# 使用真实 AI API 生成名人
python scripts/simulate_persona.py --name "马斯克" --provider vertexai

# 根据描述生成普通人
python scripts/simulate_persona.py --prompt "一个 35 岁的单身母亲，在科技公司工作"

# 指定完整信息生成
python scripts/simulate_persona.py --name "张三" --country "中国" --occupation "医生"

# 保存到 custom_personas 表（用于 --custom 召唤）
python scripts/simulate_persona.py --name "秦始皇" --custom
```

如果你要一次性确保一批名人都在库里（不存在则自动生成并写入 `custom_personas`），用：

```bash
PYTHONPATH=. python scripts/ensure_custom_personas.py \
  --provider zhipu \
  --db ./data/personas.db \
  --save-to-custom \
  --create-missing \
  --names 马云 埃隆·马斯克 史蒂夫·乔布斯
```

交互式审核流程：
1. AI 生成名人档案
2. 显示完整信息供审核
3. 选择：`approve` (通过), `regenerate` (重新生成), `edit` (手动编辑), `quit` (退出)
4. 通过后保存到数据库

### 运行游戏

```bash
# 基础运行（8 个随机人设）
python main.py

# 指定 AI 提供商
python main.py --provider mock      # Mock AI (测试用)
python main.py --provider vertexai  # Vertex AI (默认)
python main.py --provider anthropic # Anthropic Claude
python main.py --provider openrouter # OpenRouter
python main.py --provider zhipu      # 智谱
python main.py --provider multi      # 多任务多模型

# 召唤名人参与
python main.py --custom 马云 特朗普 秦始皇

# 指定议题
python main.py --topic "AI 会取代人类工作吗？"

# 固定人设 ID（用于可复现实验/对比）
python main.py --persona-ids 119 107 72 61 --seed 20260408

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
| `--provider` | AI 提供商 (`vertexai`/`anthropic`/`openrouter`/`zhipu`/`multi`/`mock`) | config.yaml |
| `--personas` | 参与人设数量 | 8 |
| `--persona-ids` | 固定人设 ID 列表（覆盖 `--personas` 与筛选条件） | - |
| `--custom` | 召唤特定名人（支持别名） | - |
| `--topic` | 自定义议题 | AI 生成 |
| `--skip-topic-generation` | 使用 config.yaml 中的议题 | - |
| `--seed` | 随机种子（用于卡牌抽取可复现） | - |
| `--enable-expert-commentary` | 启用领域专家点评 | - |
| `--expert-commentary-async` | 专家点评后台进程生成（不阻断主流程） | - |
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
- `output/progress.json` - 运行中进度（每完成一个 Phase 会写入）
- `output/phase_<n>_draft.json` - 每个 Phase 的草稿（运行中实时落盘）
- `output/experts/*.md|*.json` - 专家点评后台生成结果（启用 `--expert-commentary-async` 时）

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
│   │   ├── openrouter_api.py
│   │   ├── zhipu_api.py
│   │   ├── composite.py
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

### 多模型 8 企业家（推荐）
```bash
uv run python main.py --provider multi \
  --enable-expert-commentary --expert-commentary-async \
  --seed 20260408 \
  --custom 马云 埃隆·马斯克 史蒂夫·乔布斯 杰夫·贝佐斯 沃伦·巴菲特 比尔·盖茨 张一鸣 黄峥 \
  --personas 8 \
  --topic "AI可以代替绝大部分人类的工作了，普通人还需要存在吗？" \
  --output ./output/multi_entrepreneurs
```

### 多模型 8 帝王（推荐）
```bash
uv run python main.py --provider multi \
  --enable-expert-commentary --expert-commentary-async \
  --seed 20260408 \
  --custom 秦始皇 汉武帝 唐太宗 成吉思汗 奥古斯都 拿破仑 伊丽莎白一世 彼得大帝 \
  --personas 8 \
  --topic "AI可以代替绝大部分人类的工作了，普通人还需要存在吗？" \
  --output ./output/multi_emperors
```
