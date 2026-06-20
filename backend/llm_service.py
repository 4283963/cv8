import json
import re
from openai import OpenAI
from config import Config


_client = None


def get_client():
    global _client
    if _client is None:
        _client = OpenAI(
            base_url=Config.OPENAI_API_BASE,
            api_key=Config.OPENAI_API_KEY,
        )
    return _client


SYSTEM_PROMPT = """你是一个专业的代码审查和注释助手，精通 Go 和 Python 编程语言。
你的任务是：
1. 为代码添加规范的中文注释，包括文件级注释、函数级注释（docstring）和关键行的行内注释
2. 指出代码中存在的问题（如性能问题、可读性问题、潜在 bug、不符合最佳实践等）

请严格按照以下 JSON 格式输出结果，不要输出任何其他内容：
{
    "commented_code": "添加了中文注释后的完整代码",
    "issues": [
        {
            "line": 行号,
            "severity": "high|medium|low",
            "description": "问题描述",
            "suggestion": "改进建议"
        }
    ]
}

注释规范要求：
- Python: 使用 docstring 格式（三重引号），函数注释包含参数、返回值说明
- Go: 使用 // 注释，函数前必须有函数说明注释
- 所有注释使用清晰、规范的中文"""


def build_user_prompt(code: str, language: str) -> str:
    lang_name = "Go" if language == "go" else "Python"
    return f"""请分析以下 {lang_name} 代码，为其添加规范的中文注释，并指出代码中的问题。

代码如下：
```{language}
{code}
```

请按照要求的 JSON 格式返回结果。"""


def extract_json_from_response(content: str) -> dict:
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    raise ValueError("无法从模型响应中解析 JSON 格式")


def analyze_code(code: str, language: str) -> dict:
    user_prompt = build_user_prompt(code, language)

    client = get_client()
    response = client.chat.completions.create(
        model=Config.MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=Config.MAX_TOKENS,
        temperature=Config.TEMPERATURE,
    )

    raw_content = response.choices[0].message.content
    result = extract_json_from_response(raw_content)

    if "commented_code" not in result:
        result["commented_code"] = code
    if "issues" not in result:
        result["issues"] = []

    return result
