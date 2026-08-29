# Minimal Agent

一个不依赖现有 Agent 框架、逐阶段实现的最小 Agent Runtime。

## 当前进度

目前完成 `docs/phase-1-implementation.md` 的第 2～7 节：

- 建立 Python `src/` 项目、构建配置和测试布局。
- 定义 Runtime 边界使用的数据模型。
- 定义统一的受控错误层级。
- 定义工具接口，并实现工具注册、Schema 导出、参数校验和执行。
- 实现安全四则运算 calculator，以及直接联网的 search/weather 默认注册表。
- 实现严格模型输出协议和离线测试用 ScriptedLLM。
- search 使用博查 Web Search，weather 使用高德 Web 服务。

Agent Loop 和存储 Adapter 尚未实现。

## 多工具单轮调用

`MultiToolClient` 会同时把 calculator、search 和 weather 提供给千问。模型可以
在一轮中返回一个或多个工具调用；工具结果回填后，client 再请求一次最终回答，
但不会继续下一轮工具调用。

在 `.env` 中配置 `DASHSCOPE_API_KEY`、`BOCHA_API_KEY` 和 `AMAP_API_KEY` 后运行：

```bash
python -m minimal_agent.multi_tool_client \
  "搜索 Python 最新版本，并计算 12 * 34，再查询杭州天气"
```

## API 工具注册表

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

两个工具可以直接联网运行：

```bash
python -m minimal_agent.tools.search "Python 官方文档"
python -m minimal_agent.tools.weather "北京"
```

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
python -m pytest tests/integration/test_default_tool_registry.py -q
RUN_LIVE_API_TESTS=1 python -m pytest \
  tests/integration/test_default_tool_registry.py -k live -q
python -m compileall src
```

普通自动化测试不会执行 search 和 weather 的网络请求；只有显式设置
`RUN_LIVE_API_TESTS=1` 的联网测试会调用真实服务。

后续实现顺序及验收标准见
[`docs/phase-1-implementation.md`](docs/phase-1-implementation.md)。
