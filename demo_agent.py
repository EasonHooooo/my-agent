import json
import ast
import math
import operator
import subprocess
from datetime import datetime
from openai import OpenAI
from model_config import get_model_config

# --- 工具 1：获取 Mac 磁盘剩余空间 ---
def get_mac_disk_usage():
    result = subprocess.run(["df", "-h", "/"], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "df 执行失败")
    return result.stdout


def get_current_time():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def calculate(expression: str):
    """Evaluate basic arithmetic without eval() or access to Python objects."""
    if len(expression) > 200:
        raise ValueError("表达式太长")
    operations = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
    }

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 100 or abs(left) > 1_000_000:
                    raise ValueError("幂运算数值超出允许范围")
                result = operator.pow(left, right)
            elif type(node.op) in operations:
                result = operations[type(node.op)](left, right)
            else:
                raise ValueError("不支持该运算符")
            if isinstance(result, complex) or not math.isfinite(result) or abs(result) > 1e100:
                raise ValueError("计算结果超出允许范围")
            return result
        raise ValueError("只支持数字、括号和 + - * / // % ** 运算")

    try:
        result = visit(ast.parse(expression, mode="eval"))
    except (SyntaxError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError(f"无效的数学表达式：{exc}") from exc
    return str(result)

# --- 工具 2：触发 macOS 原生系统通知弹窗 ---
def send_mac_notification(title: str, message: str):
    script = """on run argv
    display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"
end run"""
    result = subprocess.run(
        ["osascript", "-e", script, title, message],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        error = result.stderr.strip() or f"osascript exited with status {result.returncode}"
        return f"系统通知请求失败：{error}"
    return f"macOS 已接受通知请求：[{title}] {message}"

# Tool definitions are the explicit capabilities available to the agent.
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "获取这台 Mac 当前的本地时间和时区",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "进行基本数学计算，只接受算术表达式",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "算术表达式，例如 (12 + 3) * 4"}},
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_mac_disk_usage",
            "description": "获取当前 Mac 电脑根目录的磁盘空间使用情况",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_mac_notification",
            "description": "在用户的 macOS 屏幕上发送一条系统原生弹窗通知",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "通知标题"},
                    "message": {"type": "string", "description": "通知正文内容"}
                },
                "required": ["title", "message"]
            }
        }
    }
]

# 工具路由映射
available_functions = {
    "get_current_time": get_current_time,
    "calculate": calculate,
    "get_mac_disk_usage": get_mac_disk_usage,
    "send_mac_notification": send_mac_notification
}

def run_agent_turn(history: list[dict[str, str]]) -> tuple[str, list[str]]:
    model_config = get_model_config()
    if not model_config["api_key"]:
        raise ValueError("请先在“模型配置”页面填写 API Key。")
    client_options = {"api_key": model_config["api_key"]}
    if model_config["base_url"]:
        client_options["base_url"] = model_config["base_url"]
    client = OpenAI(**client_options)
    messages = [
        {
            "role": "system",
            "content": (
                "你是一个通用 AI 助手。请根据用户当前的问题直接回答；只有确实需要时才调用已提供的工具。"
                "工具只能完成其说明中的操作。不要声称执行了未提供的操作，也不要把工具请求被接受说成结果一定可见。"
                "优先使用用户使用的语言；对于精确计算和本机状态，使用相应工具而不是猜测。"
            ),
        },
        *history,
    ]
    events = []
    for _ in range(8):
        response = client.chat.completions.create(
            model=model_config["model_name"],
            messages=messages,
            tools=tools,
        )
        msg = response.choices[0].message
        if msg.tool_calls:
            messages.append(msg)
            for tool_call in msg.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments or "{}")
                events.append(f"调用工具 `{func_name}`，参数：`{json.dumps(func_args, ensure_ascii=False)}`")
                try:
                    tool_output = available_functions[func_name](**func_args)
                except (KeyError, TypeError, ValueError, RuntimeError, ArithmeticError) as exc:
                    tool_output = f"工具执行失败：{exc}"
                events.append(str(tool_output))
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(tool_output),
                })
        else:
            return msg.content or "模型未返回文本内容。", events
    return "本轮工具调用次数已达上限，请缩小任务范围后重试。", events


def run_agent(user_prompt: str):
    answer, events = run_agent_turn([{"role": "user", "content": user_prompt}])
    print(f"🧑‍💻 [用户指令]: {user_prompt}\n" + "-" * 50)
    for event in events:
        print(f"⚙️  {event}")
    print("-" * 50 + f"\n✅ [Agent 最终总结]:\n{answer}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="通用 AI Agent 命令行入口")
    parser.add_argument("prompt", nargs="*", help="要交给 Agent 的任务")
    args = parser.parse_args()
    prompt = " ".join(args.prompt).strip() or input("你：").strip()
    if prompt:
        run_agent(prompt)
