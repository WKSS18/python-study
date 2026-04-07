"""
=============================================================
模块07 - 全栈实战项目
FastAPI 应用主文件
=============================================================

完整的AI Agent Web API:
- RESTful接口设计
- 流式响应 (SSE)
- 对话管理
- 工具调用
- 错误处理

运行: uvicorn app.main:app --reload --port 8000
文档: http://localhost:8000/docs
"""

import json
import uuid
from datetime import datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse

from .models import (
    ChatRequest,
    ConversationCreate,
    ConversationResponse,
    MessageResponse,
    AgentConfig,
)
from .agent import ChatAgent
from .tools import registry


# ============================================================
# 应用初始化
# ============================================================

app = FastAPI(
    title="AI Agent API",
    description="一个完整的AI Agent全栈应用",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 内存存储 (生产环境用数据库替代)
conversations: dict[str, dict] = {}
agents: dict[str, ChatAgent] = {}


# ============================================================
# API 路由
# ============================================================

@app.get("/")
async def root():
    return {
        "name": "AI Agent API",
        "version": "1.0.0",
        "endpoints": {
            "创建对话": "POST /conversations",
            "发送消息": "POST /conversations/{id}/chat",
            "流式聊天": "POST /conversations/{id}/chat/stream",
            "查看历史": "GET /conversations/{id}/messages",
            "查看工具": "GET /tools",
            "API文档": "GET /docs",
        }
    }


# --- 对话管理 ---

@app.post("/conversations", response_model=ConversationResponse)
async def create_conversation(req: ConversationCreate):
    """创建新对话"""
    conv_id = str(uuid.uuid4())[:8]

    agent = ChatAgent(
        model=req.model,
        system_prompt=req.system_prompt,
    )
    agents[conv_id] = agent

    conversations[conv_id] = {
        "id": conv_id,
        "title": req.title,
        "model": req.model,
        "created_at": datetime.now().isoformat(),
        "updated_at": datetime.now().isoformat(),
    }

    return ConversationResponse(
        id=int(conv_id, 16) % 100000,  # 简化的ID
        title=req.title,
        model=req.model,
        message_count=0,
        created_at=conversations[conv_id]["created_at"],
        updated_at=conversations[conv_id]["updated_at"],
    )


@app.get("/conversations")
async def list_conversations():
    """列出所有对话"""
    return [
        {
            "id": conv_id,
            "title": conv["title"],
            "model": conv["model"],
            "message_count": len(agents.get(conv_id, ChatAgent()).memory.messages),
            "updated_at": conv["updated_at"],
        }
        for conv_id, conv in conversations.items()
    ]


# --- 聊天 ---

@app.post("/conversations/{conv_id}/chat")
async def chat(conv_id: str, req: ChatRequest):
    """发送消息并获取回复"""
    agent = agents.get(conv_id)
    if not agent:
        raise HTTPException(status_code=404, detail="对话不存在")

    # Agent处理消息
    reply = await agent.chat(req.message)

    # 更新时间
    if conv_id in conversations:
        conversations[conv_id]["updated_at"] = datetime.now().isoformat()

    return {
        "reply": reply,
        "conversation_id": conv_id,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/conversations/{conv_id}/chat/stream")
async def chat_stream(conv_id: str, req: ChatRequest):
    """流式聊天 (SSE)"""
    agent = agents.get(conv_id)
    if not agent:
        raise HTTPException(status_code=404, detail="对话不存在")

    async def generate():
        async for token in agent.chat_stream(req.message):
            data = json.dumps({"token": token}, ensure_ascii=False)
            yield f"data: {data}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/conversations/{conv_id}/messages")
async def get_messages(conv_id: str):
    """获取对话历史"""
    agent = agents.get(conv_id)
    if not agent:
        raise HTTPException(status_code=404, detail="对话不存在")

    return agent.get_conversation_history()


# --- 工具管理 ---

@app.get("/tools")
async def list_tools():
    """列出可用工具"""
    return {
        "tools": registry.get_schemas(),
        "count": len(registry.tool_names),
    }


@app.post("/tools/{tool_name}/execute")
async def execute_tool(tool_name: str, arguments: dict = {}):
    """直接执行工具 (调试用)"""
    result = registry.execute(tool_name, arguments)
    return {
        "tool": tool_name,
        "success": result.success,
        "output": result.output,
        "error": result.error,
    }


# --- 测试页面 ---

@app.get("/chat-ui", response_class=HTMLResponse)
async def chat_ui():
    """简单的聊天测试界面"""
    return """
    <!DOCTYPE html>
    <html lang="zh">
    <head>
        <meta charset="UTF-8">
        <title>AI Agent Chat</title>
        <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; padding: 20px; }
            h1 { text-align: center; margin: 20px 0; color: #333; }
            #chat-box {
                background: white; border-radius: 12px; padding: 20px;
                height: 500px; overflow-y: auto; margin-bottom: 20px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            .message { margin: 10px 0; padding: 10px 15px; border-radius: 10px; max-width: 80%; }
            .user { background: #007AFF; color: white; margin-left: auto; text-align: right; }
            .assistant { background: #E9ECEF; color: #333; }
            .system { background: #FFF3CD; color: #856404; font-size: 0.9em; text-align: center; max-width: 100%; }
            .input-area { display: flex; gap: 10px; }
            #input {
                flex: 1; padding: 12px; border: 2px solid #ddd; border-radius: 8px;
                font-size: 16px; outline: none;
            }
            #input:focus { border-color: #007AFF; }
            button {
                padding: 12px 24px; background: #007AFF; color: white; border: none;
                border-radius: 8px; cursor: pointer; font-size: 16px;
            }
            button:hover { background: #0056b3; }
            .tools { margin-top: 15px; font-size: 0.85em; color: #666; text-align: center; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>AI Agent Chat</h1>
            <div id="chat-box">
                <div class="message system">AI Agent 已就绪。可用工具: 计算、搜索知识库、获取时间、生成代码</div>
            </div>
            <div class="input-area">
                <input id="input" type="text" placeholder="输入消息... (试试: 现在几点了? / 计算 15*32+78 / 什么是RAG?)">
                <button onclick="send()">发送</button>
            </div>
            <div class="tools">
                可用指令: "现在几点" | "计算 表达式" | "什么是 关键词" | "搜索 关键词"
            </div>
        </div>

        <script>
            let convId = null;
            const chatBox = document.getElementById('chat-box');
            const input = document.getElementById('input');

            // 创建对话
            fetch('/conversations', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({title: '测试对话', system_prompt: '你是一个AI助手，可以使用工具帮助用户。'})
            }).then(r => r.json()).then(data => {
                // 从对话列表获取真实ID
                fetch('/conversations').then(r => r.json()).then(list => {
                    if (list.length > 0) convId = list[list.length - 1].id;
                });
            });

            function addMessage(role, content) {
                const div = document.createElement('div');
                div.className = `message ${role}`;
                div.textContent = (role === 'user' ? '你: ' : 'AI: ') + content;
                chatBox.appendChild(div);
                chatBox.scrollTop = chatBox.scrollHeight;
            }

            async function send() {
                const text = input.value.trim();
                if (!text || !convId) return;
                input.value = '';
                addMessage('user', text);

                try {
                    const res = await fetch(`/conversations/${convId}/chat`, {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({message: text})
                    });
                    const data = await res.json();
                    addMessage('assistant', data.reply);
                } catch(e) {
                    addMessage('system', '发送失败: ' + e.message);
                }
            }

            input.addEventListener('keypress', (e) => { if (e.key === 'Enter') send(); });
        </script>
    </body>
    </html>
    """


# ============================================================
# 启动说明
# ============================================================

if __name__ == "__main__":
    import uvicorn
    print("""
    ╔══════════════════════════════════════════╗
    ║       AI Agent 全栈实战项目              ║
    ╠══════════════════════════════════════════╣
    ║                                          ║
    ║  启动命令:                               ║
    ║  cd 07_fullstack_project                 ║
    ║  uvicorn app.main:app --reload           ║
    ║                                          ║
    ║  访问:                                   ║
    ║  API文档:  http://localhost:8000/docs     ║
    ║  聊天界面: http://localhost:8000/chat-ui   ║
    ║                                          ║
    ╚══════════════════════════════════════════╝
    """)
    uvicorn.run(app, host="0.0.0.0", port=8000)
