"""
=============================================================
模块01 - Python核心语法速成
第3节: 类与面向对象
=============================================================

Python OOP vs 其他语言:
- 没有 private/public 关键字 (约定 _ 前缀为私有)
- 支持多继承
- 有 @property, @classmethod, @staticmethod
- dataclass 大幅简化数据类定义
- Protocol 实现鸭子类型的类型检查
"""

from dataclasses import dataclass, field
from typing import Protocol
from abc import ABC, abstractmethod


# ============================================================
# 1. 基本类定义
# ============================================================

class ChatMessage:
    """聊天消息类"""

    # 类变量 (所有实例共享)
    message_count = 0

    def __init__(self, role: str, content: str):
        """构造函数 (相当于其他语言的 constructor)"""
        self.role = role          # 实例变量
        self.content = content
        self._timestamp = None    # _ 前缀表示"私有"(约定，非强制)
        ChatMessage.message_count += 1

    def __str__(self) -> str:
        """定义 print() 时的输出格式"""
        return f"[{self.role}]: {self.content}"

    def __repr__(self) -> str:
        """定义调试时的输出格式"""
        return f"ChatMessage(role='{self.role}', content='{self.content[:20]}...')"

    def word_count(self) -> int:
        """实例方法"""
        return len(self.content.split())

    @classmethod
    def from_dict(cls, data: dict) -> "ChatMessage":
        """类方法 - 替代构造函数 (工厂模式)"""
        return cls(role=data["role"], content=data["content"])

    @staticmethod
    def is_valid_role(role: str) -> bool:
        """静态方法 - 不需要访问实例或类"""
        return role in ("system", "user", "assistant")


# 使用
msg = ChatMessage("user", "Python怎么学？")
print(msg)                          # [user]: Python怎么学？
print(f"字数: {msg.word_count()}")

# 从字典创建 (在处理API响应时很常用)
msg2 = ChatMessage.from_dict({"role": "assistant", "content": "建议从基础语法开始..."})
print(msg2)
print(f"总消息数: {ChatMessage.message_count}")


# ============================================================
# 2. 继承
# ============================================================

class Tool:
    """Agent工具基类"""

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def execute(self, **kwargs) -> str:
        raise NotImplementedError("子类必须实现 execute 方法")

    def __str__(self):
        return f"Tool({self.name})"


class SearchTool(Tool):
    """搜索工具"""

    def __init__(self):
        super().__init__(
            name="search",
            description="搜索互联网获取信息"
        )
        self.search_engine = "Google"

    def execute(self, query: str = "", **kwargs) -> str:
        return f"[{self.search_engine}] 搜索结果: '{query}' 找到 10 条结果"


class CalculatorTool(Tool):
    """计算器工具"""

    def __init__(self):
        super().__init__(
            name="calculator",
            description="执行数学计算"
        )

    def execute(self, expression: str = "", **kwargs) -> str:
        try:
            # 注意: 实际项目中不要用eval，这里仅做演示
            result = eval(expression)
            return f"计算结果: {expression} = {result}"
        except Exception as e:
            return f"计算错误: {e}"


# 多态
tools: list[Tool] = [SearchTool(), CalculatorTool()]
for tool in tools:
    print(f"\n工具: {tool.name} - {tool.description}")

print(tools[0].execute(query="Python教程"))
print(tools[1].execute(expression="2 ** 10"))


# ============================================================
# 3. @property - 属性访问器
# ============================================================

class Conversation:
    """对话管理"""

    def __init__(self):
        self._messages: list[ChatMessage] = []
        self._max_tokens = 4096

    @property
    def messages(self) -> list[ChatMessage]:
        """只读属性"""
        return self._messages.copy()

    @property
    def token_count(self) -> int:
        """计算属性 - 看起来像属性，实际是方法"""
        return sum(len(m.content) for m in self._messages)

    @property
    def is_full(self) -> bool:
        return self.token_count >= self._max_tokens

    def add_message(self, role: str, content: str):
        if self.is_full:
            print("对话已满，无法添加")
            return
        self._messages.append(ChatMessage(role, content))


