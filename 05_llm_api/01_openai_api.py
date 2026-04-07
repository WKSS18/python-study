"""
=============================================================
模块05 - LLM API 集成
第1节: OpenAI API 调用
=============================================================

核心概念:
- Chat Completions API (对话补全)
- 流式响应 (Streaming)
- Function Calling (函数调用)
- 多模态 (图片输入)

前置: pip install openai
设置: export OPENAI_API_KEY="你的API密钥"
"""

import asyncio
import json
import os
from openai import OpenAI, AsyncOpenAI


# ============================================================
# 1. 基本对话 (同步)
# ============================================================

def basic_chat():
    """最基本的对话调用"""
    client = OpenAI()  # 自动读取环境变量 OPENAI_API_KEY

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "你是一个Python教学助手，回答简洁明了。"},
            {"role": "user", "content": "什么是列表推导式？用一句话解释。"},
        ],
        temperature=0.7,
        max_tokens=200,
    )

    # 解析响应
    message = response.choices[0].message
    print(f"AI回复: {message.content}")
    print(f"Token用量: {response.usage}")
    # usage.prompt_tokens: 输入token数
    # usage.completion_tokens: 输出token数
    # usage.total_tokens: 总token数


# ============================================================
# 2. 多轮对话
# ============================================================

def multi_turn_chat():
    """维护对话历史的多轮对话"""
    client = OpenAI()

    # 对话历史
    messages = [
        {"role": "system", "content": "你是一个编程导师。"},
    ]

    # 模拟多轮对话
    user_inputs = [
        "Python的装饰器是什么？",
        "给我一个简单的例子",
        "它和Java的注解有什么区别？",
    ]

    for user_input in user_inputs:
        # 添加用户消息
        messages.append({"role": "user", "content": user_input})

        # 调用API
        response = client.chat.completions.create(
            model="gpt-4",
            messages=messages,
            temperature=0.7,
        )

        # 获取AI回复
        ai_reply = response.choices[0].message.content

        # 将AI回复也加入历史 (重要! 维持对话上下文)
        messages.append({"role": "assistant", "content": ai_reply})

        print(f"\n用户: {user_input}")
        print(f"AI: {ai_reply[:100]}...")


# ============================================================
# 3. 流式响应 (Streaming)
# ============================================================

def streaming_chat():
    """流式输出 - 实现打字机效果"""
    client = OpenAI()

    print("AI回复: ", end="", flush=True)

    stream = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "user", "content": "用3句话介绍Python"},
        ],
        stream=True,  # 开启流式
    )

    full_response = ""
    for chunk in stream:
        # 每个chunk包含一个token
        delta = chunk.choices[0].delta
        if delta.content:
            print(delta.content, end="", flush=True)
            full_response += delta.content

    print()  # 换行
    return full_response


# ============================================================
# 4. 异步调用 (推荐在Web应用中使用)
# ============================================================

async def async_chat():
    """异步API调用 - 适合FastAPI等异步框架"""
    client = AsyncOpenAI()

    response = await client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "user", "content": "Python的async/await有什么用？"},
        ],
    )

    return response.choices[0].message.content


async def async_streaming():
    """异步流式响应"""
    client = AsyncOpenAI()

    stream = await client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "写一个Python hello world"}],
        stream=True,
    )

    full_response = ""
    async for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            full_response += delta.content
            print(delta.content, end="", flush=True)

    print()
    return full_response


# ============================================================
# 5. Function Calling (函数调用) - Agent的核心!
# ============================================================

