# Minimal Agent

一个不依赖 Agent 框架、手写模型循环的最小 Agent Runtime。项目使用千问完成
模型决策，通过统一注册表调用计算、搜索、天气和 Todo 工具，并使用 SQLite
持久化会话数据。

当前 Runtime 不使用原生多工具调用：模型每轮只能返回一个 `tool_call` 或一个
`final`。如果任务需要多个工具，Runtime 会把本轮工具结果写回会话，再发起下一轮
模型请求，按顺序执行，直到得到最终回答或达到最大步数。

## 功能

- 手写 `AgentRuntime` 模型循环，不依赖 LangChain 等 Agent 框架。
- 严格的 `tool_call` / `final` JSON 协议，协议错误时允许修正一次。
- `ToolRegistry` 负责工具注册、Schema 导出、参数校验和统一结果封装。
- 支持 calculator、博查搜索、高德实时天气和 Session 级 Todo 工具。
- `QwenLLM` 基于 DashScope OpenAI 兼容接口，支持最终回答流式输出。
- SQLite 持久化 Session、原始消息、上下文摘要和 Todo。
- 长会话自动滚动摘要，压缩后的原始消息仍保留在数据库中。
- 同一 Session 在单进程内串行执行，并通过版本号检测并发写入冲突。
- JSONL Trace 追加写入并递归脱敏敏感字段。
- 提供单次查询和交互式命令行入口。

运行流程：

```text
用户输入
  → 获取当前 user_id + session_id 的进程内锁
  → 从 SQLite 加载或创建 Session
  → 必要时压缩上下文并保存摘要
  → 千问返回一个 final 或一个 tool_call
      ├─ final：保存并输出最终回答
      └─ tool_call：校验并执行一个工具
                    → 保存工具结果
                    → 进入下一轮模型请求
```

## 环境要求

- Python 3.12 或更高版本
- 有效的 DashScope API Key
- 使用搜索工具时需要博查 API Key
- 使用天气工具时需要高德 API Key

## 安装

在项目根目录创建虚拟环境并安装：

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
```

安装完成后，当前 Python 环境中会生成 `minimal-agent` 命令。也可以始终通过
`python -m minimal_agent.cli` 运行。

## 配置

复制环境变量模板：

```bash
cp .env.example .env
```

填写需要使用的 API Key：

```dotenv
DASHSCOPE_API_KEY=your-dashscope-api-key
QWEN_MODEL=qwen-plus
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

BOCHA_API_KEY=your-bocha-api-key
AMAP_API_KEY=your-amap-api-key
```

配置说明：

| 变量 | 是否必需 | 说明 |
|---|---|---|
| `DASHSCOPE_API_KEY` | 是 | 千问模型调用凭证 |
| `QWEN_MODEL` | 否 | 模型名称，默认 `qwen-plus` |
| `DASHSCOPE_BASE_URL` | 否 | 默认使用 DashScope OpenAI 兼容地址 |
| `BOCHA_API_KEY` | 使用搜索时 | 博查 Web Search 凭证 |
| `AMAP_API_KEY` | 使用天气时 | 高德地理编码和实况天气凭证 |

`.env` 已被 Git 忽略，不要提交真实密钥。缺少 `DASHSCOPE_API_KEY` 时 CLI 无法
启动；缺少博查或高德 Key 时，仅对应的工具不可用。

## 运行

建议从项目根目录运行，因为 `data/` 使用相对路径创建。

### 单次查询

```bash
minimal-agent "帮我计算 (1 + 2) * 3"
```

需要依次使用多个工具时也可以直接描述完整任务：

```bash
minimal-agent "搜索 Python 最新版本，然后计算 12 * 34"
```

Runtime 会在不同模型轮次中顺序调用所需工具，而不是一次并行调用多个工具。

如果命令入口尚未安装，可以使用：

```bash
PYTHONPATH=src python -m minimal_agent.cli "查询杭州天气"
```

### 交互模式

不传入问题即可进入交互模式：

```bash
minimal-agent
```

输入 `exit` 或 `quit` 退出。CLI 每次启动都会自动生成一个新的 `session_id`；同一
交互窗口内的连续提问复用该 Session，不同窗口的消息和 Todo 默认相互隔离。
需要在重新启动后继续指定会话时，请显式传入 `--session-id`。

为需要后续恢复的会话显式指定标识：

```bash
minimal-agent \
  --user-id user-a \
  --session-id window-1 \
  "继续上次的话题"
```

### 命令参数

```text
minimal-agent [-h] [--user-id USER_ID] [--session-id SESSION_ID]
              [--max-steps MAX_STEPS]
              [query ...]
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `query` | 无 | 本次问题；省略时进入交互模式 |
| `--user-id` | `cli-user` | 用户标识 |
| `--session-id` | 每次启动自动生成 | 会话标识；显式指定时可恢复已有会话 |
| `--max-steps` | `8` | 单次运行的最大模型循环次数，最小为 1 |
| `-h`, `--help` | - | 显示帮助 |

`user_id` 和 `session_id` 共同确定一个会话。不同组合的消息和 Todo 相互隔离。

