"""
=============================================================
模块03 - Web后端开发 (FastAPI)
第1节: FastAPI 基础
=============================================================

FastAPI 是 Python 最现代的 Web 框架:
- 基于类型提示自动生成API文档
- 原生异步支持
- 深度集成Pydantic进行数据验证
- 性能接近 Node.js/Go

运行方式:
    pip install fastapi uvicorn
    uvicorn 01_fastapi_basics:app --reload --port 8000
    然后访问 http://localhost:8000/docs 查看自动生成的API文档
"""

from fastapi import FastAPI, HTTPException, Query, Path, Depends
from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime

# ============================================================
# 1. 创建应用 & 基本路由
# ============================================================

app = FastAPI(
    title="AI Agent API",
    description="AI Agent 全栈学习 - Web API 示例",
    version="1.0.0",
)


# 最简单的GET接口
@app.get("/")
async def root():
    return {"message": "欢迎来到 AI Agent API!", "timestamp": datetime.now().isoformat()}


# 路径参数
@app.get("/users/{user_id}")
async def get_user(user_id: int = Path(..., ge=1, description="用户ID")):
    """获取用户信息 - 路径参数自动类型转换和验证"""
    # 模拟数据
    users = {1: "Alice", 2: "Bob", 3: "Charlie"}
    if user_id not in users:
        raise HTTPException(status_code=404, detail=f"用户 {user_id} 不存在")
    return {"id": user_id, "name": users[user_id]}


# 查询参数
@app.get("/search")
async def search(
    q: str = Query(..., min_length=1, description="搜索关键词"),
    limit: int = Query(default=10, ge=1, le=100, description="结果数量"),
    offset: int = Query(default=0, ge=0, description="偏移量"),
):
    """搜索接口 - 查询参数自动验证"""
    return {
        "query": q,
        "limit": limit,
        "offset": offset,
        "results": [f"结果{i}" for i in range(offset, offset + limit)],
    }


# ============================================================
# 2. 请求体 (Pydantic模型)
# ============================================================

class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1, max_length=10000)

class ChatRequest(BaseModel):
    """聊天请求体"""
    messages: list[ChatMessage] = Field(..., min_length=1)
    model: str = Field(default="claude-3-sonnet", description="模型名称")
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=1, le=100000)
    stream: bool = False

class ChatResponse(BaseModel):
    """聊天响应体"""
    id: str
    model: str
    message: ChatMessage
    usage: dict[str, int]
    created_at: str


@app.post("/v1/chat/completions", response_model=ChatResponse)
async def chat_completions(request: ChatRequest):
    """
    聊天补全接口 - 模拟 OpenAI 兼容 API

    FastAPI 自动:
    1. 验证请求体的类型和约束
    2. 生成 API 文档
    3. 返回格式化的响应
    """
    # 模拟AI响应
    last_user_msg = next(
        (m.content for m in reversed(request.messages) if m.role == "user"),
        ""
    )

    return ChatResponse(
        id="chatcmpl-abc123",
        model=request.model,
        message=ChatMessage(
            role="assistant",
            content=f"这是对 '{last_user_msg[:50]}' 的模拟回复。"
        ),
        usage={"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
        created_at=datetime.now().isoformat(),
    )


# ============================================================
# 3. 依赖注入 (Dependency Injection)
# ============================================================

# 模拟数据库连接
class FakeDB:
    def __init__(self):
        self.data = {"users": {}, "conversations": {}}

fake_db = FakeDB()

# 依赖函数 - 获取数据库连接
async def get_db() -> FakeDB:
    """依赖注入: 提供数据库连接"""
    return fake_db

# 依赖函数 - API Key验证
async def verify_api_key(api_key: str = Query(..., alias="api-key")) -> str:
    """依赖注入: 验证API密钥"""
    valid_keys = {"sk-test-123", "sk-test-456"}
    if api_key not in valid_keys:
        raise HTTPException(status_code=401, detail="无效的API密钥")
    return api_key


@app.get("/protected/data")
async def protected_endpoint(
    api_key: str = Depends(verify_api_key),
    db: FakeDB = Depends(get_db),
):
    """需要API Key认证的受保护接口"""
    return {
        "message": "认证成功",
        "api_key_prefix": api_key[:8] + "...",
        "db_status": "connected",
    }


# ============================================================
# 4. 中间件 (Middleware)
# ============================================================

import time
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware

# CORS中间件 - 允许前端跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 自定义中间件 - 请求计时
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    elapsed = time.time() - start_time
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    return response


# ============================================================
# 5. 错误处理
# ============================================================

class AgentError(Exception):
    """自定义Agent错误"""
    def __init__(self, message: str, code: str = "AGENT_ERROR"):
        self.message = message
        self.code = code

from fastapi.responses import JSONResponse

@app.exception_handler(AgentError)
async def agent_error_handler(request: Request, exc: AgentError):
    """全局Agent错误处理器"""
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        }
    )


@app.get("/agent/run")
async def run_agent(task: str = Query(...)):
    """模拟Agent执行 - 可能抛出自定义错误"""
    if "危险" in task:
        raise AgentError(message="检测到不安全的任务", code="UNSAFE_TASK")
    return {"task": task, "status": "completed", "result": f"完成任务: {task}"}


# ============================================================
# 6. 生命周期事件
# ============================================================

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("应用启动: 初始化资源...")
    # 这里可以初始化数据库连接、加载模型等
    yield
    # 关闭时执行
    print("应用关闭: 清理资源...")

# 注意: 要使用lifespan需要在创建app时传入
# app = FastAPI(lifespan=lifespan)


# ============================================================
# 7. 运行说明
# ============================================================

if __name__ == "__main__":
    import uvicorn
    print("""
    ==========================================
    FastAPI 学习服务器
    ==========================================

    启动方式:
        uvicorn 01_fastapi_basics:app --reload --port 8000

    访问:
        API文档:     http://localhost:8000/docs
        ReDoc文档:   http://localhost:8000/redoc
        健康检查:    http://localhost:8000/

    测试接口:
        curl http://localhost:8000/
        curl http://localhost:8000/users/1
        curl http://localhost:8000/search?q=python&limit=5
        curl -X POST http://localhost:8000/v1/chat/completions \\
             -H "Content-Type: application/json" \\
             -d '{"messages": [{"role": "user", "content": "你好"}]}'
    ==========================================
    """)
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
