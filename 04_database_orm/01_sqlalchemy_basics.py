"""
=============================================================
模块04 - 数据库与ORM
第1节: SQLAlchemy 基础
=============================================================

为什么AI Agent需要数据库:
- 存储对话历史 (Memory)
- 用户管理与认证
- Agent配置持久化
- 工具调用日志
- 向量存储 (RAG)

SQLAlchemy 2.0 是Python最强大的ORM框架。
"""

import asyncio
from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, ForeignKey, func, select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ============================================================
# 1. 定义数据模型 (SQLAlchemy 2.0 风格)
# ============================================================

class Base(DeclarativeBase):
    """所有模型的基类"""
    pass


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    api_key: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # 关系: 一个用户有多个对话
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="user")

    def __repr__(self):
        return f"User(id={self.id}, username='{self.username}')"


class Conversation(Base):
    """对话表"""
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), default="新对话")
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    model: Mapped[str] = mapped_column(String(50), default="claude-3-sonnet")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    # 关系
    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", order_by="Message.id")

    def __repr__(self):
        return f"Conversation(id={self.id}, title='{self.title}')"


class Message(Base):
    """消息表"""
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    role: Mapped[str] = mapped_column(String(20))  # system, user, assistant
    content: Mapped[str] = mapped_column(Text)
    token_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # 关系
    conversation: Mapped["Conversation"] = relationship(back_populates="messages")

    def __repr__(self):
        return f"Message(id={self.id}, role='{self.role}', content='{self.content[:30]}...')"


# ============================================================
# 2. 数据库引擎与会话
# ============================================================

# 使用 SQLite (异步版本, 适合开发和学习)
# 生产环境建议 PostgreSQL: "postgresql+asyncpg://user:pass@localhost/dbname"
DATABASE_URL = "sqlite+aiosqlite:///./demo_agent.db"

engine = create_async_engine(DATABASE_URL, echo=False)  # echo=True 可查看SQL语句
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """创建所有表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("数据库表已创建")


# ============================================================
# 3. CRUD 操作
# ============================================================

async def create_user(username: str, email: str) -> User:
    """创建用户"""
    async with async_session() as session:
        user = User(username=username, email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        print(f"创建用户: {user}")
        return user


async def get_user_by_username(username: str) -> Optional[User]:
    """按用户名查询"""
    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()


async def create_conversation(user_id: int, title: str) -> Conversation:
    """创建对话"""
    async with async_session() as session:
        conv = Conversation(user_id=user_id, title=title)
        session.add(conv)
        await session.commit()
        await session.refresh(conv)
        print(f"创建对话: {conv}")
        return conv


async def add_message(conversation_id: int, role: str, content: str) -> Message:
    """添加消息"""
    async with async_session() as session:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            token_count=len(content),  # 简化的token计算
        )
        session.add(msg)
        await session.commit()
        await session.refresh(msg)
        return msg


async def get_conversation_history(conversation_id: int) -> list[Message]:
    """获取对话历史"""
    async with async_session() as session:
        result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
        return list(result.scalars().all())


async def get_user_conversations(user_id: int) -> list[Conversation]:
    """获取用户的所有对话"""
    async with async_session() as session:
        result = await session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list(result.scalars().all())


# ============================================================
# 4. 高级查询
# ============================================================

async def search_messages(keyword: str, limit: int = 10) -> list[Message]:
    """搜索消息内容"""
    async with async_session() as session:
        result = await session.execute(
            select(Message)
            .where(Message.content.contains(keyword))
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


async def get_conversation_stats(user_id: int) -> dict:
    """获取用户对话统计"""
    async with async_session() as session:
        # 对话数量
        conv_count = await session.execute(
            select(func.count(Conversation.id))
            .where(Conversation.user_id == user_id)
        )

        # 总消息数
        msg_count = await session.execute(
            select(func.count(Message.id))
            .join(Conversation)
            .where(Conversation.user_id == user_id)
        )

        # 总token数
        total_tokens = await session.execute(
            select(func.sum(Message.token_count))
            .join(Conversation)
            .where(Conversation.user_id == user_id)
        )

        return {
            "conversations": conv_count.scalar() or 0,
            "messages": msg_count.scalar() or 0,
            "total_tokens": total_tokens.scalar() or 0,
        }


# ============================================================
# 5. 运行演示
# ============================================================

async def main():
    """完整演示流程"""
    # 初始化数据库
    await init_db()

    print("\n" + "=" * 50)
    print("SQLAlchemy CRUD 演示")
    print("=" * 50)

    # 创建用户
    user = await create_user("alice", "alice@example.com")

    # 创建对话
    conv = await create_conversation(user.id, "Python学习")

    # 添加消息
    await add_message(conv.id, "system", "你是一个Python教学助手。")
    await add_message(conv.id, "user", "什么是装饰器？")
    await add_message(conv.id, "assistant", "装饰器是Python的一个强大特性，它允许你在不修改函数代码的情况下，给函数添加新的功能。")
    await add_message(conv.id, "user", "给个例子？")
    await add_message(conv.id, "assistant", "当然！最常见的例子是 @timer 装饰器，可以测量函数执行时间。")

    # 查询对话历史
    print("\n--- 对话历史 ---")
    messages = await get_conversation_history(conv.id)
    for msg in messages:
        print(f"  [{msg.role}]: {msg.content[:60]}...")

    # 搜索消息
    print("\n--- 搜索 '装饰器' ---")
    results = await search_messages("装饰器")
    for msg in results:
        print(f"  [{msg.role}]: {msg.content[:60]}...")

    # 统计信息
    print("\n--- 用户统计 ---")
    stats = await get_conversation_stats(user.id)
    print(f"  对话数: {stats['conversations']}")
    print(f"  消息数: {stats['messages']}")
    print(f"  总Token: {stats['total_tokens']}")

    # 清理
    import os
    os.remove("demo_agent.db")
    print("\n演示完成，已清理数据库文件")


if __name__ == "__main__":
    asyncio.run(main())