## 数据库与 Trace

项目使用 Python 内置的 SQLite，不需要安装或启动数据库服务，也不需要配置地址、
端口、用户名和密码。

CLI 首次运行时会自动创建：

```text
data/
├── minimal-agent.db   # Session、消息、摘要和 Todo
└── traces.jsonl       # Runtime 运行事件
```

SQLite 中包含三张业务表：

| 表 | 用途 |
|---|---|
| `sessions` | 会话标识、滚动摘要、摘要游标和并发版本 |
| `messages` | 按顺序保存 user、assistant、tool 原始消息 |
| `todos` | 按 Session 隔离的待办事项和幂等键 |

可以直接查看本地数据：

```bash
sqlite3 data/minimal-agent.db
```

```sql
.headers on
.mode column
.tables

SELECT * FROM sessions;
SELECT sequence, role, content, created_at FROM messages ORDER BY sequence;
SELECT todo_id, content, status FROM todos ORDER BY created_at;
```

数据库使用 WAL 模式，运行时可能出现 `minimal-agent.db-wal` 和
`minimal-agent.db-shm`，它们是 SQLite 的正常辅助文件，不要单独修改或删除。

## 可用工具

CLI 注册以下工具：

| 工具 | 参数 | 说明 |
|---|---|---|
| `calculator` | `expression` | 使用 AST 白名单执行四则运算，不使用 `eval()` |
| `search` | `query` | 调用博查 Web Search |
| `weather` | `city` | 通过高德地理编码后查询实时天气 |
| `todo_add` | `content` | 在当前 Session 新增 Todo，同一步骤重复执行时保持幂等 |
| `todo_list` | `status`，可选 | 按 `pending`、`completed` 或 `all` 查询，默认 `pending` |
| `todo_complete` | `todo_id` | 完成当前 Session 中的指定 Todo |

`create_default_registry()` 只创建 calculator、search 和 weather。CLI 随后向同一个
Registry 注册三个 Todo 工具，并向它们注入当前的 `SQLiteStore`。

```python
from minimal_agent.tools import create_default_registry

registry = create_default_registry()
```

calculator、search 和 weather 也可以单独运行：

```bash
python -m minimal_agent.tools.calculator "(1 + 2) * 3"
python -m minimal_agent.tools.search "Python 官方文档"
python -m minimal_agent.tools.weather "北京"
```

## 在代码中使用 Runtime

CLI 已提供完整组装示例。核心 Runtime 也可以使用自定义 Adapter：

```python
from pathlib import Path

from minimal_agent.llm import QwenLLM
from minimal_agent.runtime import AgentRuntime
from minimal_agent.storage import SQLiteStore
from minimal_agent.tools import create_default_registry, todo_definitions
from minimal_agent.tracing import JsonlTraceSink

store = SQLiteStore(Path("data/minimal-agent.db"))
registry = create_default_registry()
for definition in todo_definitions(store):
    registry.register(definition)

runtime = AgentRuntime(
    llm=QwenLLM.from_env(),
    tools=registry,
    sessions=store,
    trace=JsonlTraceSink(Path("data/traces.jsonl")),
    max_steps=8,
)

result = runtime.run(
    user_id="user-a",
    session_id="session-1",
    user_input="添加一个待办：提交报告",
)
print(result.answer)
```

离线测试可以将 `QwenLLM`、`SQLiteStore` 和 `JsonlTraceSink` 分别替换为项目提供的
`ScriptedLLM`、`MemorySessionStore` 和 `MemoryTraceSink`。

## 测试

普通测试完全离线，不会调用千问、博查或高德：

```bash
python -m pytest -q
python -m compileall -q src
```

也可以分组运行：

```bash
python -m pytest tests/unit -q
python -m pytest tests/integration -q
```

联网冒烟测试默认跳过。确认 `.env` 中的三个 API Key 有效后运行：

```bash
RUN_LIVE_API_TESTS=1 python -m pytest \
  tests/integration/test_default_tool_registry.py -k live -q
```

## 项目结构

```text
src/minimal_agent/
├── cli.py              # 命令行入口和依赖组装
├── runtime.py          # 单工具、逐轮执行的 Agent 循环
├── protocol.py         # 模型 JSON 输出解析
├── context.py          # 上下文构建和滚动摘要
├── locking.py          # Session 级进程内锁
├── llm/                # 千问与离线 Scripted Adapter
├── tools/              # 工具协议、注册表和具体工具
├── storage/            # 内存与 SQLite 存储 Adapter
└── tracing/            # 内存与 JSONL Trace Adapter
```

## 当前边界

- 每轮模型响应最多选择一个工具，不支持一次返回多个工具调用或并行工具执行。
- Session 锁只保证单进程内同一会话串行执行，不是多进程或分布式锁。
- SQLite 适合当前本地单机运行方式，项目未提供远程数据库配置。
- 上下文摘要是确定性的文本压缩，不是额外调用模型生成的语义摘要。
- 暂不包含向量检索、多 Agent、Trace 轮转和集中式日志。
