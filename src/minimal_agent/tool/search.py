import json
from dotenv import load_dotenv
import os

import requests

# 加载 .env 文件
load_dotenv()

def web_search(arguments):
    query = arguments.get("query")
    bocha_key = os.getenv("BOCHA_API_KEY")
    
    if not bocha_key:
        return "错误：未配置 BOCHA_API_KEY 环境变量。"

    url = "https://api.bocha.cn/v1/web-search"
    headers = {
        'Authorization': f'Bearer {bocha_key}',
        'Content-Type': 'application/json'
    }
    payload = json.dumps({
        "query": query,
        "freshness": "noLimit",
        "summary": True,
        "count": 5  # 限制数量以节省 Token
    })

    try:
        print(f"  [Internal] 正在请求 Bocha 搜索 API: {query}")
        response = requests.post(url, headers=headers, data=payload)
        
        if response.status_code == 200:
            data = response.json()
            web_pages = data.get("data", {}).get("webPages", {}).get("value", [])
            
            if not web_pages:
                return "未找到相关搜索结果。"
            
            # 提取摘要组合成文本
            results = []
            for i, page in enumerate(web_pages):
                title = page.get("name", "无标题")
                snippet = page.get("snippet", "无摘要")
                results.append(f"[{i+1}] 标题：{title}\n摘要：{snippet}")
            
            return "\n\n".join(results)
        else:
            return f"搜索 API 请求失败，状态码: {response.status_code}, 错误: {response.text}"
            
    except Exception as e:
        return f"网络搜索发生异常: {str(e)}"