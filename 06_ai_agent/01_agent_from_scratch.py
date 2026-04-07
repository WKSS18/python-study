"""
=============================================================
模块06 - AI Agent 开发
第1节: 从零构建一个AI Agent
=============================================================

Agent = LLM + 工具 + 循环

核心概念:
1. ReAct 模式: Reasoning + Acting (思考-行动循环)
2. 工具调用: Agent通过工具与外界交互
3. 记忆系统: 短期记忆(对话历史) + 长期记忆(向量库)

本节不依赖任何Agent框架，从零构建一个完整的Agent。
"""

import json
import asyncio
from dataclasses import dataclass, field
from typing import Any, Callable
from datetime import datetime
from enum import Enum


# ============================================================
# 1. 基础组件定义
# ============================================================

class AgentState(Enum):
    IDLE = "idle"
    THINKING = "thinking"
    ACTING = "acting"
    OBSERVING = "observing"
    DONE = "done"
    ERROR = "error"


@dataclass
class ToolResult:
    """工具执行结果"""
    tool_name: str
    success: bool
    output: str
    error: str | None = None


@dataclass
class AgentStep:
    """Agent的一步操作记录"""
    step_number: int
    thought: str          # Agent的思考
    action: str | None    # 执行的动作
    action_input: dict | None  # 动作参数
    observation: str | None    # 观察到的结果
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Tool:
    """工具定义"""
    name: str
    description: str
    parameters: dict  # JSON Schema格式
    function: Callable[..., str]  # 实际执行的函数

    def to_schema(self) -> dict:
        """转换为LLM可理解的工具描述"""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.parameters,
        }

    def execute(self, **kwargs) -> ToolResult:
        """执行工具"""
        try:
            result = self.function(**kwargs)
            return ToolResult(tool_name=self.name, success=True, output=str(result))
        except Exception as e:
            return ToolResult(tool_name=self.name, success=False, output="", error=str(e))


# ============================================================
# 2. 定义工具集
# ============================================================

def search_web(query: str) -> str:
    """模拟网络搜索"""
    # 真实场景替换为实际的搜索API
    mock_results = {
        "python": "Python是一种高级编程语言，由Guido van Rossum于1991年创建。",
        "ai agent": "AI Agent是能够自主感知环境、做出决策并执行行动的智能系统。",
        "fastapi": "FastAPI是一个现代、快速的Python Web框架，用于构建API。",
    }
    for key, value in mock_results.items():
        if key in query.lower():
            return value
    return f"搜索'{query}'的结果: 找到了相关信息，但没有精确匹配。"


def calculate(expression: str) -> str:
    """执行数学计算"""
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)
    except Exception as e:
        return f"计算错误: {e}"


def get_current_time() -> str:
    """获取当前时间"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def read_file(filename: str) -> str:
    """读取文件内容"""
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return f.read()[:1000]  # 限制长度
    except FileNotFoundError:
        return f"文件 '{filename}' 不存在"
    except Exception as e:
        return f"读取错误: {e}"


def write_file(filename: str, content: str) -> str:
    """写入文件"""
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    return f"已写入 {len(content)} 字符到 {filename}"


# 创建工具实例
TOOLS = [
    Tool(
        name="search",
        description="搜索互联网获取信息。当你需要查找最新信息时使用。",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"}
            },
            "required": ["query"],
        },
        function=search_web,
    ),
    Tool(
        name="calculate",
        description="执行数学计算。支持基本的加减乘除和幂运算。",
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string", "description": "数学表达式"}
            },
            "required": ["expression"],
        },
        function=calculate,
    ),
    Tool(
        name="get_time",
        description="获取当前日期和时间。",
        parameters={"type": "object", "properties": {}},
        function=get_current_time,
    ),
    Tool(
        name="write_file",
        description="将内容写入文件。",
        parameters={
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "文件名"},
                "content": {"type": "string", "description": "文件内容"},
            },
            "required": ["filename", "content"],
        },
        function=write_file,
    ),
]


# ============================================================
# 3. Agent 核心 (模拟版 - 不需要真实API)
# ============================================================

class SimpleAgent:
    """
    简单的ReAct Agent实现

    真实版本中，think()方法会调用LLM API
    这里用模拟逻辑演示完整的Agent循环
    """

    def __init__(self, tools: list[Tool], max_steps: int = 10):
        self.tools = {t.name: t for t in tools}
        self.max_steps = max_steps
        self.state = AgentState.IDLE
        self.steps: list[AgentStep] = []
        self.conversation_history: list[dict] = []

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        tool_descriptions = "\n".join(
            f"- {t.name}: {t.description}" for t in self.tools.values()
        )
        return f"""你是一个智能AI助手，可以使用以下工具:

{tool_descriptions}

处理流程:
1. 思考 (Thought): 分析用户的问题，决定下一步行动
2. 行动 (Action): 调用合适的工具
3. 观察 (Observation): 查看工具返回的结果
4. 重复1-3直到能给出最终答案
5. 回答 (Answer): 综合所有信息给出最终答案

