"""
=============================================================
模块02 - Python进阶特性
第3节: 类型提示与Pydantic数据验证
=============================================================

为什么AI Agent开发需要类型提示和Pydantic:
- LLM的输入输出需要严格的数据结构
- API请求/响应需要验证
- FastAPI 深度集成 Pydantic
- 工具调用的参数定义
"""

from typing import Optional, Union, Literal, TypeVar, Generic
from dataclasses import dataclass
from enum import Enum


# ============================================================
# 1. 类型提示基础 (Type Hints)
# ============================================================

# 基本类型
name: str = "AI Agent"
version: float = 1.0
is_active: bool = True
count: int = 42

# 容器类型 (Python 3.9+ 可以直接用内置类型)
names: list[str] = ["Alice", "Bob"]
scores: dict[str, int] = {"math": 90, "english": 85}
coordinates: tuple[float, float] = (39.9, 116.4)
unique_ids: set[int] = {1, 2, 3}

# Optional - 可能为 None
def find_user(user_id: int) -> Optional[dict]:
    """返回用户信息，找不到返回None"""
    users = {1: {"name": "Alice"}, 2: {"name": "Bob"}}
    return users.get(user_id)

# Union - 多种类型
def process_input(data: Union[str, list[str]]) -> list[str]:
    """接受字符串或字符串列表"""
    if isinstance(data, str):
        return [data]
    return data

# Python 3.10+ 可以用 | 替代 Union
def process_input_new(data: str | list[str]) -> list[str]:
    if isinstance(data, str):
        return [data]
    return data

# Literal - 限定具体值
Role = Literal["system", "user", "assistant"]

def create_message(role: Role, content: str) -> dict:
    return {"role": role, "content": content}

msg = create_message("user", "你好")  # OK
# create_message("admin", "你好")     # 类型检查器会报错

# Callable 类型
from typing import Callable

def apply_fn(data: list[int], fn: Callable[[int], int]) -> list[int]:
    return [fn(x) for x in data]

result = apply_fn([1, 2, 3], lambda x: x * 2)
print(f"apply_fn结果: {result}")


# ============================================================
# 2. 泛型 (Generics)
# ============================================================

T = TypeVar("T")

class Result(Generic[T]):
    """通用结果类型 - 类似 Rust 的 Result"""

    def __init__(self, value: T | None = None, error: str | None = None):
        self._value = value
        self._error = error

    @property
    def is_ok(self) -> bool:
        return self._error is None

    @property
    def value(self) -> T:
        if self._error:
            raise ValueError(f"Result contains error: {self._error}")
        return self._value

    @property
    def error(self) -> str | None:
        return self._error

    @classmethod
    def ok(cls, value: T) -> "Result[T]":
        return cls(value=value)

    @classmethod
    def err(cls, error: str) -> "Result[T]":
        return cls(error=error)

    def __repr__(self):
        if self.is_ok:
            return f"Ok({self._value!r})"
        return f"Err({self._error!r})"


# 使用
success: Result[dict] = Result.ok({"name": "Alice"})
failure: Result[dict] = Result.err("用户不存在")

print(f"成功: {success}, is_ok={success.is_ok}")
print(f"失败: {failure}, is_ok={failure.is_ok}")


# ============================================================
# 3. 枚举 (Enum) - 定义有限选项
# ============================================================

class ModelType(str, Enum):
    """模型类型枚举 - 继承str让它可以直接当字符串用"""
    GPT4 = "gpt-4"
    GPT35 = "gpt-3.5-turbo"
    CLAUDE3_OPUS = "claude-3-opus"
    CLAUDE3_SONNET = "claude-3-sonnet"

class AgentState(Enum):
    """Agent状态枚举"""
    IDLE = "idle"
    THINKING = "thinking"
    ACTING = "acting"
    DONE = "done"
    ERROR = "error"

print(f"\n模型: {ModelType.CLAUDE3_OPUS}")
print(f"模型值: {ModelType.CLAUDE3_OPUS.value}")
print(f"是字符串: {isinstance(ModelType.CLAUDE3_OPUS, str)}")


# ============================================================
# 4. Pydantic - 数据验证 (AI开发的核心工具)
# ============================================================

from pydantic import BaseModel, Field, field_validator, model_validator


class Message(BaseModel):
    """聊天消息 - 带自动验证"""
    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1, description="消息内容")
    name: str | None = Field(default=None, description="发送者名称")

# 正常创建
msg = Message(role="user", content="你好")
print(f"\n消息: {msg}")
print(f"JSON: {msg.model_dump_json()}")  # 序列化为JSON

# 从字典创建
msg2 = Message.model_validate({"role": "assistant", "content": "你好！"})
print(f"从字典: {msg2}")

