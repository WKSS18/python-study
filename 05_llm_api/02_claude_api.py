"""
=============================================================
模块05 - LLM API 集成
第2节: Claude API (Anthropic)
=============================================================

Claude API 的特点:
- 更长的上下文窗口 (200K tokens)
- 更好的指令遵循
- 原生支持 Tool Use (类似Function Calling)
- XML标签格式的结构化输出

前置: pip install anthropic
设置: export ANTHROPIC_API_KEY="你的API密钥"
"""

import asyncio
import json
from anthropic import Anthropic, AsyncAnthropic


# ============================================================
# 1. 基本对话
# ============================================================

def basic_chat():
    """Claude 基本对话"""
    client = Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system="你是一个Python教学助手，回答简洁专业。",  # system是独立参数
        messages=[
            {"role": "user", "content": "Python的async/await是什么？一句话解释。"},
        ],
    )

    # Claude的响应格式
    print(f"AI回复: {response.content[0].text}")
    print(f"停止原因: {response.stop_reason}")  # end_turn, max_tokens, tool_use
    print(f"Token用量: 输入={response.usage.input_tokens}, 输出={response.usage.output_tokens}")


# ============================================================
# 2. 流式响应
# ============================================================

def streaming_chat():
    """Claude 流式响应"""
    client = Anthropic()

    print("AI回复: ", end="", flush=True)

    with client.messages.stream(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        messages=[{"role": "user", "content": "用3句话介绍AI Agent"}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)

    print()

    # 获取最终统计
    final_message = stream.get_final_message()
    print(f"总Token: {final_message.usage.input_tokens + final_message.usage.output_tokens}")


# ============================================================
# 3. Tool Use (Claude的函数调用)
# ============================================================

def tool_use_demo():
    """
    Claude Tool Use - Agent的核心能力

    与OpenAI Function Calling类似，但格式略有不同
    """
    client = Anthropic()

    # 定义工具
    tools = [
        {
            "name": "get_weather",
            "description": "获取指定城市的当前天气",
            "input_schema": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称",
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
        {
            "name": "calculate",
            "description": "执行数学计算",
            "input_schema": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "数学表达式，如 '2 + 3 * 4'",
                    },
                },
                "required": ["expression"],
            },
        },
    ]

    # 模拟工具执行函数
    def execute_tool(name: str, input_data: dict) -> str:
        if name == "get_weather":
            return json.dumps({
                "city": input_data["city"],
                "temperature": 22,
                "condition": "多云",
                "humidity": 65,
            })
        elif name == "calculate":
            try:
                result = eval(input_data["expression"])
                return json.dumps({"result": result})
            except Exception as e:
                return json.dumps({"error": str(e)})
        return json.dumps({"error": "unknown tool"})

    # Agent循环: 持续对话直到完成
    messages = [
        {"role": "user", "content": "北京天气怎么样？另外帮我算一下 15 * 32 + 78"},
    ]

    print("--- Tool Use Agent循环 ---")

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            tools=tools,
            messages=messages,
        )

        print(f"\n停止原因: {response.stop_reason}")

        # 处理响应中的每个内容块
        for block in response.content:
            if block.type == "text":
                print(f"AI文本: {block.text}")
            elif block.type == "tool_use":
                print(f"调用工具: {block.name}({block.input})")

                # 执行工具
                tool_result = execute_tool(block.name, block.input)
                print(f"工具结果: {tool_result}")

                # 将AI的响应和工具结果都加入消息历史
                messages.append({"role": "assistant", "content": response.content})
                messages.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": tool_result,
                    }],
                })

        # 如果不是tool_use，说明AI已经生成了最终回复
        if response.stop_reason == "end_turn":
            break

    print("\n--- Agent循环结束 ---")


# ============================================================
# 4. 异步调用
# ============================================================

async def async_chat():
    """异步Claude调用"""
    client = AsyncAnthropic()

    response = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        messages=[{"role": "user", "content": "什么是RAG？"}],
    )

    return response.content[0].text


async def async_streaming():
    """异步流式响应"""
    client = AsyncAnthropic()

    async with client.messages.stream(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        messages=[{"role": "user", "content": "解释向量数据库"}],
    ) as stream:
        async for text in stream.text_stream:
            print(text, end="", flush=True)
    print()


