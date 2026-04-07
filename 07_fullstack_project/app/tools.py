"""
=============================================================
模块07 - 全栈实战项目
工具系统 (Tools)
=============================================================

Agent可以调用的工具集合
"""

import json
from datetime import datetime
from dataclasses import dataclass
from typing import Callable, Any


@dataclass
class ToolResult:
    success: bool
    output: str
    error: str | None = None


class ToolRegistry:
    """工具注册表"""

    def __init__(self):
        self._tools: dict[str, dict] = {}

    def register(self, name: str, description: str, parameters: dict):
        """装饰器: 注册工具"""
        def decorator(func: Callable) -> Callable:
            self._tools[name] = {
                "name": name,
                "description": description,
                "parameters": parameters,
                "function": func,
            }
            return func
        return decorator

    def get_schemas(self) -> list[dict]:
        """获取所有工具的Schema (用于发送给LLM)"""
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["parameters"],
            }
            for t in self._tools.values()
        ]

    def execute(self, name: str, arguments: dict) -> ToolResult:
        """执行工具"""
        tool = self._tools.get(name)
        if not tool:
            return ToolResult(success=False, output="", error=f"未知工具: {name}")

        try:
            result = tool["function"](**arguments)
            return ToolResult(success=True, output=str(result))
        except Exception as e:
            return ToolResult(success=False, output="", error=str(e))

    @property
    def tool_names(self) -> list[str]:
        return list(self._tools.keys())


# 创建全局工具注册表
registry = ToolRegistry()


# ============================================================
# 注册工具
# ============================================================

@registry.register(
    name="get_current_time",
    description="获取当前日期和时间",
    parameters={"type": "object", "properties": {}, "required": []},
)
def get_current_time() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@registry.register(
    name="calculate",
    description="执行数学计算，支持加减乘除和幂运算",
    parameters={
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "数学表达式，如 '2 + 3 * 4'",
            },
        },
        "required": ["expression"],
    },
)
def calculate(expression: str) -> str:
    # 安全的计算环境
    allowed = {"__builtins__": {}, "abs": abs, "round": round, "min": min, "max": max}
    result = eval(expression, allowed)
    return f"{expression} = {result}"


@registry.register(
    name="search_knowledge",
    description="搜索知识库获取信息",
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "搜索关键词",
            },
        },
        "required": ["query"],
    },
)
def search_knowledge(query: str) -> str:
    """模拟知识库搜索"""
    knowledge_base = {
        "python": "Python是一种高级、通用、解释型编程语言。",
        "fastapi": "FastAPI是一个现代、高性能的Python Web框架。",
        "agent": "AI Agent是能够感知环境、做出决策并执行行动的智能系统。",
        "rag": "RAG(检索增强生成)是将检索和生成结合的技术。",
        "langchain": "LangChain是一个用于开发LLM应用的框架。",
    }

    results = []
    for key, value in knowledge_base.items():
        if key in query.lower():
            results.append(value)

    if results:
        return "\n".join(results)
    return f"未找到关于'{query}'的相关信息。"


@registry.register(
    name="generate_code",
    description="生成Python代码片段",
    parameters={
        "type": "object",
        "properties": {
            "description": {
                "type": "string",
                "description": "代码功能描述",
            },
            "language": {
                "type": "string",
                "description": "编程语言",
                "default": "python",
            },
        },
        "required": ["description"],
    },
)
def generate_code(description: str, language: str = "python") -> str:
    """模拟代码生成"""
    templates = {
        "hello": 'print("Hello, World!")',
        "api": "import requests\nresponse = requests.get(url)\nprint(response.json())",
        "class": "class MyClass:\n    def __init__(self):\n        pass",
    }

    for key, code in templates.items():
        if key in description.lower():
            return f"```{language}\n{code}\n```"

    return f"```{language}\n# {description}\n# TODO: 实现代码\n```"
