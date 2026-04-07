"""
=============================================================
模块02 - Python进阶特性
第2节: 异步编程 (async/await)
=============================================================

为什么AI Agent开发必须掌握异步:
- LLM API调用是IO密集型操作 (等待网络响应)
- 同时处理多个用户请求
- 并行调用多个工具
- FastAPI 是异步框架
"""

import asyncio
import time
from typing import AsyncIterator


# ============================================================
# 1. 同步 vs 异步 - 直观对比
# ============================================================

# --- 同步版本: 顺序执行，一个完成才能下一个 ---
def sync_fetch_data(source: str, delay: float) -> str:
    """模拟同步获取数据"""
    print(f"  [同步] 开始获取 {source}...")
    time.sleep(delay)  # 阻塞等待
    print(f"  [同步] {source} 完成")
    return f"{source}的数据"

def sync_main():
    start = time.time()
    r1 = sync_fetch_data("数据库", 1)
    r2 = sync_fetch_data("API", 1)
    r3 = sync_fetch_data("缓存", 1)
    elapsed = time.time() - start
    print(f"  同步总耗时: {elapsed:.2f}s (3个任务顺序执行)\n")

print("--- 同步执行 ---")
sync_main()


# --- 异步版本: 并发执行，等待时切换到其他任务 ---
async def async_fetch_data(source: str, delay: float) -> str:
    """模拟异步获取数据"""
    print(f"  [异步] 开始获取 {source}...")
    await asyncio.sleep(delay)  # 非阻塞等待，让出控制权
    print(f"  [异步] {source} 完成")
    return f"{source}的数据"

async def async_main():
    start = time.time()
    # gather: 并发执行多个协程
    results = await asyncio.gather(
        async_fetch_data("数据库", 1),
        async_fetch_data("API", 1),
        async_fetch_data("缓存", 1),
    )
    elapsed = time.time() - start
    print(f"  异步总耗时: {elapsed:.2f}s (3个任务并发执行)")
    print(f"  结果: {results}\n")

print("--- 异步执行 ---")
asyncio.run(async_main())


# ============================================================
# 2. async/await 基础语法
# ============================================================

async def basic_examples():
    """异步基础语法演示"""

    # 1. 基本的 async 函数
    async def say_hello(name: str) -> str:
        await asyncio.sleep(0.1)
        return f"你好, {name}!"

    result = await say_hello("世界")
    print(f"结果: {result}")

    # 2. 并发执行多个协程
    tasks = [say_hello(name) for name in ["Alice", "Bob", "Charlie"]]
    results = await asyncio.gather(*tasks)
    print(f"批量结果: {results}")

    # 3. 超时控制
    async def slow_task():
        await asyncio.sleep(10)  # 模拟很慢的操作
        return "完成"

    try:
        result = await asyncio.wait_for(slow_task(), timeout=0.5)
    except asyncio.TimeoutError:
        print("超时! 操作被取消")

    # 4. as_completed - 哪个先完成就先处理哪个
    async def fetch_with_delay(name: str, delay: float) -> str:
        await asyncio.sleep(delay)
        return f"{name}完成"

    tasks = [
        asyncio.create_task(fetch_with_delay("慢任务", 0.3)),
        asyncio.create_task(fetch_with_delay("快任务", 0.1)),
        asyncio.create_task(fetch_with_delay("中任务", 0.2)),
    ]

    print("\nas_completed (按完成顺序输出):")
    for coro in asyncio.as_completed(tasks):
        result = await coro
        print(f"  {result}")

print("--- 基础语法 ---")
asyncio.run(basic_examples())


# ============================================================
# 3. 异步生成器 - 流式处理的核心
# ============================================================

async def stream_llm_response(prompt: str) -> AsyncIterator[str]:
    """
    模拟LLM流式响应 (async generator)
    真实场景: OpenAI/Claude的streaming API
    """
    response_tokens = f"这是对'{prompt}'的回答，Python异步编程非常强大。".split()

    for token in response_tokens:
        await asyncio.sleep(0.05)  # 模拟token生成延迟
        yield token + " "


async def stream_demo():
    print("\n--- 流式响应 ---")
    print("AI回复: ", end="")
    async for token in stream_llm_response("什么是异步编程"):
        print(token, end="", flush=True)
    print()

asyncio.run(stream_demo())


# ============================================================
# 4. 异步上下文管理器
# ============================================================