# ============================================================
# 5. 结构化输出 (使用XML标签)
# ============================================================

def structured_output():
    """让Claude返回结构化数据"""
    client = Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system="""你是一个代码分析助手。请使用以下XML格式返回分析结果:
<analysis>
  <language>编程语言</language>
  <complexity>简单/中等/复杂</complexity>
  <summary>代码功能总结</summary>
  <suggestions>
    <item>改进建议1</item>
    <item>改进建议2</item>
  </suggestions>
</analysis>""",
        messages=[{
            "role": "user",
            "content": """分析这段代码:
```python
def fib(n):
    if n <= 1: return n
    return fib(n-1) + fib(n-2)
```"""
        }],
    )

    print(f"结构化输出:\n{response.content[0].text}")


# ============================================================
# 6. 多模态 (图片输入)
# ============================================================

def vision_demo():
    """Claude Vision - 图片理解"""
    client = Anthropic()

    # 方式1: 使用URL
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "url",
                        "url": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c3/Python-logo-notext.svg/200px-Python-logo-notext.svg.png",
                    },
                },
                {
                    "type": "text",
                    "text": "这个图片是什么？",
                },
            ],
        }],
    )

    print(f"图片识别: {response.content[0].text}")

    # 方式2: 使用base64 (本地图片)
    # import base64
    # with open("image.png", "rb") as f:
    #     image_data = base64.b64encode(f.read()).decode("utf-8")
    # 然后使用 source: {"type": "base64", "media_type": "image/png", "data": image_data}


# ============================================================
# 7. 完整的Claude对话管理器
# ============================================================

class ClaudeChatManager:
    """Claude对话管理器"""

    def __init__(
        self,
        model: str = "claude-sonnet-4-20250514",
        system_prompt: str = "你是一个有用的AI助手。",
        max_tokens: int = 4096,
    ):
        self.client = Anthropic()
        self.async_client = AsyncAnthropic()
        self.model = model
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens
        self.messages: list[dict] = []
        self.tools: list[dict] = []
        self.tool_handlers: dict = {}

    def add_tool(self, name: str, description: str, schema: dict, handler):
        """注册工具"""
        self.tools.append({
            "name": name,
            "description": description,
            "input_schema": schema,
        })
        self.tool_handlers[name] = handler

    def chat(self, user_input: str) -> str:
        """同步对话"""
        self.messages.append({"role": "user", "content": user_input})

        while True:
            kwargs = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "system": self.system_prompt,
                "messages": self.messages,
            }
            if self.tools:
                kwargs["tools"] = self.tools

            response = self.client.messages.create(**kwargs)

            # 处理工具调用
            if response.stop_reason == "tool_use":
                self.messages.append({"role": "assistant", "content": response.content})

                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        handler = self.tool_handlers.get(block.name)
                        if handler:
                            result = handler(**block.input)
                        else:
                            result = {"error": f"未知工具: {block.name}"}

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": json.dumps(result, ensure_ascii=False),
                        })

                self.messages.append({"role": "user", "content": tool_results})
                continue

            # 获取文本回复
            text_reply = ""
            for block in response.content:
                if hasattr(block, "text"):
                    text_reply += block.text

            self.messages.append({"role": "assistant", "content": text_reply})
            return text_reply


# 使用示例
def chat_manager_demo():
    manager = ClaudeChatManager(system_prompt="你是一个全能助手。")

    # 注册工具
    manager.add_tool(
        name="get_time",
        description="获取当前时间",
        schema={"type": "object", "properties": {}},
        handler=lambda: {"time": "2024-01-15 14:30:00"},
    )

    # 对话
    reply = manager.chat("现在几点了？")
    print(f"AI: {reply}")


if __name__ == "__main__":
    print("""
    ===========================================
    Claude API 学习示例
    ===========================================

    使用前请设置环境变量:
        export ANTHROPIC_API_KEY="你的密钥"

    重点理解:
    1. Tool Use 的完整循环
    2. 流式响应的使用
    3. 结构化输出 (XML标签)

    这些是构建Agent的核心能力!
    ===========================================
    """)
