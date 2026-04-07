"""
=============================================================
模块01 - Python核心语法速成
第1节: 变量与数据类型
=============================================================

Python vs 其他语言的关键差异:
- 动态类型: 变量不需要声明类型
- 一切皆对象: int, str, function 都是对象
- 缩进定义代码块: 没有 {} 和 ;
"""

# ============================================================
# 1. 基本数据类型
# ============================================================

# Python 不需要声明类型，直接赋值
name = "张三"          # str - 字符串
age = 25               # int - 整数
height = 1.75          # float - 浮点数
is_student = True      # bool - 布尔值 (注意首字母大写)
nothing = None         # NoneType - 相当于其他语言的 null/nil

# 查看类型
print(f"name 的类型: {type(name)}")      # <class 'str'>
print(f"age 的类型: {type(age)}")        # <class 'int'>

# Python 的整数没有溢出问题 (大数自动处理)
big_number = 10 ** 100  # 10的100次方，其他语言早就溢出了
print(f"大数: {big_number}")


# ============================================================
# 2. 字符串操作 (比大多数语言方便很多)
# ============================================================

# f-string (Python 3.6+) - 最推荐的字符串格式化方式
greeting = f"你好, {name}! 你今年 {age} 岁了。"
print(greeting)

# 多行字符串
prompt = """你是一个AI助手。
请回答用户的问题。
保持友好和专业。"""

# 常用字符串方法
text = "  Hello, Python World!  "
print(text.strip())            # 去除首尾空格
print(text.lower())            # 转小写
print(text.split(","))         # 按逗号分割 -> ['  Hello', ' Python World!  ']
print("Python" in text)        # 包含检查 -> True
print(text.replace("World", "AI"))  # 替换

# 字符串切片 (非常常用)
s = "Hello Python"
print(s[0:5])      # "Hello"  - 左闭右开
print(s[:5])       # "Hello"  - 省略起始=从头开始
print(s[6:])       # "Python" - 省略结束=到末尾
print(s[-6:])      # "Python" - 负索引=从末尾数
print(s[::2])      # "HloPto" - 步长为2
print(s[::-1])     # "nohtyP olleH" - 反转字符串


# ============================================================
# 3. 列表 List (相当于其他语言的 ArrayList/Array)
# ============================================================

# 创建列表
fruits = ["apple", "banana", "cherry"]
numbers = [1, 2, 3, 4, 5]
mixed = [1, "hello", True, 3.14]  # 可以混合类型（但不推荐）

# 列表操作
fruits.append("orange")       # 末尾添加
fruits.insert(1, "grape")     # 指定位置插入
fruits.remove("banana")       # 删除指定元素
popped = fruits.pop()         # 弹出末尾元素
print(f"水果列表: {fruits}")
print(f"弹出的元素: {popped}")

# 列表推导式 (List Comprehension) - Python最强大的特性之一!
# 相当于其他语言的 map + filter 一步到位
squares = [x ** 2 for x in range(10)]
print(f"平方数: {squares}")  # [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]

# 带条件的列表推导式
even_squares = [x ** 2 for x in range(10) if x % 2 == 0]
print(f"偶数的平方: {even_squares}")  # [0, 4, 16, 36, 64]

# 切片 (和字符串一样)
print(numbers[1:3])    # [2, 3]
print(numbers[::2])    # [1, 3, 5]

# 解包 (Unpacking) - 非常Pythonic的写法
first, second, *rest = [1, 2, 3, 4, 5]
print(f"first={first}, second={second}, rest={rest}")
# first=1, second=2, rest=[3, 4, 5]


# ============================================================
# 4. 字典 Dict (相当于 HashMap/Object)
# ============================================================

# 创建字典
user = {
    "name": "张三",
    "age": 25,
    "skills": ["Python", "JavaScript"],
    "is_active": True
}

# 访问与修改
print(user["name"])                    # 直接访问 (key不存在会报错)
print(user.get("email", "未设置"))     # 安全访问 (key不存在返回默认值)
user["email"] = "zhangsan@example.com"  # 添加/修改

# 字典推导式
scores = {"math": 90, "english": 85, "science": 92}
high_scores = {k: v for k, v in scores.items() if v >= 90}
print(f"高分科目: {high_scores}")  # {'math': 90, 'science': 92}

# 遍历字典
for key, value in user.items():
    print(f"  {key}: {value}")

# 合并字典 (Python 3.9+)
defaults = {"theme": "dark", "lang": "zh"}
custom = {"lang": "en", "font_size": 14}
settings = defaults | custom  # {'theme': 'dark', 'lang': 'en', 'font_size': 14}
print(f"合并后: {settings}")


# ============================================================
# 5. 元组 Tuple (不可变列表) 和 集合 Set
# ============================================================

# 元组 - 创建后不能修改，常用于函数返回多个值
point = (10, 20)
x, y = point  # 解包
print(f"x={x}, y={y}")

# 集合 - 去重 + 集合运算
a = {1, 2, 3, 4}
b = {3, 4, 5, 6}
print(f"交集: {a & b}")     # {3, 4}
print(f"并集: {a | b}")     # {1, 2, 3, 4, 5, 6}
print(f"差集: {a - b}")     # {1, 2}

# 实际应用: 列表去重
names = ["Alice", "Bob", "Alice", "Charlie", "Bob"]
unique_names = list(set(names))
print(f"去重后: {unique_names}")


# ============================================================
# 6. 类型判断与转换
# ============================================================

# isinstance 比 type() 更推荐（支持继承）
print(isinstance(42, int))          # True
print(isinstance("hello", str))     # True
print(isinstance([1, 2], list))     # True

# 类型转换
print(int("42"))         # 字符串 -> 整数
print(str(42))           # 整数 -> 字符串
print(list("hello"))     # 字符串 -> 列表 ['h', 'e', 'l', 'l', 'o']
print(float("3.14"))     # 字符串 -> 浮点数


# ============================================================
# 7. 三元表达式和 walrus 操作符
# ============================================================

# 三元表达式 (其他语言: condition ? a : b)
age = 20
status = "成年" if age >= 18 else "未成年"
print(f"状态: {status}")

# walrus 操作符 := (Python 3.8+) - 赋值的同时使用值
# 常用于避免重复计算
data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
if (n := len(data)) > 5:
    print(f"数据量 {n} 条，超过阈值")


print("\n" + "=" * 50)
print("第1节完成! 运行: python 01_variables_and_types.py")
