"""
=============================================================
模块06 - AI Agent 开发
第3节: 多Agent协作系统
=============================================================

多Agent模式:
1. 顺序链 (Chain): A -> B -> C
2. 路由器 (Router): 根据任务分发给不同Agent
3. 协作 (Collaboration): 多个Agent讨论达成共识
4. 监督者 (Supervisor): 一个Agent管理其他Agent
"""

from dataclasses import dataclass, field
from typing import Callable
from datetime import datetime
import json


# ============================================================
# 1. Agent基础定义
# ============================================================

@dataclass
class AgentMessage:
    """Agent间通信的消息"""
    sender: str
    receiver: str
    content: str
    msg_type: str = "text"  # text, task, result, feedback
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class BaseAgent:
    """Agent基类"""

    def __init__(self, name: str, role: str, description: str):
        self.name = name
        self.role = role
        self.description = description
        self.inbox: list[AgentMessage] = []
        self.outbox: list[AgentMessage] = []

    def receive(self, message: AgentMessage):
        """接收消息"""
        self.inbox.append(message)

    def send(self, receiver: str, content: str, msg_type: str = "text") -> AgentMessage:
        """发送消息"""
        msg = AgentMessage(
            sender=self.name,
            receiver=receiver,
            content=content,
            msg_type=msg_type,
        )
        self.outbox.append(msg)
        return msg

    def process(self, task: str) -> str:
        """处理任务 (子类实现)"""
        raise NotImplementedError

    def __repr__(self):
        return f"Agent({self.name}, role={self.role})"


# ============================================================
# 2. 专业Agent实现
# ============================================================

class ResearchAgent(BaseAgent):
    """研究Agent - 负责信息收集"""

    def __init__(self):
        super().__init__(
            name="Researcher",
            role="研究员",
            description="负责搜索和收集信息",
        )

    def process(self, task: str) -> str:
        """模拟研究过程"""
        print(f"  [{self.name}] 正在研究: {task}")

        # 模拟搜索和整理
        if "python" in task.lower():
            return "研究发现: Python是最流行的AI开发语言，拥有丰富的机器学习和深度学习生态系统，包括PyTorch、TensorFlow、LangChain等。"
        elif "agent" in task.lower():
            return "研究发现: AI Agent是能够自主决策和行动的系统，核心组件包括LLM推理、工具调用、记忆管理和规划能力。"
        else:
            return f"研究发现: 关于'{task}'的相关信息已收集完成。"


class WriterAgent(BaseAgent):
    """写作Agent - 负责内容创作"""

    def __init__(self):
        super().__init__(
            name="Writer",
            role="写手",
            description="负责撰写和组织内容",
        )

    def process(self, task: str) -> str:
        print(f"  [{self.name}] 正在撰写: {task[:50]}...")
        return f"【文章】\n{task}\n\n基于以上研究内容，我整理了一篇清晰的说明文档。文档涵盖了核心概念、实际应用和最佳实践。"


class ReviewerAgent(BaseAgent):
    """审核Agent - 负责质量审核"""

    def __init__(self):
        super().__init__(
            name="Reviewer",
            role="审核员",
            description="负责审核内容质量",
        )

    def process(self, task: str) -> str:
        print(f"  [{self.name}] 正在审核...")

        # 模拟审核
        issues = []
        if len(task) < 50:
            issues.append("内容过短，需要补充更多细节")
        if "例子" not in task and "示例" not in task:
            issues.append("建议添加实际示例")

        if issues:
            return f"审核意见: {'; '.join(issues)}"
        return "审核通过: 内容质量良好，可以发布。"


class CoderAgent(BaseAgent):
    """编码Agent - 负责写代码"""

    def __init__(self):
        super().__init__(
            name="Coder",
            role="程序员",
            description="负责编写和调试代码",
        )

    def process(self, task: str) -> str:
        print(f"  [{self.name}] 正在编码...")

        if "装饰器" in task or "decorator" in task.lower():
            return """```python
import functools
import time

def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 耗时 {time.time()-start:.2f}s")
        return result
    return wrapper

@timer
def slow_function():
    time.sleep(1)
    return "done"
```"""
        return f"```python\n# 根据需求编写的代码\nprint('Task: {task[:30]}')\n```"


# ============================================================
# 3. 顺序链模式 (Chain)
# ============================================================

class AgentChain:
    """
    顺序链: 任务依次经过多个Agent处理

    研究 -> 写作 -> 审核
    """

    def __init__(self, agents: list[BaseAgent]):
        self.agents = agents

    def run(self, initial_task: str) -> str:
        print(f"\n{'='*60}")
        print(f"Agent Chain 开始执行")
        print(f"任务: {initial_task}")
        print(f"流程: {' -> '.join(a.name for a in self.agents)}")
        print(f"{'='*60}")

        current_input = initial_task

        for i, agent in enumerate(self.agents):
            print(f"\n--- 步骤 {i+1}: {agent.name} ({agent.role}) ---")
            current_input = agent.process(current_input)
            print(f"  输出: {current_input[:100]}...")

        print(f"\n{'='*60}")
        print("Chain 执行完成")
        print(f"{'='*60}")

        return current_input


# ============================================================
# 4. 路由器模式 (Router)
# ============================================================