class AsyncHTTPClient:
    """模拟异步HTTP客户端"""

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session_id = None

    async def __aenter__(self):
        """异步进入上下文"""
        print(f"  建立连接到 {self.base_url}")
        await asyncio.sleep(0.1)
        self.session_id = "session_123"
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步退出上下文"""
        print(f"  关闭连接 {self.session_id}")
        await asyncio.sleep(0.05)
        self.session_id = None
        return False

    async def get(self, path: str) -> dict:
        await asyncio.sleep(0.1)
        return {"url": f"{self.base_url}{path}", "status": 200}


async def http_demo():
    print("\n--- 异步上下文管理器 ---")
    async with AsyncHTTPClient("https://api.example.com") as client:
        response = await client.get("/v1/chat")
        print(f"  响应: {response}")

asyncio.run(http_demo())


# ============================================================
# 5. 信号量与并发控制
# ============================================================

async def rate_limited_demo():
    """
    控制并发数量 - 避免打爆API
    """
    semaphore = asyncio.Semaphore(3)  # 最多3个并发

    async def rate_limited_call(task_id: int) -> str:
        async with semaphore:  # 超过3个就等待
            print(f"  任务{task_id} 开始")
            await asyncio.sleep(0.5)
            print(f"  任务{task_id} 完成")
            return f"结果{task_id}"

    print("\n--- 并发控制 (最多3个同时执行) ---")
    start = time.time()
    tasks = [rate_limited_call(i) for i in range(9)]
    results = await asyncio.gather(*tasks)
    elapsed = time.time() - start
    print(f"  9个任务完成, 耗时: {elapsed:.2f}s (分3批执行)")

asyncio.run(rate_limited_demo())


# ============================================================
# 6. 实战: 异步Agent工具执行器
# ============================================================

async def async_agent_demo():
    """模拟Agent异步执行多个工具"""

    # 模拟工具函数
    async def search(query: str) -> str:
        await asyncio.sleep(0.3)
        return f"搜索'{query}'找到5条结果"

    async def get_weather(city: str) -> str:
        await asyncio.sleep(0.2)
        return f"{city}今天25°C, 晴"

    async def translate(text: str, target: str) -> str:
        await asyncio.sleep(0.4)
        return f"翻译结果: [{target}] {text}"

    # Agent 决定需要并行调用多个工具
    print("\n--- Agent异步工具调用 ---")
    print("Agent思考: 用户问的问题需要搜索+天气+翻译，我来并行调用")

    start = time.time()
    search_result, weather_result, translate_result = await asyncio.gather(
        search("Python异步编程"),
        get_weather("北京"),
        translate("Hello World", "中文"),
    )
    elapsed = time.time() - start

    print(f"  搜索: {search_result}")
    print(f"  天气: {weather_result}")
    print(f"  翻译: {translate_result}")
    print(f"  并行耗时: {elapsed:.2f}s (最慢的工具决定总时间)")

asyncio.run(async_agent_demo())


# ============================================================
# 7. 异步队列 - 生产者/消费者模式
# ============================================================

async def producer_consumer_demo():
    """消息队列模式 - 处理用户请求"""
    queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=10)

    async def producer(queue: asyncio.Queue):
        """模拟接收用户请求"""
        requests = [
            {"id": 1, "prompt": "你好"},
            {"id": 2, "prompt": "天气如何"},
            {"id": 3, "prompt": "写首诗"},
        ]
        for req in requests:
            await queue.put(req)
            print(f"  [生产者] 收到请求 #{req['id']}")
            await asyncio.sleep(0.1)
        # 发送结束信号
        await queue.put(None)

    async def consumer(queue: asyncio.Queue):
        """处理请求"""
        while True:
            req = await queue.get()
            if req is None:
                break
            print(f"  [消费者] 处理请求 #{req['id']}: {req['prompt']}")
            await asyncio.sleep(0.2)  # 模拟LLM生成
            print(f"  [消费者] 请求 #{req['id']} 完成")
            queue.task_done()

    print("\n--- 生产者/消费者模式 ---")
    await asyncio.gather(
        producer(queue),
        consumer(queue),
    )

asyncio.run(producer_consumer_demo())


print("\n" + "=" * 50)
print("第2节完成! 异步编程是AI Agent开发的基石")
print("关键概念: async/await, gather, stream, semaphore")
