"""
=============================================================
模块06 - AI Agent 开发
第2节: Agent记忆系统
=============================================================

记忆类型:
1. 短期记忆 (Short-term): 当前对话的上下文
2. 长期记忆 (Long-term): 跨会话持久化的知识
3. 工作记忆 (Working): 当前任务的中间状态

本节实现一个完整的记忆系统。
"""

import json
import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from pathlib import Path


# ============================================================
# 1. 短期记忆 - 对话上下文管理
# ============================================================

@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)


class ShortTermMemory:
    """
    短期记忆 - 管理当前对话的上下文

    关键功能:
    - 维护对话历史
    - Token限制管理 (超出时自动截断)
    - 消息摘要 (压缩长对话)
    """

    def __init__(self, max_messages: int = 50, max_tokens: int = 8000):
        self.messages: list[ChatMessage] = []
        self.max_messages = max_messages
        self.max_tokens = max_tokens

    def add(self, role: str, content: str, **metadata):
        """添加消息"""
        self.messages.append(ChatMessage(role=role, content=content, metadata=metadata))
        self._trim()

    def _trim(self):
        """当超出限制时，保留system消息和最近的消息"""
        if len(self.messages) <= self.max_messages:
            return

        # 保留第一条system消息(如果有)和最近的消息
        system_msgs = [m for m in self.messages if m.role == "system"]
        non_system = [m for m in self.messages if m.role != "system"]

        # 保留最近的消息
        keep_count = self.max_messages - len(system_msgs)
        self.messages = system_msgs + non_system[-keep_count:]

    def get_context(self) -> list[dict]:
        """获取发送给LLM的消息列表"""
        return [{"role": m.role, "content": m.content} for m in self.messages]

    def get_last_n(self, n: int) -> list[ChatMessage]:
        """获取最近n条消息"""
        return self.messages[-n:]

    def clear(self):
        """清空记忆"""
        self.messages.clear()

    def summarize(self) -> str:
        """总结当前对话"""
        if not self.messages:
            return "无对话记录"
        topics = set()
        for msg in self.messages:
            if msg.role == "user":
                topics.add(msg.content[:50])
        return f"对话包含{len(self.messages)}条消息，涉及话题: {', '.join(list(topics)[:5])}"

    def __len__(self):
        return len(self.messages)


# ============================================================
# 2. 长期记忆 - 持久化知识库
# ============================================================

@dataclass
class MemoryEntry:
    """记忆条目"""
    id: str
    content: str
    category: str            # fact, preference, experience
    importance: float        # 0-1 重要程度
    access_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_accessed: str = field(default_factory=lambda: datetime.now().isoformat())
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "category": self.category,
            "importance": self.importance,
            "access_count": self.access_count,
            "created_at": self.created_at,
            "last_accessed": self.last_accessed,
            "tags": self.tags,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "MemoryEntry":
        return cls(**data)


