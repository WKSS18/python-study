"""
=============================================================
模块03 - Web后端开发 (FastAPI)
第2节: 流式响应与WebSocket
=============================================================

AI应用的关键特性:
- SSE (Server-Sent Events) 实现流式输出
- WebSocket 实现实时双向通信
"""

import asyncio
import json
import time
from datetime import datetime
from typing import AsyncIterator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="流式响应与WebSocket示例")


# ============================================================
# 1. SSE 流式响应 (Server-Sent Events)
# ============================================================

async def generate_ai_response(prompt: str) -> AsyncIterator[str]:
    """
    模拟AI流式生成
    真实场景: 调用OpenAI/Claude的streaming API
    """
    response_text = f"这是对'{prompt}'的回答。Python是一门非常适合AI开发的语言，它有丰富的生态系统和简洁的语法。"

    # 逐token生成
    tokens = response_text
    for i, char in enumerate(tokens):
        await asyncio.sleep(0.03)  # 模拟生成延迟

        # SSE 格式: "data: {json}\n\n"
        chunk = {
            "id": f"chunk-{i}",
            "object": "chat.completion.chunk",
            "choices": [{
                "delta": {"content": char},
                "index": 0,
                "finish_reason": None,
            }]
        }
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"

    # 结束标记
    yield "data: [DONE]\n\n"


@app.post("/v1/chat/stream")
async def chat_stream(prompt: str = "你好"):
    """
    流式聊天接口 - 兼容OpenAI的SSE格式

    测试: curl -N http://localhost:8000/v1/chat/stream?prompt=你好
    """
    return StreamingResponse(
        generate_ai_response(prompt),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# ============================================================
# 2. WebSocket 实时通信
# ============================================================

class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"新连接, 当前连接数: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        print(f"断开连接, 当前连接数: {len(self.active_connections)}")

    async def send_personal(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        """广播消息给所有连接的客户端"""
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket 聊天端点

    测试方法 (需要websocat工具或浏览器控制台):
        websocat ws://localhost:8000/ws/chat

    或在浏览器控制台:
        ws = new WebSocket("ws://localhost:8000/ws/chat")
        ws.onmessage = (e) => console.log(e.data)
        ws.send(JSON.stringify({type: "chat", content: "你好"}))
    """
    await manager.connect(websocket)
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            message = json.loads(data)

            if message.get("type") == "chat":
                content = message.get("content", "")

                # 发送"正在思考"状态
                await manager.send_personal(
                    json.dumps({"type": "status", "content": "thinking"}),
                    websocket
                )

                # 模拟AI流式响应
                response = f"收到你的消息: '{content}'. 这是AI的回复。"
                for char in response:
                    await asyncio.sleep(0.03)
                    await manager.send_personal(
                        json.dumps({"type": "token", "content": char}),
                        websocket
                    )

                # 发送完成标记
                await manager.send_personal(
                    json.dumps({"type": "done"}),
                    websocket
                )

            elif message.get("type") == "ping":
                await manager.send_personal(
                    json.dumps({"type": "pong", "timestamp": datetime.now().isoformat()}),
                    websocket
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============================================================
# 3. WebSocket 多人聊天室 (可选: Agent协作场景)
# ============================================================

@app.websocket("/ws/room/{room_id}")
async def websocket_room(websocket: WebSocket, room_id: str):
    """多人聊天室 - Agent协作通信的基础"""
    await manager.connect(websocket)

    # 通知其他人
    await manager.broadcast(
        json.dumps({
            "type": "system",
            "content": f"新用户加入了房间 {room_id}",
            "room": room_id,
        })
    )

    try:
        while True:
            data = await websocket.receive_text()
            # 广播给所有人
            await manager.broadcast(
                json.dumps({
                    "type": "message",
                    "content": data,
                    "room": room_id,
                    "timestamp": datetime.now().isoformat(),
                })
            )
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(
            json.dumps({
                "type": "system",
                "content": f"用户离开了房间 {room_id}",
            })
        )


# ============================================================
# 4. HTML 测试页面
# ============================================================

from fastapi.responses import HTMLResponse

@app.get("/test", response_class=HTMLResponse)
async def test_page():
    """提供一个简单的测试页面"""
    return """
    <!DOCTYPE html>
    <html>
    <head><title>WebSocket 测试</title></head>
    <body>
        <h1>AI Chat WebSocket 测试</h1>
        <div id="messages" style="height:300px;overflow-y:auto;border:1px solid #ccc;padding:10px;margin:10px 0;"></div>
        <input id="input" type="text" placeholder="输入消息..." style="width:80%;padding:8px;">
        <button onclick="sendMessage()" style="padding:8px 16px;">发送</button>

        <script>
            const ws = new WebSocket(`ws://${location.host}/ws/chat`);
            const messages = document.getElementById('messages');
            const input = document.getElementById('input');
            let currentResponse = '';

            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                if (data.type === 'status') {
                    messages.innerHTML += `<p style="color:gray;">AI正在思考...</p>`;
                } else if (data.type === 'token') {
                    currentResponse += data.content;
                    // 更新最后一个AI消息
                    const lastP = messages.querySelector('.ai-response:last-child');
                    if (lastP) {
                        lastP.textContent = 'AI: ' + currentResponse;
                    } else {
                        messages.innerHTML += `<p class="ai-response" style="color:blue;">AI: ${currentResponse}</p>`;
                    }
                } else if (data.type === 'done') {
                    currentResponse = '';
                }
                messages.scrollTop = messages.scrollHeight;
            };

            function sendMessage() {
                const text = input.value;
                if (text) {
                    messages.innerHTML += `<p style="color:green;">你: ${text}</p>`;
                    ws.send(JSON.stringify({type: 'chat', content: text}));
                    input.value = '';
                }
            }

            input.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });
        </script>
    </body>
    </html>
    """


if __name__ == "__main__":
    import uvicorn
    print("""
    ==========================================
    流式响应与WebSocket示例
    ==========================================

    启动: uvicorn 02_streaming_and_websocket:app --reload --port 8000

    测试:
        SSE流式:    curl -N "http://localhost:8000/v1/chat/stream?prompt=你好"
        WebSocket: 访问 http://localhost:8000/test
        API文档:    http://localhost:8000/docs
    ==========================================
    """)
    uvicorn.run(app, host="0.0.0.0", port=8000)
