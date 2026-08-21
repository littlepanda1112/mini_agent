import json
import os
import readline  # 启用 input() 的中文字符级编辑
import sys
from pathlib import Path

from openai import OpenAI
from dotenv import load_dotenv

# # 兼容直接执行当前文件：python src/minimal_agent/core/agent.py
# if __package__ in (None, ""):
#     sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from minimal_agent.tool.registry import FUNCTION_MAP, tools

# 加载 .env 文件
load_dotenv()

# --- 辅助函数：漂亮的 JSON 打印 ---
def print_json(label, data):
    """
    辅助函数：打印带缩进的 JSON，支持 OpenAI 对象和普通 Dict
    """
    print(f"\n{'='*20} {label} {'='*20}")
    
    # 如果是 OpenAI 的对象（如 ChatCompletionMessage），先转为字典
    if hasattr(data, 'model_dump'):
        data = data.model_dump()
    
    # 如果是列表（如 messages），里面混杂了 dict 和 对象，需要逐个处理
    if isinstance(data, list):
        new_data = []
        for item in data:
            if hasattr(item, 'model_dump'):
                new_data.append(item.model_dump())
            else:
                new_data.append(item)
        data = new_data

    # 打印 JSON
    print(json.dumps(data, indent=2, ensure_ascii=False))
    print("=" * (42 + len(label)) + "\n")


# 初始化客户端
client = OpenAI(
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

SYSTEM_PROMPT = "你是一个拥有多项技能的智能助手。你可以根据用户的需求，智能选择并调用工具来选择"

def run_agent(user_query):
    # 1. 初始化消息
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query}
    ]
    
    print_json("用户输入", user_query)

    # 2. 第一次请求：带着 tools 列表去问模型
    print(">>> 正在进行第一次模型思考...")
    response = client.chat.completions.create(
        model="qwen-plus",
        messages=messages,
        tools=tools,  # 直接通过 API 参数注入工具
        tool_choice="auto"  # 让模型自己决定是否用工具
    )
    
    assistant_msg = response.choices[0].message
    
    # 必须把第一轮的回复（包含 tool_calls）加入历史，否则后续会报错
    messages.append(assistant_msg)

    # 3. 判断模型是否想要调用工具
    if assistant_msg.tool_calls:
        print(f"*** 模型决定调用 {len(assistant_msg.tool_calls)} 个工具 ***")
        
        # 遍历所有工具调用请求
        for tool_call in assistant_msg.tool_calls:
            # 提取信息
            func_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            call_id = tool_call.id
            
            print(f"  -> 调用工具: [{func_name}] 参数: {arguments}")
            
            # 执行对应的 Python 函数
            if func_name in FUNCTION_MAP:
                func = FUNCTION_MAP[func_name]
                tool_result = func(arguments)
            else:
                tool_result = f"Error: 未知工具 {func_name}"
            
            # 打印简略结果
            short_result = tool_result[:100] + "..." if len(tool_result) > 100 else tool_result
            print(f"  <- 工具返回: {short_result}")

            # 构造 Tool Message 并加入历史
            # 【重要】原生 API 要求 role 必须是 "tool"，且必须带上 tool_call_id
            messages.append({
                "role": "tool",
                "tool_call_id": call_id,
                "content": tool_result
            })

        # 4. 第二次请求：将工具结果发回模型，获取最终回复
        print("\n>>> 正在进行第二次模型总结...")
        final_response = client.chat.completions.create(
            model="qwen-plus",
            messages=messages,
            tools=tools # 保持上下文一致，建议带上，虽然这里模型一般不会再调了
        )
        
        final_content = final_response.choices[0].message.content
        print(f"\n助手最终回复:\n{final_content}")
        return final_content

    else:
        # 模型觉得不需要调用工具，直接回复了
        print(">>> 模型未调用工具，直接回复。")
        print(f"助手回复:\n{assistant_msg.content}")
        return assistant_msg.content

if __name__ == "__main__":

    print("\n\n################ 请输入问题 ################")
    user_query = input("> ")
    run_agent(user_query)
