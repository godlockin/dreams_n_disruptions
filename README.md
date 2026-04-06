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
uv sync --all-extras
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