class LongTermMemory:
    """
    长期记忆 - 持久化的知识存储

    真实场景中可以使用:
    - 向量数据库 (ChromaDB, Pinecone) 做语义搜索
    - Redis 做快速检索
    - PostgreSQL 做结构化存储

    这里用文件存储演示核心概念。
    """

    def __init__(self, storage_path: str = "agent_memory.json"):
        self.storage_path = Path(storage_path)
        self.memories: dict[str, MemoryEntry] = {}
        self._load()

    def _load(self):
        """从文件加载记忆"""
        if self.storage_path.exists():
            with open(self.storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.memories = {
                    k: MemoryEntry.from_dict(v) for k, v in data.items()
                }

    def _save(self):
        """保存到文件"""
        data = {k: v.to_dict() for k, v in self.memories.items()}
        with open(self.storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _generate_id(self, content: str) -> str:
        """基于内容生成唯一ID"""
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def store(self, content: str, category: str = "fact",
              importance: float = 0.5, tags: list[str] = None) -> str:
        """存储新记忆"""
        memory_id = self._generate_id(content)
        entry = MemoryEntry(
            id=memory_id,
            content=content,
            category=category,
            importance=importance,
            tags=tags or [],
        )
        self.memories[memory_id] = entry
        self._save()
        return memory_id

    def recall(self, query: str, limit: int = 5) -> list[MemoryEntry]:
        """
        检索相关记忆

        简单实现: 关键词匹配
        真实场景: 使用向量相似度搜索(embedding)
        """
        scored_memories = []
        query_words = set(query.lower().split())

        for memory in self.memories.values():
            # 简单的关键词匹配评分
            memory_words = set(memory.content.lower().split())
            tag_words = set(t.lower() for t in memory.tags)
            overlap = len(query_words & (memory_words | tag_words))

            # 综合评分: 关键词匹配 + 重要性 + 新鲜度
            score = overlap * 0.5 + memory.importance * 0.3

            if overlap > 0:
                scored_memories.append((score, memory))

        # 按分数排序
        scored_memories.sort(key=lambda x: x[0], reverse=True)

        # 更新访问记录
        results = []
        for _, memory in scored_memories[:limit]:
            memory.access_count += 1
            memory.last_accessed = datetime.now().isoformat()
            results.append(memory)

        self._save()
        return results

    def forget(self, memory_id: str) -> bool:
        """删除记忆"""
        if memory_id in self.memories:
            del self.memories[memory_id]
            self._save()
            return True
        return False

    def get_important_memories(self, min_importance: float = 0.7) -> list[MemoryEntry]:
        """获取重要记忆"""
        return [
            m for m in self.memories.values()
            if m.importance >= min_importance
        ]

    def stats(self) -> dict:
        """记忆统计"""
        categories = {}
        for m in self.memories.values():
            categories[m.category] = categories.get(m.category, 0) + 1
        return {
            "total": len(self.memories),
            "categories": categories,
        }


# ============================================================
# 3. 工作记忆 - 当前任务状态
# ============================================================

class WorkingMemory:
    """
    工作记忆 - 跟踪当前任务的中间状态

    类似人类的"工作台":
    - 当前正在处理什么
    - 已经完成了哪些步骤
    - 下一步计划做什么
    """

    def __init__(self):
        self.current_task: str | None = None
        self.sub_tasks: list[dict] = []
        self.context: dict = {}  # 任务相关的临时数据
        self.findings: list[str] = []  # 已发现的信息

    def set_task(self, task: str):
        """设置当前任务"""
        self.current_task = task
        self.sub_tasks.clear()
        self.context.clear()
        self.findings.clear()

    def add_sub_task(self, description: str, status: str = "pending"):
        self.sub_tasks.append({
            "description": description,
            "status": status,
            "result": None,
        })

    def complete_sub_task(self, index: int, result: str):
        if 0 <= index < len(self.sub_tasks):
            self.sub_tasks[index]["status"] = "completed"
            self.sub_tasks[index]["result"] = result

    def add_finding(self, finding: str):
        self.findings.append(finding)

    def set_context(self, key: str, value: any):
        self.context[key] = value

    def get_status(self) -> dict:
        completed = sum(1 for t in self.sub_tasks if t["status"] == "completed")
        return {
            "task": self.current_task,
            "progress": f"{completed}/{len(self.sub_tasks)}",
            "findings": len(self.findings),
            "context_keys": list(self.context.keys()),
        }


# ============================================================
# 4. 统一记忆管理器
# ============================================================

class MemoryManager:
    """统一管理三种记忆"""

    def __init__(self, storage_path: str = "agent_memory.json"):
        self.short_term = ShortTermMemory()
        self.long_term = LongTermMemory(storage_path)
        self.working = WorkingMemory()

    def on_user_message(self, content: str):
        """处理用户消息"""
        self.short_term.add("user", content)

    def on_ai_response(self, content: str):
        """处理AI响应"""
        self.short_term.add("assistant", content)

    def remember(self, content: str, importance: float = 0.5,
                 category: str = "fact", tags: list[str] = None) -> str:
        """将信息存入长期记忆"""
        return self.long_term.store(content, category, importance, tags)

    def recall(self, query: str) -> dict:
        """综合检索: 短期 + 长期记忆"""
        # 从短期记忆获取最近上下文
        recent = self.short_term.get_last_n(5)
        recent_context = [{"role": m.role, "content": m.content} for m in recent]

        # 从长期记忆搜索相关信息
        long_term_results = self.long_term.recall(query)
        relevant_knowledge = [m.content for m in long_term_results]

        # 从工作记忆获取当前状态
        working_status = self.working.get_status()

        return {
            "recent_context": recent_context,
            "relevant_knowledge": relevant_knowledge,
            "working_status": working_status,
        }

    def build_context_prompt(self, query: str) -> str:
        """构建包含记忆的上下文提示词"""
        memory = self.recall(query)

        context_parts = []

        if memory["relevant_knowledge"]:
            context_parts.append("## 相关知识")
            for knowledge in memory["relevant_knowledge"]:
                context_parts.append(f"- {knowledge}")

        if memory["working_status"]["task"]:
            status = memory["working_status"]
            context_parts.append(f"\n## 当前任务")
            context_parts.append(f"任务: {status['task']}")
            context_parts.append(f"进度: {status['progress']}")

        return "\n".join(context_parts)


# ============================================================
# 5. 演示
# ============================================================

def demo():
    """记忆系统演示"""
    print("=" * 60)
    print("AI Agent 记忆系统演示")
    print("=" * 60)

    mm = MemoryManager(storage_path="demo_memory.json")

    # 1. 存储一些长期记忆
    print("\n--- 存储长期记忆 ---")
    mm.remember("用户是Python初学者，有Java基础", importance=0.9, category="preference", tags=["用户", "背景"])
    mm.remember("用户对AI Agent开发很感兴趣", importance=0.8, category="preference", tags=["用户", "兴趣"])
    mm.remember("Python的装饰器是一种修改函数行为的语法糖", importance=0.6, category="fact", tags=["python", "装饰器"])
    mm.remember("FastAPI是Python最现代的Web框架", importance=0.6, category="fact", tags=["python", "fastapi", "web"])
    mm.remember("Claude API支持Tool Use功能", importance=0.7, category="fact", tags=["claude", "api", "tool"])

    stats = mm.long_term.stats()
    print(f"记忆统计: {stats}")

    # 2. 模拟对话
    print("\n--- 模拟对话 ---")
    mm.on_user_message("我想学习Python的装饰器")
    mm.on_ai_response("装饰器是Python的一个重要特性，让我来详细解释...")
    mm.on_user_message("给我一个实际的例子")
    mm.on_ai_response("最常见的例子是@timer装饰器...")

    # 3. 设置工作记忆
    print("\n--- 工作记忆 ---")
    mm.working.set_task("教用户理解Python装饰器")
    mm.working.add_sub_task("解释基本概念")
    mm.working.add_sub_task("给出代码示例")
    mm.working.add_sub_task("练习题")
    mm.working.complete_sub_task(0, "已解释装饰器是函数包装函数的语法糖")
    mm.working.complete_sub_task(1, "已给出@timer和@retry的例子")

    print(f"工作状态: {mm.working.get_status()}")

    # 4. 综合检索
    print("\n--- 综合记忆检索 ---")
    query = "用户想学装饰器"
    context = mm.recall(query)
    print(f"检索查询: '{query}'")
    print(f"相关知识: {context['relevant_knowledge']}")
    print(f"最近上下文: {len(context['recent_context'])} 条消息")
    print(f"工作状态: {context['working_status']}")

    # 5. 生成上下文提示词
    print("\n--- 生成上下文提示词 ---")
    prompt = mm.build_context_prompt("装饰器怎么写")
    print(prompt)

    # 清理演示文件
    Path("demo_memory.json").unlink(missing_ok=True)
    print("\n演示完成!")


if __name__ == "__main__":
    demo()
