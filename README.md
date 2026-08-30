# Minimal Agent

一个不依赖 Agent 框架、手写模型循环、工具调用、会话和追踪的最小 Agent
Runtime。当前版本已经完成联网版第一阶段，并提供千问命令行入口。

## 当前进度

当前实现包含：

- `AgentRuntime.run(user_id, session_id, user_input)` 模型循环，以及可选的
  `on_answer_chunk` 流式回答回调。
- 严格的 `tool_call` / `final` JSON 输出协议和一次协议修正机会。
- ToolRegistry 注册、Schema 导出、调用参数校验和统一结果封装。
- calculator、博查 Web Search 和高德实时天气三个工具。
- 基于 DashScope OpenAI 兼容接口、支持流式响应的 `QwenLLM` Adapter。
- 离线测试使用的 `ScriptedLLM` Adapter。
- 按 `(user_id, session_id)` 隔离的内存 Session。
- Context 最近消息截断、最大步骤保护和内存 Trace。
- 单次查询与多轮交互 CLI。

```text
用户输入
  → AgentRuntime 加载 Session、构建 Context
  → QwenLLM 流式返回 final 或 tool_call
  → ToolRegistry 校验并执行工具
  → ToolResult 写回 Session 后继续模型循环
  → 保存最终回答和完整 Trace
```

## 快速开始

项目要求 Python 3.12 或更高版本。首次运行先安装：

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
```

复制环境变量模板并填写三个 API Key：

```bash
cp .env.example .env
```

```dotenv
DASHSCOPE_API_KEY=your-dashscope-api-key
QWEN_MODEL=qwen-plus
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
BOCHA_API_KEY=your-bocha-api-key
AMAP_API_KEY=your-amap-api-key
```

`.env` 已被 Git 忽略，不要把真实密钥提交到仓库。`QWEN_MODEL` 和
`DASHSCOPE_BASE_URL` 可以省略，代码会使用模板中的默认值。

## 运行 Agent

### 安装命令入口

在项目根目录中执行 editable 安装后，当前 Python 环境会生成
`minimal-agent` 命令。使用 Conda 环境时：

```bash
conda activate mini_agent312
cd /Users/pc/Documents/mini-agent
python -m pip install -e '.[test]'
minimal-agent --help
```

如果修改了 `pyproject.toml` 中的依赖或 `[project.scripts]`，需要重新
执行 `python -m pip install -e '.[test]'` 刷新安装元数据。源码的普通修改
不需要重新安装。

### 单次查询

```bash
minimal-agent "搜索 Python 最新版本，并计算 12 * 34，再查询杭州天气"
```

也可以不依赖已安装的命令名：

```bash
python -m minimal_agent.cli "帮我计算 (1 + 2) * 3"
```

### 交互模式

不传问题时进入交互模式，同一进程中的消息会保存在同一个内存 Session：

```bash
minimal-agent
```

输入 `exit` 或 `quit` 退出。

### 命令参数

```text
minimal-agent [-h] [--user-id USER_ID] [--session-id SESSION_ID]
              [--max-steps MAX_STEPS] [query ...]
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `query` | 无 | 要提问的内容；省略时进入交互模式 |
| `--user-id` | `cli-user` | 当前用户标识 |
| `--session-id` | `cli-session` | 当前会话标识 |
| `--max-steps` | `8` | 单次运行允许的最大 Agent 循环步数，必须大于等于 1 |
| `-h`, `--help` | - | 显示帮助信息 |

组合使用示例：

```bash
minimal-agent --user-id user-a --session-id window-1 --max-steps 8 \
  "搜索 Python 最新版本"
```

Session 只保存在当前进程内；退出程序后不会持久化。达到 `max_steps` 时 Runtime
会受控终止，避免模型持续调用工具。最终回答会逐段打印；工具调用协议和参数
仍在 Runtime 内部处理，不会作为 JSON 输出给用户。

## 工具

默认注册表包含：

| 工具 | 参数 | 实现 |
|---|---|---|
| `calculator` | `expression` | AST 白名单四则运算，不使用 `eval()` |
| `search` | `query` | 博查 Web Search |
| `weather` | `city` | 高德地理编码后查询实时天气 |

### API 工具注册表

在项目根目录的 `.env` 中配置密钥：

```dotenv
BOCHA_API_KEY=your-bocha-api-key
AMAP_API_KEY=your-amap-api-key
```

默认注册表会在创建时读取环境变量和 `.env`，search 与 weather 直接调用 API：

```python
from minimal_agent.tools import create_default_registry

registry = create_default_registry()
```

`search` 使用博查 Web Search；`weather` 先通过高德地理编码取得 adcode，再
查询实况天气。也可以使用 `create_api_registry()` 显式传入两种密钥。

如果 BOCHA/AMAP Key 为空或供应商返回认证失败，Runtime 不会反复调用工具，
而是立即返回：

```text
搜索工具当前无法使用，请检查 API 配置后重试。
天气工具当前无法使用，请检查 API 配置后重试。
```

两个工具可以直接联网运行：

```bash
python -m minimal_agent.tools.search "Python 官方文档"
python -m minimal_agent.tools.weather "北京"
```

### 单独运行 calculator

calculator 的 `main()` 可以直接验证一个表达式：

```bash
python -m minimal_agent.tools.calculator "(1 + 2) * 3"
```

输出：

```text
9
```

## 测试与验收

普通测试完全离线，不会调用千问、博查或高德：

```bash
python -m pytest tests/unit -q
python -m pytest tests/integration/test_phase_1_runtime.py -q
python -m pytest -q
python -m compileall -q src
```

当前版本的验收结果：

```text
单元测试：102 passed
第一阶段集成测试：2 passed
完整测试：106 passed, 1 skipped
compileall：通过
```

唯一默认跳过的是联网冒烟测试。确认 `.env` 中的 Key 有效后可显式运行：

```bash
RUN_LIVE_API_TESTS=1 python -m pytest \
  tests/integration/test_default_tool_registry.py -k live -q
```

## 当前边界

- Session 和 Trace 仅保存在内存中，进程退出后丢失。
- 暂不包含 SQLite、Context 摘要压缩和并行工具。
- `MultiToolClient` 保留为原生 function-calling 单轮示例；主入口使用
  `AgentRuntime` 的 JSON 决策协议和多步骤循环。

实现细则见 [`docs/phase-1-implementation.md`](docs/phase-1-implementation.md)，
架构与工作流见 [`docs/architecture.md`](docs/architecture.md) 和
[`docs/workflow.md`](docs/workflow.md)。原始第一阶段文档以离线工具为基线，当前
版本已按后续决策切换为联网 search/weather；Runtime 集成测试仍使用确定性
Adapter，保证测试可离线复现。
