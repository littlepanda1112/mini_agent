# Minimal Agent

一个不依赖现有 Agent 框架、逐阶段实现的最小 Agent Runtime。

## 当前进度

目前完成 `docs/phase-1-implementation.md` 的第 2～7 节：

- 建立 Python `src/` 项目、构建配置和测试布局。
- 定义 Runtime 边界使用的数据模型。
- 定义统一的受控错误层级。
- 定义工具接口，并实现工具注册、Schema 导出、参数校验和执行。
- 实现安全四则运算 calculator、确定性 search/weather Mock 及默认注册表。
- 实现严格模型输出协议和离线测试用 ScriptedLLM。

Agent Loop 和存储 Adapter 尚未实现。

## 运行 calculator

calculator 的 `main()` 可以直接验证一个表达式：

```bash
python -m minimal_agent.tools.calculator "(1 + 2) * 3"
```

输出：

```text
9
```

## 环境

项目要求 Python 3.12 或更高版本。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
```

## 验证

```bash
python -m pytest tests/unit -q
python -m pytest tests/integration/test_calculator_model_call.py -q
python -m compileall src
```

后续实现顺序及验收标准见
[`docs/phase-1-implementation.md`](docs/phase-1-implementation.md)。
