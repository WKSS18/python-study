"""
=============================================================
模块01 - Python核心语法速成
第5节: 迭代器、生成器与推导式
=============================================================

这些是Python最具特色的特性，也是处理数据流
（如LLM的流式响应）的基础。
"""

from typing import Iterator


# ============================================================
# 1. 推导式大全 (Comprehensions)
# ============================================================

# 列表推导式
words = ["hello", "world", "python", "ai", "agent"]
long_words = [w.upper() for w in words if len(w) > 3]
print(f"长单词: {long_words}")

# 字典推导式
word_lengths = {w: len(w) for w in words}
print(f"单词长度: {word_lengths}")

# 集合推导式
chars = {c for w in words for c in w}  # 嵌套推导: 所有出现过的字符
print(f"所有字符: {sorted(chars)}")

# 嵌套推导式
matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
flat = [num for row in matrix for num in row]
print(f"展平矩阵: {flat}")

# 带条件的复杂推导
# 实际场景: 从API响应中提取有效数据
api_responses = [
    {"status": 200, "data": "结果1"},
    {"status": 500, "data": None},
    {"status": 200, "data": "结果2"},
    {"status": 404, "data": None},
    {"status": 200, "data": "结果3"},
]
valid_data = [r["data"] for r in api_responses if r["status"] == 200 and r["data"]]
print(f"有效数据: {valid_data}")


# ============================================================
# 2. 生成器 (Generator) - 惰性求值
# ============================================================

# 生成器表达式 (类似列表推导，但用圆括号)
# 不会一次性创建所有元素，而是按需生成
sum_of_squares = sum(x**2 for x in range(1000000))  # 内存友好
print(f"平方和: {sum_of_squares}")

# 生成器函数 (用 yield 代替 return)
def fibonacci(n: int) -> Iterator[int]:
    """斐波那契数列生成器"""
    a, b = 0, 1
    for _ in range(n):
        yield a        # 每次调用 next() 时执行到这里暂停
        a, b = b, a + b

# 使用生成器
print("斐波那契前10个:")
for num in fibonacci(10):
    print(num, end=" ")
print()

# 生成器可以转为列表
fib_list = list(fibonacci(10))
print(f"列表形式: {fib_list}")


# ============================================================
# 3. 实战: 模拟LLM流式响应 (生成器的典型应用)
# ============================================================

import time

def stream_llm_response(prompt: str) -> Iterator[str]:
    """
    模拟LLM的流式响应
    真实场景中，这里会是HTTP SSE流
    """
    response = f"这是对 '{prompt}' 的回答。Python是一门优秀的编程语言，非常适合AI开发。"
    # 逐字符输出，模拟流式效果
    for char in response:
        time.sleep(0.02)  # 模拟网络延迟
        yield char

print("\n模拟流式输出:")
for token in stream_llm_response("Python好学吗"):
    print(token, end="", flush=True)
print()


# ============================================================
# 4. yield from - 委托生成器
# ============================================================

def chunk_list(lst: list, size: int) -> Iterator[list]:
    """将列表分块"""
    for i in range(0, len(lst), size):
        yield lst[i:i + size]

def process_in_batches(data: list, batch_size: int = 3) -> Iterator[str]:
    """分批处理数据"""
    for batch_num, batch in enumerate(chunk_list(data, batch_size)):
        # yield from 会逐个yield子生成器的元素
        yield from [f"批次{batch_num}: 处理 {item}" for item in batch]

items = ["文档A", "文档B", "文档C", "文档D", "文档E", "文档F", "文档G"]
for result in process_in_batches(items, 3):
    print(f"  {result}")


# ============================================================
# 5. 常用迭代工具 (itertools)
# ============================================================

from itertools import chain, islice, groupby, zip_longest

# chain - 连接多个可迭代对象
system_msgs = ["你是AI助手"]
user_msgs = ["你好", "帮我写代码"]
all_msgs = list(chain(system_msgs, user_msgs))
print(f"\nchain: {all_msgs}")

# islice - 切片生成器 (不用转为列表)
first_5_fib = list(islice(fibonacci(100), 5))
print(f"前5个斐波那契: {first_5_fib}")

# zip - 并行迭代 (非常常用!)
questions = ["你好", "天气如何", "推荐个餐厅"]
answers = ["你好!", "今天晴天", "推荐XX餐厅"]
qa_pairs = list(zip(questions, answers))
print(f"问答对: {qa_pairs}")

# enumerate - 带索引遍历
for i, msg in enumerate(["系统消息", "用户消息", "AI回复"]):
    print(f"  消息{i}: {msg}")

# groupby - 分组
messages = [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好!"},
    {"role": "user", "content": "天气"},
    {"role": "user", "content": "今天"},
    {"role": "assistant", "content": "今天晴天"},
]
print("\n按角色分组连续消息:")
for role, group in groupby(messages, key=lambda m: m["role"]):
    msgs = list(group)
    print(f"  {role}: {len(msgs)} 条消息")


# ============================================================
# 6. 实战: 数据处理管道 (Pipeline模式)
# ============================================================

def read_data() -> Iterator[dict]:
    """模拟从数据源读取数据"""
    raw_data = [
        {"text": "  Python很好用!  ", "score": 0.9},
        {"text": "", "score": 0.1},
        {"text": "  AI Agent非常强大  ", "score": 0.8},
        {"text": "无关内容", "score": 0.2},
        {"text": "  学习LLM开发  ", "score": 0.7},
    ]
    yield from raw_data

def clean_data(records: Iterator[dict]) -> Iterator[dict]:
    """清洗数据: 去空白、过滤空文本"""
    for record in records:
        text = record["text"].strip()
        if text:
            yield {**record, "text": text}

def filter_quality(records: Iterator[dict], threshold: float = 0.5) -> Iterator[dict]:
    """过滤低质量数据"""
    for record in records:
        if record["score"] >= threshold:
            yield record

def format_output(records: Iterator[dict]) -> Iterator[str]:
    """格式化输出"""
    for i, record in enumerate(records):
        yield f"[{i+1}] ({record['score']:.1f}) {record['text']}"


# 管道式处理 - 每一步都是惰性的，内存友好
print("\n数据处理管道:")
pipeline = format_output(
    filter_quality(
        clean_data(
            read_data()
        ),
        threshold=0.5
    )
)

for output in pipeline:
    print(f"  {output}")


print("\n" + "=" * 50)
print("第5节完成! 生成器和管道模式是处理AI数据流的核心")
