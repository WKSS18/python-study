"""
=============================================================
模块07 - 全栈实战项目
数据模型层 (Models)
=============================================================

这是一个完整的 AI Agent 聊天应用:
- 用户管理
- 多轮对话
- 工具调用
- 流式响应
"""

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field


# ============================================================
# API 请求/响应模型
# ============================================================

class MessageCreate(BaseModel):
    """发送消息的请求"""
    role: Literal["user", "system"] = "user"
    content: str = Field(..., min_length=1, max_length=10000)


class ConversationCreate(BaseModel):
    """创建对话的请求"""
    title: str = Field(default="新对话", max_length=200)
    system_prompt: str = Field(
        default="你是一个有用的AI助手，可以使用工具来帮助用户。",
        max_length=5000,
    )
    model: str = "claude-3-sonnet"


class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    role: str
    content: str
    tool_calls: Optional[list[dict]] = None
    created_at: str


class ConversationResponse(BaseModel):
    """对话响应"""
    id: int
    title: str
    model: str
    message_count: int
    created_at: str
    updated_at: str


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1)
    stream: bool = False


class ToolDefinition(BaseModel):
    """工具定义"""
    name: str
    description: str
    parameters: dict


class AgentConfig(BaseModel):
    """Agent配置"""
    model: str = "claude-3-sonnet"
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=1, le=100000)
    tools_enabled: bool = True
    system_prompt: str = "你是一个有用的AI助手。"