class AgentRouter:
    """
    路由器: 根据任务类型分发给不同的Agent

    真实场景中用LLM来判断任务类型
    """

    def __init__(self):
        self.agents: dict[str, BaseAgent] = {}
        self.routes: dict[str, str] = {}  # 关键词 -> agent名称

    def register(self, agent: BaseAgent, keywords: list[str]):
        """注册Agent和对应的关键词路由"""
        self.agents[agent.name] = agent
        for keyword in keywords:
            self.routes[keyword.lower()] = agent.name

    def route(self, task: str) -> BaseAgent | None:
        """根据任务内容选择Agent"""
        task_lower = task.lower()
        for keyword, agent_name in self.routes.items():
            if keyword in task_lower:
                return self.agents[agent_name]
        return None

    def run(self, task: str) -> str:
        print(f"\n--- 路由器处理任务 ---")
        print(f"任务: {task}")

        agent = self.route(task)
        if agent:
            print(f"路由到: {agent.name} ({agent.role})")
            return agent.process(task)
        else:
            print("未找到匹配的Agent，使用默认处理")
            return f"无法处理: {task}"


# ============================================================
# 5. 监督者模式 (Supervisor)
# ============================================================

class Supervisor:
    """
    监督者模式: 一个"管理Agent"协调多个"工作Agent"

    Supervisor 负责:
    1. 分解任务
    2. 分配给合适的Agent
    3. 收集结果
    4. 综合输出
    """

    def __init__(self, name: str = "Supervisor"):
        self.name = name
        self.workers: dict[str, BaseAgent] = {}

    def add_worker(self, agent: BaseAgent):
        self.workers[agent.name] = agent

    def plan(self, task: str) -> list[dict]:
        """
        分解任务并分配
        真实场景: 用LLM来分析和分解任务
        """
        print(f"  [{self.name}] 分析任务: {task}")

        # 简单的任务分解逻辑
        steps = []

        if "研究" in task or "了解" in task or "调查" in task:
            steps.append({"agent": "Researcher", "task": task})

        if "写" in task or "文章" in task or "文档" in task:
            steps.append({"agent": "Researcher", "task": f"收集关于 {task} 的资料"})
            steps.append({"agent": "Writer", "task": "基于研究结果撰写内容"})

        if "代码" in task or "编程" in task or "实现" in task:
            steps.append({"agent": "Coder", "task": task})

        # 总是加上审核步骤
        steps.append({"agent": "Reviewer", "task": "审核最终输出"})

        if not steps:
            steps = [
                {"agent": "Researcher", "task": task},
                {"agent": "Reviewer", "task": "审核结果"},
            ]

        return steps

    def run(self, task: str) -> str:
        """执行监督者模式"""
        print(f"\n{'='*60}")
        print(f"[{self.name}] 收到任务: {task}")
        print(f"可用工作者: {list(self.workers.keys())}")
        print(f"{'='*60}")

        # 1. 分解任务
        plan = self.plan(task)
        print(f"\n  [{self.name}] 执行计划:")
        for i, step in enumerate(plan):
            print(f"    {i+1}. {step['agent']}: {step['task'][:50]}")

        # 2. 按计划执行
        results = []
        accumulated_context = ""

        for i, step in enumerate(plan):
            agent_name = step["agent"]
            agent = self.workers.get(agent_name)

            if not agent:
                print(f"\n  [{self.name}] 警告: Agent '{agent_name}' 不存在，跳过")
                continue

            print(f"\n--- 执行步骤 {i+1}: {agent_name} ---")

            # 将之前的结果作为上下文传入
            task_with_context = step["task"]
            if accumulated_context:
                task_with_context = f"{step['task']}\n\n之前的结果:\n{accumulated_context}"

            result = agent.process(task_with_context)
            results.append({"agent": agent_name, "result": result})
            accumulated_context += f"\n{agent_name}: {result}"

        # 3. 综合结果
        print(f"\n  [{self.name}] 综合所有结果...")
        final_output = self._synthesize(task, results)

        print(f"\n{'='*60}")
        print(f"[{self.name}] 任务完成!")
        print(f"{'='*60}")

        return final_output

    def _synthesize(self, original_task: str, results: list[dict]) -> str:
        """综合多个Agent的结果"""
        parts = [f"任务: {original_task}\n"]
        for r in results:
            parts.append(f"[{r['agent']}] {r['result']}")
        return "\n\n".join(parts)


# ============================================================
# 6. 运行演示
# ============================================================

def demo():
    # 创建Agent实例
    researcher = ResearchAgent()
    writer = WriterAgent()
    reviewer = ReviewerAgent()
    coder = CoderAgent()

    # --- 演示1: 顺序链 ---
    print("\n" + "#" * 60)
    print("# 演示1: 顺序链 (Chain)")
    print("#" * 60)
    chain = AgentChain([researcher, writer, reviewer])
    result = chain.run("写一篇关于Python AI Agent的介绍")
    print(f"\n最终结果: {result[:200]}...")

    # --- 演示2: 路由器 ---
    print("\n" + "#" * 60)
    print("# 演示2: 路由器 (Router)")
    print("#" * 60)
    router = AgentRouter()
    router.register(researcher, ["搜索", "研究", "查找", "了解"])
    router.register(writer, ["写", "撰写", "文章"])
    router.register(coder, ["代码", "编程", "实现", "写代码"])
    router.register(reviewer, ["审核", "检查", "review"])

    tasks = [
        "帮我研究一下AI Agent的架构",
        "写一篇Python教程",
        "帮我写代码实现一个装饰器",
        "审核一下这篇文章",
    ]
    for task in tasks:
        result = router.run(task)

    # --- 演示3: 监督者 ---
    print("\n" + "#" * 60)
    print("# 演示3: 监督者 (Supervisor)")
    print("#" * 60)
    supervisor = Supervisor()
    supervisor.add_worker(researcher)
    supervisor.add_worker(writer)
    supervisor.add_worker(reviewer)
    supervisor.add_worker(coder)

    result = supervisor.run("研究Python装饰器并写一篇教程文档")
    print(f"\n最终输出:\n{result}")


if __name__ == "__main__":
    demo()
