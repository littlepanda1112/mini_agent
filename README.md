# Minimal Agent

一个从零实现的最小 Agent Runtime。核心流程不依赖 LangGraph、OpenHands、OpenClaw、LangChain、AutoGen 或 CrewAI。

## 当前状态

项目模块骨架已建立，尚未开始 Runtime 主循环实现。

已确认的 MVP 范围：

- 自行实现 Agent Loop：接收输入、模型决策、工具执行、继续循环或返回答案。
- 工具注册机制：名称、描述、JSON Schema 和执行函数。
- 至少提供 `calculator`、`search`、`weather` 和 `todo`。
- 使用 `(user_id, session_id)` 隔离会话，并支持持久化恢复。
- 支持普通追问、工具追问和基础 Context 压缩。
- 提供最大步骤限制、基础异常处理、幂等保护和执行 trace。
- 使用可编排的假模型完成确定性自动化测试，再接入真实模型。

## 计划中的验证命令

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
pytest
```

详细需求和此前设计讨论见：

- `docs/conversation.md`
- `docs/acceptance.md`
- `docs/architecture.md`