# 验证失败会抛出详细错误
try:
    bad_msg = Message(role="admin", content="")  # role不合法, content太短
except Exception as e:
    print(f"验证错误: {e}")


# ============================================================
# 5. 复杂的Pydantic模型 (AI Agent常用)
# ============================================================

class ToolCall(BaseModel):
    """工具调用定义"""
    name: str = Field(..., description="工具名称")
    arguments: dict = Field(default_factory=dict, description="工具参数")

class ChatRequest(BaseModel):
    """聊天请求 - 完整的API请求模型"""
    model: ModelType = Field(default=ModelType.CLAUDE3_SONNET)
    messages: list[Message] = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1, le=100000)
    tools: list[ToolCall] | None = None
    stream: bool = False

    @field_validator("messages")
    @classmethod
    def validate_messages(cls, v):
        """确保第一条消息是system或user"""
        if v[0].role not in ("system", "user"):
            raise ValueError("第一条消息必须是system或user")
        return v

    @model_validator(mode="after")
    def validate_stream_tokens(self):
        """流式模式下限制max_tokens"""
        if self.stream and self.max_tokens > 8192:
            self.max_tokens = 8192
        return self


# 创建请求
request = ChatRequest(
    model=ModelType.CLAUDE3_OPUS,
    messages=[
        Message(role="system", content="你是AI助手"),
        Message(role="user", content="写一首诗"),
    ],
    temperature=0.9,
    stream=True,
)

print(f"\n请求模型: {request.model}")
print(f"消息数: {len(request.messages)}")
print(f"流式: {request.stream}")
print(f"max_tokens: {request.max_tokens}")  # 被validator限制为8192


# ============================================================
# 6. Pydantic 嵌套模型 + JSON Schema
# ============================================================

class FunctionParameter(BaseModel):
    """函数参数定义"""
    name: str
    type: str
    description: str
    required: bool = True

class FunctionDefinition(BaseModel):
    """函数定义 - 用于LLM的Function Calling"""
    name: str
    description: str
    parameters: list[FunctionParameter]

    def to_openai_schema(self) -> dict:
        """转换为OpenAI的function calling格式"""
        properties = {}
        required = []
        for param in self.parameters:
            properties[param.name] = {
                "type": param.type,
                "description": param.description,
            }
            if param.required:
                required.append(param.name)

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required,
                }
            }
        }


# 定义一个搜索工具
search_fn = FunctionDefinition(
    name="web_search",
    description="搜索互联网获取信息",
    parameters=[
        FunctionParameter(name="query", type="string", description="搜索关键词"),
        FunctionParameter(name="limit", type="integer", description="结果数量", required=False),
    ]
)

import json
print("\nOpenAI Function Schema:")
print(json.dumps(search_fn.to_openai_schema(), indent=2, ensure_ascii=False))

# Pydantic 自动生成 JSON Schema
print("\nPydantic JSON Schema:")
print(json.dumps(Message.model_json_schema(), indent=2))


# ============================================================
# 7. 实战: Agent配置系统
# ============================================================

class RetryConfig(BaseModel):
    max_attempts: int = Field(default=3, ge=1, le=10)
    base_delay: float = Field(default=1.0, ge=0.1)
    exponential: bool = True

class ToolConfig(BaseModel):
    name: str
    enabled: bool = True
    timeout: float = Field(default=30.0, ge=1.0)

class AgentConfig(BaseModel):
    """完整的Agent配置"""
    name: str = Field(..., min_length=1, max_length=50)
    model: ModelType = ModelType.CLAUDE3_SONNET
    system_prompt: str = "你是一个有用的AI助手。"
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096, ge=1)
    tools: list[ToolConfig] = Field(default_factory=list)
    retry: RetryConfig = Field(default_factory=RetryConfig)

    @property
    def enabled_tools(self) -> list[ToolConfig]:
        return [t for t in self.tools if t.enabled]


# 从JSON/字典加载配置
config_data = {
    "name": "研究助手",
    "model": "claude-3-opus",
    "temperature": 0.3,
    "tools": [
        {"name": "search", "enabled": True, "timeout": 60},
        {"name": "calculator", "enabled": True},
        {"name": "code_exec", "enabled": False},
    ],
    "retry": {"max_attempts": 5, "exponential": True}
}

config = AgentConfig.model_validate(config_data)
print(f"\nAgent配置:")
print(f"  名称: {config.name}")
print(f"  模型: {config.model}")
print(f"  启用的工具: {[t.name for t in config.enabled_tools]}")
print(f"  重试次数: {config.retry.max_attempts}")

# 导出为JSON
print(f"\n导出JSON:\n{config.model_dump_json(indent=2)}")


print("\n" + "=" * 50)
print("第3节完成! Pydantic是AI Agent开发的数据基础设施")
