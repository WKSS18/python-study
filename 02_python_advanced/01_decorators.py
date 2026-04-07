"""
=============================================================
模块02 - Python进阶特性
第1节: 装饰器 (Decorators)
=============================================================

装饰器是Python最强大的特性之一，在AI Agent开发中无处不在:
- FastAPI的 @app.get("/path")
- 权限检查 @require_auth
- 重试逻辑 @retry(max_attempts=3)
- 缓存 @lru_cache
"""

import functools
import time
from typing import Callable, Any


# ============================================================
# 1. 装饰器的本质: 函数包装函数
# ============================================================

def timer(func: Callable) -> Callable:
    """计时装饰器 - 测量函数执行时间"""
    @functools.wraps(func)  # 保留原函数的名字和文档
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        print(f"[TIMER] {func.__name__} 耗时 {elapsed:.4f}s")
        return result
    return wrapper

@timer
def slow_function():
    """一个慢函数"""
    time.sleep(0.1)
    return "完成"

# @timer 等价于: slow_function = timer(slow_function)
result = slow_function()
print(f"结果: {result}")
print(f"函数名: {slow_function.__name__}")  # 因为 @wraps, 还是 "slow_function"


# ============================================================
# 2. 带参数的装饰器
# ============================================================

def retry(max_attempts: int = 3, delay: float = 1.0):
    """
    重试装饰器 - AI开发中调用API必备
    失败后自动重试指定次数
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    print(f"[RETRY] {func.__name__} 第{attempt}次失败: {e}")
                    if attempt < max_attempts:
                        time.sleep(delay * attempt)  # 指数退避
            raise last_exception
        return wrapper
    return decorator


# 模拟不稳定的API调用
call_count = 0

@retry(max_attempts=3, delay=0.1)
def unstable_api_call():
    """模拟一个可能失败的API调用"""
    global call_count
    call_count += 1
    if call_count < 3:
        raise ConnectionError("网络超时")
    return {"status": "success", "data": "API响应数据"}

try:
    result = unstable_api_call()
    print(f"成功: {result}")
except ConnectionError as e:
    print(f"最终失败: {e}")


# ============================================================
# 3. 实用装饰器集合
# ============================================================

# --- 缓存装饰器 (LRU Cache) ---
from functools import lru_cache

@lru_cache(maxsize=128)
def expensive_computation(n: int) -> int:
    """模拟耗时计算，结果会被缓存"""
    print(f"  计算 {n}...")
    time.sleep(0.1)
    return n ** 2

print("\n--- LRU Cache ---")
print(expensive_computation(5))   # 计算并缓存
print(expensive_computation(5))   # 直接返回缓存结果
print(expensive_computation(10))  # 新的计算


# --- 日志装饰器 ---
def log_calls(func: Callable) -> Callable:
    """记录函数调用的参数和返回值"""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        args_str = ", ".join(
            [repr(a) for a in args] +
            [f"{k}={v!r}" for k, v in kwargs.items()]
        )
        print(f"[CALL] {func.__name__}({args_str})")
        result = func(*args, **kwargs)
        print(f"[RETURN] {func.__name__} -> {result!r}")
        return result
    return wrapper


@log_calls
def process_message(role: str, content: str, model: str = "gpt-4") -> dict:
    return {"role": role, "content": content, "model": model}

print("\n--- 日志装饰器 ---")
process_message("user", "你好", model="claude-3")


# --- 类型检查装饰器 ---
def validate_types(**type_hints):
    """运行时类型检查装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 检查关键字参数
            for param_name, expected_type in type_hints.items():
                if param_name in kwargs:
                    value = kwargs[param_name]
                    if not isinstance(value, expected_type):
                        raise TypeError(
                            f"参数 '{param_name}' 期望 {expected_type.__name__}, "
                            f"得到 {type(value).__name__}"
                        )
            return func(*args, **kwargs)
        return wrapper
    return decorator


@validate_types(temperature=float, max_tokens=int)
def call_model(prompt: str, temperature: float = 0.7, max_tokens: int = 1000):
    return f"调用模型: temp={temperature}, tokens={max_tokens}"

print("\n--- 类型检查 ---")
print(call_model("hi", temperature=0.9, max_tokens=500))

try:
    call_model("hi", temperature="high")  # 类型错误!
except TypeError as e:
    print(f"类型错误: {e}")


# ============================================================
# 4. 装饰器组合 (多个装饰器叠加)
# ============================================================

@timer
@log_calls
@retry(max_attempts=2, delay=0.1)
def robust_api_call(endpoint: str) -> dict:
    """一个健壮的API调用: 有日志、计时、重试"""
    return {"endpoint": endpoint, "status": "ok"}

print("\n--- 装饰器组合 ---")
# 执行顺序: timer -> log_calls -> retry -> robust_api_call
robust_api_call("/api/chat")


# ============================================================
# 5. 类装饰器 (Class Decorator)
# ============================================================

def singleton(cls):
    """单例模式装饰器 - 确保类只有一个实例"""
    instances = {}

    @functools.wraps(cls)
    def get_instance(*args, **kwargs):
        if cls not in instances:
            instances[cls] = cls(*args, **kwargs)
        return instances[cls]

    return get_instance


@singleton
class DatabaseConnection:
    """数据库连接 - 全局只需要一个实例"""

    def __init__(self):
        self.connected = True
        print("创建数据库连接")

    def query(self, sql: str) -> str:
        return f"执行: {sql}"

print("\n--- 单例模式 ---")
db1 = DatabaseConnection()  # 创建
db2 = DatabaseConnection()  # 返回同一个实例
print(f"同一个实例: {db1 is db2}")  # True


# ============================================================
# 6. 实战: 构建Agent工具注册系统
# ============================================================

class ToolRegistry:
    """工具注册表 - 用装饰器注册Agent可用的工具"""

    def __init__(self):
        self._tools: dict[str, dict] = {}

    def register(self, name: str = None, description: str = ""):
        """工具注册装饰器"""
        def decorator(func: Callable) -> Callable:
            tool_name = name or func.__name__
            self._tools[tool_name] = {
                "name": tool_name,
                "description": description or func.__doc__ or "",
                "function": func,
            }
            return func
        return decorator

    def list_tools(self) -> list[dict]:
        """列出所有注册的工具"""
        return [
            {"name": t["name"], "description": t["description"]}
            for t in self._tools.values()
        ]

    def execute(self, tool_name: str, **kwargs) -> Any:
        """执行指定工具"""
        if tool_name not in self._tools:
            raise ValueError(f"未知工具: {tool_name}")
        return self._tools[tool_name]["function"](**kwargs)


# 创建工具注册表
registry = ToolRegistry()

@registry.register(name="search", description="搜索互联网信息")
def search_web(query: str) -> str:
    return f"搜索结果: 找到关于 '{query}' 的 10 条结果"

@registry.register(name="calculate", description="执行数学计算")
def calculate(expression: str) -> str:
    return f"计算结果: {eval(expression)}"

@registry.register(name="get_time", description="获取当前时间")
def get_current_time() -> str:
    from datetime import datetime
    return f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

print("\n--- 工具注册系统 ---")
print("已注册工具:")
for tool in registry.list_tools():
    print(f"  - {tool['name']}: {tool['description']}")

print(f"\n执行搜索: {registry.execute('search', query='Python装饰器')}")
print(f"执行计算: {registry.execute('calculate', expression='2**10')}")
print(f"获取时间: {registry.execute('get_time')}")


print("\n" + "=" * 50)
print("第1节完成! 装饰器是Python元编程的核心，Agent框架大量使用")
