"""
=============================================================
模块01 - Python核心语法速成
第4节: 异常处理与模块系统
=============================================================
"""

import json
import os
from pathlib import Path


# ============================================================
# 1. 异常处理
# ============================================================

# 基本 try/except
def safe_divide(a: float, b: float) -> float | None:
    try:
        return a / b
    except ZeroDivisionError:
        print("错误: 除数不能为0")
        return None

print(safe_divide(10, 3))   # 3.333...
print(safe_divide(10, 0))   # None


# 多种异常 + finally
def parse_json_config(raw: str) -> dict:
    """解析JSON配置，演示完整的异常处理"""
    try:
        config = json.loads(raw)
        name = config["name"]       # 可能 KeyError
        port = int(config["port"])  # 可能 ValueError
        return {"name": name, "port": port}
    except json.JSONDecodeError as e:
        print(f"JSON解析失败: {e}")
        return {}
    except KeyError as e:
        print(f"缺少必要字段: {e}")
        return {}
    except ValueError as e:
        print(f"值转换失败: {e}")
        return {}
    finally:
        # finally 无论是否异常都会执行，常用于清理资源
        print("解析完成")

# 测试各种情况
print(parse_json_config('{"name": "app", "port": "8080"}'))  # 正常
print(parse_json_config('invalid json'))                      # JSON错误
print(parse_json_config('{"name": "app"}'))                   # 缺少字段


# ============================================================
# 2. 自定义异常 (AI Agent开发中很常用)
# ============================================================

class AgentError(Exception):
    """Agent基础异常"""
    pass

class ToolExecutionError(AgentError):
    """工具执行异常"""
    def __init__(self, tool_name: str, message: str):
        self.tool_name = tool_name
        super().__init__(f"工具 '{tool_name}' 执行失败: {message}")

class LLMResponseError(AgentError):
    """LLM响应异常"""
    def __init__(self, model: str, status_code: int, message: str):
        self.model = model
        self.status_code = status_code
        super().__init__(f"模型 '{model}' 响应错误 ({status_code}): {message}")


def simulate_tool_call(tool_name: str):
    """模拟工具调用"""
    if tool_name == "search":
        raise ToolExecutionError("search", "网络连接超时")
    return f"{tool_name} 执行成功"


try:
    result = simulate_tool_call("search")
except ToolExecutionError as e:
    print(f"捕获工具错误: {e}")
    print(f"工具名: {e.tool_name}")
except AgentError as e:
    print(f"捕获Agent错误: {e}")


# ============================================================
# 3. 上下文管理器 (with 语句)
# ============================================================

# 文件操作 - with 自动关闭文件
demo_file = Path("demo_output.txt")
with open(demo_file, "w", encoding="utf-8") as f:
    f.write("Hello Python!\n")
    f.write("这是一个演示文件\n")

with open(demo_file, "r", encoding="utf-8") as f:
    content = f.read()
    print(f"文件内容:\n{content}")

# 清理演示文件
demo_file.unlink(missing_ok=True)


# 自定义上下文管理器 (类方式)
class Timer:
    """计时器上下文管理器"""
    import time

    def __enter__(self):
        import time
        self.start = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        self.elapsed = time.time() - self.start
        print(f"耗时: {self.elapsed:.4f} 秒")
        return False  # 不吞掉异常

with Timer():
    # 模拟耗时操作
    total = sum(range(1_000_000))
    print(f"计算结果: {total}")


# 自定义上下文管理器 (装饰器方式 - 更简洁)
from contextlib import contextmanager

@contextmanager
def managed_resource(name: str):
    """模拟资源管理"""
    print(f"获取资源: {name}")
    try:
        yield name  # yield 之前是 __enter__, 之后是 __exit__
    finally:
        print(f"释放资源: {name}")

with managed_resource("数据库连接") as conn:
    print(f"使用资源: {conn}")


# ============================================================
# 4. Path - 现代文件路径处理
# ============================================================

# 使用 pathlib 替代 os.path (更Pythonic)
project_root = Path(".")
print(f"\n当前目录: {project_root.resolve()}")

# 路径拼接用 / 操作符
config_path = project_root / "config" / "settings.json"
print(f"配置路径: {config_path}")

# 常用操作
print(f"文件名: {config_path.name}")         # settings.json
print(f"后缀: {config_path.suffix}")          # .json
print(f"父目录: {config_path.parent}")        # config
print(f"存在: {config_path.exists()}")         # False

# 遍历文件
print("\n当前目录的 .py 文件:")
for py_file in Path(".").glob("*.py"):
    print(f"  {py_file}")


# ============================================================
# 5. 模块与包
# ============================================================

"""
Python 模块系统:

project/
├── main.py
├── utils/
│   ├── __init__.py      # 使 utils 成为包
│   ├── helpers.py
│   └── constants.py
└── agents/
    ├── __init__.py
    ├── base.py
    └── chat_agent.py

导入方式:
    import utils.helpers                    # 完整路径
    from utils.helpers import some_func     # 导入特定函数
    from utils import helpers               # 导入模块
    from . import helpers                   # 相对导入 (包内部使用)

__init__.py 可以为空，也可以用于:
    - 定义包级别的导入
    - 控制 from package import * 的行为
    - 包初始化逻辑
"""


# ============================================================
# 6. 实战: 配置加载器
# ============================================================

@dataclass
class AppConfig:
    """应用配置"""
    from dataclasses import dataclass, field

    app_name: str = "my_agent"
    debug: bool = False
    llm_model: str = "claude-3-sonnet"
    llm_api_key: str = ""
    max_retries: int = 3

    @classmethod
    def from_env(cls) -> "AppConfig":
        """从环境变量加载配置"""
        return cls(
            app_name=os.getenv("APP_NAME", "my_agent"),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            llm_model=os.getenv("LLM_MODEL", "claude-3-sonnet"),
            llm_api_key=os.getenv("LLM_API_KEY", ""),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
        )

    @classmethod
    def from_json(cls, path: str) -> "AppConfig":
        """从JSON文件加载配置"""
        try:
            with open(path, "r") as f:
                data = json.load(f)
            return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        except FileNotFoundError:
            print(f"配置文件不存在: {path}，使用默认配置")
            return cls()
        except json.JSONDecodeError:
            print(f"配置文件格式错误: {path}，使用默认配置")
            return cls()


from dataclasses import dataclass

config = AppConfig.from_env()
print(f"\n应用配置: {config}")


print("\n" + "=" * 50)
print("第4节完成! 异常处理和模块系统是写健壮代码的基础")