conv = Conversation()
conv.add_message("user", "你好")
conv.add_message("assistant", "你好！有什么可以帮你的？")
print(f"\n消息数: {len(conv.messages)}")
print(f"Token数: {conv.token_count}")    # 像属性一样访问，不需要()
print(f"已满: {conv.is_full}")


# ============================================================
# 4. dataclass - 数据类 (Python 3.7+, 强烈推荐!)
# ============================================================

# 传统写法需要手写 __init__, __repr__, __eq__ 等
# dataclass 自动生成这些方法

@dataclass
class AgentConfig:
    """Agent配置 - 使用dataclass自动生成样板代码"""
    name: str
    model: str = "claude-3-sonnet"
    temperature: float = 0.7
    max_tokens: int = 4096
    tools: list[str] = field(default_factory=list)  # 可变默认值要用field
    system_prompt: str = "你是一个有用的AI助手。"

    @property
    def is_creative(self) -> bool:
        return self.temperature > 0.8


# 自动生成 __init__, 可以用关键字参数创建
config = AgentConfig(
    name="写作助手",
    model="claude-3-opus",
    temperature=0.9,
    tools=["search", "write"]
)
print(f"\n配置: {config}")           # 自动生成 __repr__
print(f"创意模式: {config.is_creative}")

# 自动生成 __eq__
config2 = AgentConfig(name="写作助手", model="claude-3-opus", temperature=0.9, tools=["search", "write"])
print(f"配置相等: {config == config2}")  # True


# ============================================================
# 5. Protocol - 结构化类型 (鸭子类型 + 类型检查)
# ============================================================

class Executable(Protocol):
    """定义接口: 任何有 execute 方法的对象"""
    def execute(self, **kwargs) -> str: ...

class Describable(Protocol):
    """定义接口: 任何有 description 属性的对象"""
    @property
    def description(self) -> str: ...

# 不需要显式继承Protocol，只要结构匹配就行 (鸭子类型)
class WebScraper:
    """这个类没有继承任何东西，但符合 Executable 协议"""

    @property
    def description(self) -> str:
        return "网页抓取工具"

    def execute(self, url: str = "", **kwargs) -> str:
        return f"抓取 {url} 的内容..."


def run_tool(tool: Executable) -> str:
    """接受任何符合 Executable 协议的对象"""
    return tool.execute()

scraper = WebScraper()
print(f"\n{run_tool(scraper)}")


# ============================================================
# 6. 抽象基类 (ABC) - 强制子类实现方法
# ============================================================

class BaseAgent(ABC):
    """Agent抽象基类 - 定义Agent必须实现的接口"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def think(self, input_text: str) -> str:
        """思考并决定下一步行动"""
        ...

    @abstractmethod
    async def act(self, action: str) -> str:
        """执行行动"""
        ...

    def __str__(self):
        return f"Agent({self.name})"


# ============================================================
# 7. 魔术方法 (Dunder Methods) - 让类更Pythonic
# ============================================================

@dataclass
class MessageQueue:
    """消息队列 - 演示常用魔术方法"""
    _messages: list[str] = field(default_factory=list)

    def __len__(self) -> int:
        """支持 len(queue)"""
        return len(self._messages)

    def __getitem__(self, index) -> str:
        """支持 queue[0], queue[-1]"""
        return self._messages[index]

    def __iter__(self):
        """支持 for msg in queue"""
        return iter(self._messages)

    def __contains__(self, item: str) -> bool:
        """支持 'hello' in queue"""
        return item in self._messages

    def __iadd__(self, message: str):
        """支持 queue += 'new message'"""
        self._messages.append(message)
        return self

    def __bool__(self) -> bool:
        """支持 if queue: (非空为True)"""
        return len(self._messages) > 0


queue = MessageQueue()
queue += "第一条消息"
queue += "第二条消息"
queue += "第三条消息"

print(f"\n队列长度: {len(queue)}")
print(f"第一条: {queue[0]}")
print(f"包含'第一条消息': {'第一条消息' in queue}")
print(f"非空: {bool(queue)}")

print("遍历队列:")
for msg in queue:
    print(f"  - {msg}")


print("\n" + "=" * 50)
print("第3节完成! Python的OOP非常灵活，dataclass和Protocol是AI开发中最常用的")
