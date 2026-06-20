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


def extract_markdown_code_block(content: str, language: str = None) -> str:
    patterns = []
    if language:
        patterns.append(rf"```{language}\s*\n([\s\S]*?)\n```")
    patterns.append(r"```[a-zA-Z0-9_+-]*\s*\n([\s\S]*?)\n```")
    patterns.append(r"```\s*\n([\s\S]*?)\n```")

    for pattern in patterns:
        matches = re.findall(pattern, content)
        if matches:
            return matches[-1].strip()

    return ""


def extract_json_block(content: str) -> str:
    json_block = extract_markdown_code_block(content, "json")
    if json_block:
        return json_block

    brace_count = 0
    start_idx = -1
    for i, char in enumerate(content):
        if char == "{":
            if brace_count == 0:
                start_idx = i
            brace_count += 1
        elif char == "}":
            brace_count -= 1
            if brace_count == 0 and start_idx != -1:
                return content[start_idx : i + 1]

    return ""


def parse_issues_from_text(content: str) -> list:
    issues = []
    lines = content.split("\n")
    current_issue = {}
    in_issue = False

    for line in lines:
        stripped = line.strip()
        if re.match(r"^\d+[\.\)、]", stripped):
            if current_issue:
                issues.append(current_issue)
            current_issue = {
                "description": re.sub(r"^\d+[\.\)、]\s*", "", stripped),
                "severity": "medium",
                "line": None,
                "suggestion": "",
            }
            in_issue = True
        elif in_issue and stripped.startswith("-"):
            if "建议" in stripped or "改进" in stripped:
                current_issue["suggestion"] = stripped[1:].strip()
            else:
                current_issue["description"] += " " + stripped[1:].strip()

    if current_issue:
        issues.append(current_issue)

    return issues


def clean_commented_code(code: str, language: str) -> str:
    code = code.strip()

    code = re.sub(r"^```[a-zA-Z0-9_+-]*\s*\n", "", code)
    code = re.sub(r"\n```\s*$", "", code)

    lines = code.split("\n")
    cleaned = []
    in_code = True
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if not in_code:
            continue
        cleaned.append(line)

    return "\n".join(cleaned).strip()


def extract_json_from_response(content: str) -> dict:
    content = content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        pass

    json_str = extract_json_block(content)
    if json_str:
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

    return None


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

    if result is None:
        result = {}

    if "commented_code" not in result or not result["commented_code"]:
        md_code = extract_markdown_code_block(raw_content, language)
        if not md_code:
            md_code = extract_markdown_code_block(raw_content)
        if md_code:
            result["commented_code"] = clean_commented_code(md_code, language)
        else:
            result["commented_code"] = code

    if "commented_code" in result and result["commented_code"]:
        result["commented_code"] = clean_commented_code(
            result["commented_code"], language
        )

    if "issues" not in result or not isinstance(result["issues"], list):
        result["issues"] = parse_issues_from_text(raw_content)

    return result
