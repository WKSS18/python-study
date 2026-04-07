"""
=============================================================
模块01 - Python核心语法速成
第2节: 函数
=============================================================

Python函数的独特之处:
- 函数是一等公民(可以赋值、传参、返回)
- 支持多返回值
- 参数非常灵活(*args, **kwargs)
- lambda 匿名函数
"""


# ============================================================
# 1. 基本函数定义
# ============================================================

def greet(name: str) -> str:
    """向用户打招呼 (这是docstring，用于文档)"""
    return f"你好, {name}!"

print(greet("张三"))


# ============================================================
# 2. 参数的多种形式
# ============================================================

# 默认参数
def create_user(name: str, role: str = "user", active: bool = True) -> dict:
    return {"name": name, "role": role, "active": active}

print(create_user("Alice"))                          # 使用默认值
print(create_user("Bob", role="admin"))              # 关键字参数
print(create_user("Charlie", "moderator", False))    # 位置参数

# *args - 接收任意数量的位置参数 (打包成tuple)
def sum_all(*numbers):
    """对所有传入的数字求和"""
    return sum(numbers)

print(sum_all(1, 2, 3, 4, 5))  # 15

# **kwargs - 接收任意数量的关键字参数 (打包成dict)
def build_config(**options):
    """从关键字参数构建配置字典"""
    config = {"debug": False, "version": "1.0"}
    config.update(options)
    return config

print(build_config(debug=True, port=8080))
# {'debug': True, 'version': '1.0', 'port': 8080}

# 组合使用: 在AI Agent中非常常见的模式
def call_llm(prompt: str, *examples, model: str = "gpt-4", **params):
    """
    模拟LLM调用
    prompt: 必需的提示词
    *examples: 可选的示例
    model: 模型名称
    **params: 其他参数如temperature, max_tokens等
    """
    print(f"模型: {model}")
    print(f"提示: {prompt}")
    print(f"示例数: {len(examples)}")
    print(f"其他参数: {params}")

call_llm(
    "翻译以下内容",
    "Hello -> 你好",
    "Bye -> 再见",
    model="claude-3",
    temperature=0.7,
    max_tokens=1000
)


# ============================================================
# 3. 多返回值 (实际上是返回tuple)
# ============================================================

def analyze_text(text: str) -> tuple[int, int, list[str]]:
    """分析文本，返回字数、句数和关键词"""
    words = text.split()
    sentences = text.count("。") + text.count(".")
    keywords = [w for w in words if len(w) > 3]
    return len(words), sentences, keywords

word_count, sentence_count, keywords = analyze_text("Python is great. AI is amazing.")
print(f"字数: {word_count}, 句数: {sentence_count}, 关键词: {keywords}")


# ============================================================
# 4. Lambda 匿名函数
# ============================================================

# lambda 适合简单的一行函数
square = lambda x: x ** 2
print(square(5))  # 25

# 常与 sorted, map, filter 配合使用
users = [
    {"name": "Alice", "age": 30},
    {"name": "Bob", "age": 25},
    {"name": "Charlie", "age": 35},
]

# 按age排序
sorted_users = sorted(users, key=lambda u: u["age"])
print(f"按年龄排序: {[u['name'] for u in sorted_users]}")

# map: 对每个元素应用函数
names = list(map(lambda u: u["name"].upper(), users))
print(f"大写名字: {names}")

# filter: 过滤元素
adults = list(filter(lambda u: u["age"] >= 30, users))
print(f"30岁以上: {[u['name'] for u in adults]}")


# ============================================================
# 5. 函数是一等公民 (高阶函数)
# ============================================================

# 函数可以赋值给变量
def add(a, b):
    return a + b

def multiply(a, b):
    return a * b

# 函数可以作为参数传递
def apply_operation(a, b, operation):
    return operation(a, b)

print(apply_operation(3, 4, add))       # 7
print(apply_operation(3, 4, multiply))  # 12

# 函数可以作为返回值 (闭包)
def create_multiplier(factor):
    """返回一个乘以factor的函数"""
    def multiplier(x):
        return x * factor
    return multiplier

double = create_multiplier(2)
triple = create_multiplier(3)
print(double(5))   # 10
print(triple(5))   # 15


# ============================================================
# 6. 函数式编程工具
# ============================================================

from functools import reduce, partial

# reduce: 累积操作
numbers = [1, 2, 3, 4, 5]
total = reduce(lambda acc, x: acc + x, numbers)
print(f"reduce求和: {total}")  # 15

# partial: 固定部分参数，创建新函数
def power(base, exponent):
    return base ** exponent

square = partial(power, exponent=2)
cube = partial(power, exponent=3)
print(f"square(5)={square(5)}, cube(3)={cube(3)}")


# ============================================================
# 7. 实战: 构建一个简单的中间件链 (Agent开发常用模式)
# ============================================================

def logging_middleware(func):
    """日志中间件"""
    def wrapper(request):
        print(f"  [LOG] 处理请求: {request}")
        result = func(request)
        print(f"  [LOG] 返回结果: {result}")
        return result
    return wrapper

def auth_middleware(func):
    """认证中间件"""
    def wrapper(request):
        if request.get("token"):
            print(f"  [AUTH] 认证通过")
            return func(request)
        else:
            return {"error": "未认证"}
    return wrapper

@logging_middleware
@auth_middleware
def handle_request(request):
    """实际处理请求"""
    return {"status": "ok", "data": f"Hello, {request.get('user', 'Guest')}"}

print("\n--- 带token的请求 ---")
result = handle_request({"user": "Alice", "token": "abc123"})
print(f"最终结果: {result}")

print("\n--- 无token的请求 ---")
result = handle_request({"user": "Bob"})
print(f"最终结果: {result}")


print("\n" + "=" * 50)
print("第2节完成! 函数是Python的核心，后续模块会大量使用")
