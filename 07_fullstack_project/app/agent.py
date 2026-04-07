"""
=============================================================
模块07 - 全栈实战项目
Agent 核心逻辑
=============================================================

将前面学到的所有知识组合起来:
- 异步编程
- Pydantic数据模型
- 工具调用
- 流式响应
- 记忆管理
"""

import json
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from typing import AsyncIterator

from .tools import registry, ToolResult


# ============================================================
# 1. Agent 消息管理
# ============================================================

@dataclass
class ConversationMessage:
    role: str
    content: str
    tool_calls: list[dict] | None = None
    tool_results: list[dict] | None = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_api_format(self) -> dict:
        """转换为API请求格式"""
        return {"role": self.role, "content": self.content}


class ConversationMemory:
    """对话记忆 - 管理消息历史"""

    def __init__(self, system_prompt: str, max_messages: int = 50):
        self.system_prompt = system_prompt
        self.messages: list[ConversationMessage] = []
        self.max_messages = max_messages

    def add_user_message(self, content: str):
        self.messages.append(ConversationMessage(role="user", content=content))
        self._trim()

    def add_assistant_message(self, content: str, tool_calls: list[dict] = None):
        self.messages.append(ConversationMessage(
            role="assistant", content=content, tool_calls=tool_calls
        ))

    def add_tool_result(self, tool_name: str, result: str):
        self.messages.append(ConversationMessage(
            role="tool", content=f"[{tool_name}] {result}"
        ))

    def get_messages_for_api(self) -> list[dict]:
        """获取发送给LLM API的消息列表"""
        return [m.to_api_format() for m in self.messages]

    def _trim(self):
        if len(self.messages) > self.max_messages:
            self.messages = self.messages[-(self.max_messages):]

    def get_summary(self) -> dict:
        return {
            "message_count": len(self.messages),
            "roles": {m.role: 0 for m in self.messages},
        }


# ============================================================
# 2. Agent 核心类
# ============================================================

class ChatAgent:
    """
    AI Agent - 整合LLM + 工具 + 记忆

    这是一个模拟实现，演示完整的Agent架构。
    真实项目中替换 _call_llm 方法为实际的API调用。
    """

    def __init__(
        self,
        model: str = "claude-3-sonnet",
        system_prompt: str = "你是一个有用的AI助手。",
        temperature: float = 0.7,
        max_tokens: int = 4096,
        max_tool_rounds: int = 5,
    ):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_tool_rounds = max_tool_rounds
        self.memory = ConversationMemory(system_prompt)
        self.tool_registry = registry

    async def _call_llm(self, messages: list[dict]) -> dict:
        """
        调用LLM API

        真实实现:
            client = AsyncAnthropic()
            response = await client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.memory.system_prompt,
                messages=messages,
                tools=self.tool_registry.get_schemas(),
            )
            return self._parse_response(response)

        这里用模拟逻辑:
        """
        await asyncio.sleep(0.1)  # 模拟API延迟

        last_msg = messages[-1]["content"] if messages else ""

        # 简单的意图识别
        if "时间" in last_msg or "几点" in last_msg:
            return {
                "type": "tool_use",
                "tool_calls": [{"name": "get_current_time", "arguments": {}}],
            }
        elif "计算" in last_msg or any(c in last_msg for c in "+-*/"):
            import re
            expr = re.findall(r'[\d\+\-\*/\.\(\)\s]+', last_msg)
            expression = expr[0].strip() if expr else "1+1"
            return {
                "type": "tool_use",
                "tool_calls": [{"name": "calculate", "arguments": {"expression": expression}}],
            }
        elif "搜索" in last_msg or "什么是" in last_msg:
            return {
                "type": "tool_use",
                "tool_calls": [{"name": "search_knowledge", "arguments": {"query": last_msg}}],
            }
        else:
            return {
                "type": "text",
                "content": f"收到你的消息: '{last_msg}'。作为AI助手，我随时准备帮助你！",
            }

    async def _call_llm_stream(self, messages: list[dict]) -> AsyncIterator[str]:
        """模拟流式LLM调用"""
        response = f"这是对你的回复。我可以帮你搜索信息、进行计算、查看时间等。有什么需要帮助的吗？"

        for char in response:
            await asyncio.sleep(0.02)
            yield char

    async def chat(self, user_input: str) -> str:
        """
        Agent主循环:
        1. 接收用户输入
        2. 调用LLM获取回复
        3. 如果LLM想调用工具，执行工具并将结果返回给LLM
        4. 重复直到LLM给出最终文本回复
        """
        self.memory.add_user_message(user_input)
        messages = self.memory.get_messages_for_api()

        for round_num in range(self.max_tool_rounds):
            llm_response = await self._call_llm(messages)

            if llm_response["type"] == "text":
                # LLM给出了最终回复
                content = llm_response["content"]
                self.memory.add_assistant_message(content)
                return content

            elif llm_response["type"] == "tool_use":
                # LLM想调用工具
                tool_calls = llm_response["tool_calls"]
                tool_results = []

                for tc in tool_calls:
                    result = self.tool_registry.execute(tc["name"], tc["arguments"])
                    tool_results.append({
                        "tool": tc["name"],
                        "result": result.output if result.success else f"错误: {result.error}",
                    })
                    self.memory.add_tool_result(tc["name"], result.output)

                # 将工具结果加入消息，继续对话
                tool_summary = "\n".join(
                    f"工具 {tr['tool']} 返回: {tr['result']}" for tr in tool_results
                )
                messages.append({"role": "assistant", "content": f"我调用了工具: {tool_summary}"})
                messages.append({"role": "user", "content": "请根据工具结果回答。"})

                # 如果只剩最后一轮，直接返回工具结果
                if round_num == self.max_tool_rounds - 1:
                    final_content = f"根据工具调用结果: {tool_summary}"
                    self.memory.add_assistant_message(final_content)
                    return final_content

        return "抱歉，处理超时。"

    async def chat_stream(self, user_input: str) -> AsyncIterator[str]:
        """流式聊天"""
        self.memory.add_user_message(user_input)
        messages = self.memory.get_messages_for_api()

        full_response = ""
        async for token in self._call_llm_stream(messages):
            full_response += token
            yield token

        self.memory.add_assistant_message(full_response)

    def get_conversation_history(self) -> list[dict]:
        """获取对话历史"""
        return [
            {
                "role": m.role,
                "content": m.content,
                "timestamp": m.timestamp,
            }
            for m in self.memory.messages
        ]