def function_calling_demo():
    """
    Function Calling 让LLM可以调用外部函数
    这是构建AI Agent的核心机制
    """
    client = OpenAI()

    # 步骤1: 定义工具 (函数)
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取指定城市的天气信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称，如 '北京', '上海'",
                        },
                        "unit": {
                            "type": "string",
                            "enum": ["celsius", "fahrenheit"],
                            "description": "温度单位",
                        },
                    },
                    "required": ["city"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "search_web",
                "description": "搜索互联网获取最新信息",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "搜索关键词",
                        },
                    },
                    "required": ["query"],
                },
            },
        },
    ]

    # 步骤2: 发送带工具定义的请求
    messages = [
        {"role": "user", "content": "北京今天天气怎么样？"},
    ]

    response = client.chat.completions.create(
        model="gpt-4",
        messages=messages,
        tools=tools,
        tool_choice="auto",  # 让模型自己决定是否调用工具
    )

    message = response.choices[0].message

    # 步骤3: 检查是否需要调用工具
    if message.tool_calls:
        print("AI决定调用工具:")
        for tool_call in message.tool_calls:
            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            print(f"  工具: {function_name}")
            print(f"  参数: {arguments}")

            # 步骤4: 执行工具函数 (这里用模拟数据)
            if function_name == "get_weather":
                tool_result = json.dumps({
                    "city": arguments["city"],
                    "temperature": 25,
                    "condition": "晴",
                    "humidity": 40,
                })
            elif function_name == "search_web":
                tool_result = json.dumps({
                    "results": [f"搜索'{arguments['query']}'的结果..."]
                })
            else:
                tool_result = json.dumps({"error": "未知工具"})

            # 步骤5: 将工具结果返回给LLM
            messages.append(message.model_dump())  # AI的工具调用消息
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result,
            })

        # 步骤6: 让LLM基于工具结果生成最终回复
        final_response = client.chat.completions.create(
            model="gpt-4",
            messages=messages,
        )
        print(f"\nAI最终回复: {final_response.choices[0].message.content}")
    else:
        print(f"AI直接回复: {message.content}")


# ============================================================
# 6. 并行调用多个模型 (比较结果)
# ============================================================

async def compare_models():
    """并行调用多个模型，比较回复"""
    client = AsyncOpenAI()

    prompt = "用一句话解释什么是AI Agent"
    models = ["gpt-4", "gpt-3.5-turbo"]

    async def call_model(model: str) -> tuple[str, str]:
        response = await client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
        )
        return model, response.choices[0].message.content

    # 并行调用
    results = await asyncio.gather(*[call_model(m) for m in models])

    print(f"问题: {prompt}\n")
    for model, reply in results:
        print(f"[{model}]: {reply}\n")


# ============================================================
# 7. 完整的对话管理器 (实战封装)
# ============================================================

class ChatManager:
    """对话管理器 - 封装常用的对话逻辑"""

    def __init__(
        self,
        model: str = "gpt-4",
        system_prompt: str = "你是一个有用的AI助手。",
        max_history: int = 20,
    ):
        self.client = OpenAI()
        self.model = model
        self.messages: list[dict] = [
            {"role": "system", "content": system_prompt}
        ]
        self.max_history = max_history

    def chat(self, user_input: str) -> str:
        """发送消息并获取回复"""
        self.messages.append({"role": "user", "content": user_input})
        self._trim_history()

        response = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
        )

        reply = response.choices[0].message.content
        self.messages.append({"role": "assistant", "content": reply})
        return reply

    def _trim_history(self):
        """限制对话历史长度，保留system消息"""
        if len(self.messages) > self.max_history:
            system_msg = self.messages[0]
            self.messages = [system_msg] + self.messages[-(self.max_history - 1):]

    def clear(self):
        """清空对话历史"""
        system_msg = self.messages[0]
        self.messages = [system_msg]

    @property
    def history(self) -> list[dict]:
        return self.messages[1:]  # 排除system消息


# ============================================================
# 使用说明 (由于需要API Key，这里只展示代码结构)
# ============================================================

if __name__ == "__main__":
    print("""
    ===========================================
    OpenAI API 学习示例
    ===========================================

    使用前请设置环境变量:
        export OPENAI_API_KEY="sk-你的密钥"

    然后取消注释下面的函数调用:

    # basic_chat()
    # multi_turn_chat()
    # streaming_chat()
    # function_calling_demo()
    # asyncio.run(async_chat())
    # asyncio.run(compare_models())

    提示: Function Calling 是构建Agent的核心，
    请重点理解第5节的流程。
    ===========================================
    """)