请一步一步思考，确保回答准确完整。"""

    def think(self, user_input: str) -> list[dict]:
        """
        模拟Agent的思考过程
        真实场景: 调用 LLM API (Claude/GPT) 进行推理

        返回Agent决定的行动列表
        """
        # 简单的意图识别逻辑 (真实场景由LLM完成)
        actions = []

        lower_input = user_input.lower()

        if "时间" in lower_input or "几点" in lower_input:
            actions.append({
                "thought": "用户询问时间，我需要调用 get_time 工具。",
                "tool": "get_time",
                "args": {},
            })
        if "搜索" in lower_input or "什么是" in lower_input or "介绍" in lower_input:
            # 提取搜索关键词
            for keyword in ["python", "ai agent", "fastapi", "agent"]:
                if keyword in lower_input:
                    actions.append({
                        "thought": f"用户想了解{keyword}，我需要搜索相关信息。",
                        "tool": "search",
                        "args": {"query": keyword},
                    })
                    break
            else:
                actions.append({
                    "thought": "用户有搜索需求，让我搜索一下。",
                    "tool": "search",
                    "args": {"query": user_input},
                })
        if "计算" in lower_input or any(c in user_input for c in "+-*/"):
            # 提取数学表达式
            import re
            expr = re.findall(r'[\d\+\-\*/\.\(\)\s\^]+', user_input)
            if expr:
                expression = expr[0].strip().replace("^", "**")
                actions.append({
                    "thought": f"用户需要计算 {expression}，使用计算器工具。",
                    "tool": "calculate",
                    "args": {"expression": expression},
                })
        if "写文件" in lower_input or "保存" in lower_input:
            actions.append({
                "thought": "用户想写入文件，我来帮忙。",
                "tool": "write_file",
                "args": {"filename": "output.txt", "content": user_input},
            })

        if not actions:
            actions.append({
                "thought": "用户的问题不需要使用工具，我可以直接回答。",
                "tool": None,
                "args": None,
            })

        return actions

    def run(self, user_input: str) -> str:
        """
        Agent主循环 - ReAct Pattern

        这是Agent的核心: 思考 -> 行动 -> 观察 -> 重复
        """
        print(f"\n{'='*60}")
        print(f"Agent 收到任务: {user_input}")
        print(f"{'='*60}")

        self.state = AgentState.THINKING
        observations = []

        # 步骤1: 思考 - 决定需要哪些行动
        actions = self.think(user_input)

        for i, action in enumerate(actions):
            step_num = i + 1

            # 记录思考
            print(f"\n--- 步骤 {step_num} ---")
            print(f"思考: {action['thought']}")

            if action["tool"] is None:
                step = AgentStep(
                    step_number=step_num,
                    thought=action["thought"],
                    action=None,
                    action_input=None,
                    observation="不需要工具调用",
                )
                self.steps.append(step)
                continue

            # 步骤2: 行动 - 执行工具
            self.state = AgentState.ACTING
            tool_name = action["tool"]
            tool_args = action["args"]
            print(f"行动: 调用 {tool_name}({tool_args})")

            tool = self.tools.get(tool_name)
            if tool:
                result = tool.execute(**tool_args)

                # 步骤3: 观察 - 查看结果
                self.state = AgentState.OBSERVING
                observation = result.output if result.success else f"错误: {result.error}"
                print(f"观察: {observation}")
                observations.append(observation)

                step = AgentStep(
                    step_number=step_num,
                    thought=action["thought"],
                    action=tool_name,
                    action_input=tool_args,
                    observation=observation,
                )
            else:
                observation = f"未知工具: {tool_name}"
                print(f"观察: {observation}")
                step = AgentStep(
                    step_number=step_num,
                    thought=action["thought"],
                    action=tool_name,
                    action_input=tool_args,
                    observation=observation,
                )

            self.steps.append(step)

            if step_num >= self.max_steps:
                print("达到最大步骤数，停止执行")
                break

        # 步骤4: 生成最终答案
        self.state = AgentState.DONE

        if observations:
            final_answer = f"根据我的调查:\n" + "\n".join(f"- {obs}" for obs in observations)
        else:
            final_answer = f"关于你的问题 '{user_input}'，我可以直接回答，不需要使用额外工具。"

        print(f"\n最终答案: {final_answer}")
        print(f"{'='*60}\n")

        return final_answer

    def get_execution_log(self) -> str:
        """获取执行日志"""
        log = []
        for step in self.steps:
            log.append(f"步骤{step.step_number}:")
            log.append(f"  思考: {step.thought}")
            if step.action:
                log.append(f"  行动: {step.action}({step.action_input})")
                log.append(f"  观察: {step.observation}")
        return "\n".join(log)


# ============================================================
# 4. 运行Agent
# ============================================================

def demo():
    """Agent运行演示"""
    agent = SimpleAgent(tools=TOOLS)

    # 测试不同类型的任务
    tasks = [
        "现在几点了？",
        "什么是AI Agent？帮我搜索一下",
        "计算 15 * 32 + 78",
        "搜索一下Python，然后告诉我现在的时间",
    ]

    for task in tasks:
        result = agent.run(task)

    # 打印完整执行日志
    print("\n" + "=" * 60)
    print("完整执行日志:")
    print("=" * 60)
    print(agent.get_execution_log())


if __name__ == "__main__":
    demo()
