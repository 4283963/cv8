import re
from typing import List, Dict, Any


TODO_PATTERNS = [
    (r"(?i)#\s*todo\b", "python"),
    (r"(?i)#\s*fixme\b", "python"),
    (r"(?i)#\s*xxx\b", "python"),
    (r"(?i)#\s*hack\b", "python"),
    (r"(?i)//\s*todo\b", "go"),
    (r"(?i)//\s*fixme\b", "go"),
    (r"(?i)//\s*xxx\b", "go"),
    (r"(?i)//\s*hack\b", "go"),
    (r"(?i)/\*\s*todo\b", "go"),
    (r"(?i)<!--\s*todo\b", "general"),
]


HARDCODE_COMMON_STRINGS = {
    "password", "passwd", "pwd", "secret", "token", "api_key", "apikey",
    "access_key", "secret_key", "private_key", "auth_token",
    "admin", "root", "test123", "123456", "qwerty",
    "localhost", "127.0.0.1", "0.0.0.0",
    "http://localhost", "https://localhost",
}

HARDCODE_MAGIC_NUMBERS = [
    (r"\b\d{10,}\b", "长数字，可能是手机号/ID硬编码"),
    (r"\b192\.168\.\d{1,3}\.\d{1,3}\b", "内网IP硬编码"),
    (r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "内网IP硬编码"),
    (r"\b172\.(1[6-9]|2[0-9]|3[0-1])\.\d{1,3}\.\d{1,3}\b", "内网IP硬编码"),
]


def strip_strings_and_comments(line: str, language: str) -> str:
    if language == "python":
        line = re.sub(r"#.*$", "", line)
        line = re.sub(r"'[^']*'", "''", line)
        line = re.sub(r'"[^"]*"', '""', line)
        line = re.sub(r"'''[^']*'''", "''''''", line, flags=re.DOTALL)
        line = re.sub(r'"""[^"]*"""', '""""""', line, flags=re.DOTALL)
    elif language == "go":
        line = re.sub(r"//.*$", "", line)
        line = re.sub(r"/\*.*?\*/", "", line, flags=re.DOTALL)
        line = re.sub(r'"[^"]*"', '""', line)
        line = re.sub(r"`[^`]*`", "``", line)
    return line


def find_todos(content: str, language: str) -> List[Dict[str, Any]]:
    todos = []
    lines = content.splitlines()

    lang_patterns = [p for p, lang in TODO_PATTERNS if lang in (language, "general")]
    if language == "python":
        lang_patterns.append(TODO_PATTERNS[0][0])
    elif language == "go":
        lang_patterns.append(TODO_PATTERNS[4][0])

    for i, line in enumerate(lines, 1):
        for pattern in lang_patterns:
            if re.search(pattern, line):
                match = re.search(pattern, line)
                comment_text = line[match.start():].strip()
                todos.append({
                    "line": i,
                    "type": "TODO",
                    "content": comment_text,
                    "severity": "low",
                })
                break

    return todos


def find_hardcoded_values(content: str, language: str) -> List[Dict[str, Any]]:
    issues = []
    lines = content.splitlines()

    SENSITIVE_VALUE_PATTERNS = [
        (r"(?i)sk-[a-zA-Z0-9]{20,}", "疑似 API Key 硬编码 (sk- 前缀)"),
        (r"(?i)ghp_[a-zA-Z0-9]{36}", "疑似 GitHub Token 硬编码"),
        (r"(?i)xox[baprs]-[a-zA-Z0-9-]{10,}", "疑似 Slack Token 硬编码"),
        (r"(?i)-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----", "疑似私钥硬编码"),
        (r"^[a-zA-Z0-9+/=]{40,}$", "疑似密钥/Token 硬编码（长随机字符串）"),
        (r"^[a-f0-9]{32}$", "疑似 MD5 哈希/Token 硬编码"),
        (r"^[a-f0-9]{64}$", "疑似 SHA256 哈希/Token 硬编码"),
    ]

    SENSITIVE_ASSIGN_PATTERNS = [
        (r"(?i)(?:password|passwd|pwd)\s*[=:]\s*['\"]([^'\"]{3,})['\"]", "密码硬编码"),
        (r"(?i)(?:api_key|apikey|api-key|secret_key|secret-key|access_key|access-key|auth_token|auth-token)\s*[=:]\s*['\"]([^'\"]{4,})['\"]", "密钥硬编码"),
        (r"(?i)(?:token|secret)\s*[=:]\s*['\"]([^'\"]{10,})['\"]", "疑似 Token/Secret 硬编码"),
    ]

    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped:
            continue

        if language == "python" and (stripped.startswith("#") or stripped.startswith("import") or stripped.startswith("from ")):
            continue
        if language == "go" and (stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("import ")):
            continue

        if stripped.startswith("print") or stripped.startswith("fmt.Print") or stripped.startswith("log."):
            continue

        line_lower = line.lower()
        if any(k in line_lower for k in ["getenv", "environ", "os.get", "config.get", "flag."]):
            continue

        for pattern, desc in SENSITIVE_ASSIGN_PATTERNS:
            match = re.search(pattern, line)
            if match:
                value = match.group(1).strip()
                if value and not re.match(r"^(os\.|getenv|environ|config)", value, re.IGNORECASE):
                    is_placeholder = re.match(r"^(xxx|---|\.\.\.|<.*>|your_|change_|todo|test)$", value.lower())
                    is_very_short = len(value) <= 5
                    is_var_like = re.match(r"^[a-z_][a-z0-9_]*$", value)
                    if not is_placeholder and not is_very_short and not is_var_like:
                        issues.append({
                            "line": i,
                            "type": "hardcode",
                            "subtype": "sensitive_keyword",
                            "matched": value,
                            "content": line.strip(),
                            "severity": "high",
                            "description": desc,
                        })

        for pattern, desc in SENSITIVE_VALUE_PATTERNS:
            if pattern.startswith("^") and pattern.endswith("$"):
                for token in re.findall(r"['\"]([^'\"]+)['\"]", line):
                    token = token.strip()
                    if re.match(pattern, token):
                        if not re.match(r"^[0-9]+$", token) and not re.match(r"^(true|false|null)$", token.lower()):
                            issues.append({
                                "line": i,
                                "type": "hardcode",
                                "subtype": "api_key",
                                "matched": token,
                                "content": line.strip(),
                                "severity": "high",
                                "description": desc,
                            })
            else:
                matches = re.findall(pattern, line)
                for m in matches:
                    issues.append({
                        "line": i,
                        "type": "hardcode",
                        "subtype": "api_key",
                        "matched": m,
                        "content": line.strip(),
                        "severity": "high",
                        "description": desc,
                    })

        for pattern, desc in HARDCODE_MAGIC_NUMBERS:
            if re.search(pattern, line):
                match = re.search(pattern, line)
                issues.append({
                    "line": i,
                    "type": "hardcode",
                    "subtype": "magic_number",
                    "content": line.strip(),
                    "matched": match.group(0),
                    "severity": "medium",
                    "description": f"疑似硬编码: {desc}",
                })

        if language == "python":
            matches = re.finditer(r'(?<![a-zA-Z_])["\']([^"\']{8,})["\']', line)
            for m in matches:
                value = m.group(1)
                if re.match(r"^[a-zA-Z0-9+/=]{20,}$", value):
                    issues.append({
                        "line": i,
                        "type": "hardcode",
                        "subtype": "long_string",
                        "content": line.strip(),
                        "severity": "medium",
                        "description": "疑似密钥/Token 硬编码（长随机字符串）",
                    })
                elif re.match(r"^[a-f0-9]{32,}$", value.lower()) or re.match(r"^sk-[a-zA-Z0-9]{20,}$", value):
                    issues.append({
                        "line": i,
                        "type": "hardcode",
                        "subtype": "api_key",
                        "content": line.strip(),
                        "severity": "high",
                        "description": "疑似 API Key 硬编码",
                    })

        elif language == "go":
            matches = re.finditer(r'"([^"]{8,})"', line)
            for m in matches:
                value = m.group(1)
                if re.match(r"^[a-zA-Z0-9+/=]{20,}$", value):
                    issues.append({
                        "line": i,
                        "type": "hardcode",
                        "subtype": "long_string",
                        "content": line.strip(),
                        "severity": "medium",
                        "description": "疑似密钥/Token 硬编码（长随机字符串）",
                    })
                elif re.match(r"^[a-f0-9]{32,}$", value.lower()) or re.match(r"^sk-[a-zA-Z0-9]{20,}$", value):
                    issues.append({
                        "line": i,
                        "type": "hardcode",
                        "subtype": "api_key",
                        "content": line.strip(),
                        "severity": "high",
                        "description": "疑似 API Key 硬编码",
                    })

    seen = set()
    unique_issues = []
    for issue in issues:
        key = (issue["line"], issue.get("description", ""), issue.get("matched", ""))
        if key not in seen:
            seen.add(key)
            unique_issues.append(issue)

    return unique_issues


def find_long_functions(content: str, language: str,
                        max_lines: int = 80) -> List[Dict[str, Any]]:
    issues = []

    if language == "python":
        func_pattern = re.compile(r'^(\s*)(?:async\s+)?def\s+(\w+)\s*\(', re.MULTILINE)
        decorator_pattern = re.compile(r'^@')

        lines = content.splitlines()
        matches = list(func_pattern.finditer(content))

        for idx, match in enumerate(matches):
            func_name = match.group(2)
            start_line = content[:match.start()].count('\n') + 1

            actual_start = start_line
            for l in range(start_line - 1, -1, -1):
                if decorator_pattern.match(lines[l]) or (l > 0 and decorator_pattern.match(lines[l - 1])):
                    actual_start = l + 1
                else:
                    break

            indent = match.group(1)

            if idx + 1 < len(matches):
                next_match = matches[idx + 1]
                end_line = content[:next_match.start()].count('\n')
            else:
                end_line = len(lines)

            for l in range(start_line, len(lines)):
                if l >= end_line:
                    break
                line = lines[l]
                if line.strip() and not line.startswith(indent + " ") and not line.startswith(indent + "\t"):
                    if not line.strip().startswith("#") and not line.strip().startswith('"""') and not line.strip().startswith("'''"):
                        end_line = l
                        break

            func_lines = end_line - actual_start + 1
            if func_lines > max_lines:
                issues.append({
                    "line": actual_start,
                    "type": "long_function",
                    "function_name": func_name,
                    "lines": func_lines,
                    "severity": "medium",
                    "description": f"函数 {func_name} 过长（{func_lines} 行），建议拆分",
                })

    elif language == "go":
        func_pattern = re.compile(r'^func\s+(?:\([^)]*\)\s+)?(\w+)\s*\(', re.MULTILINE)

        lines = content.splitlines()
        matches = list(func_pattern.finditer(content))

        for idx, match in enumerate(matches):
            func_name = match.group(1)
            start_line = content[:match.start()].count('\n') + 1

            if idx + 1 < len(matches):
                next_match = matches[idx + 1]
                end_line = content[:next_match.start()].count('\n')
            else:
                end_line = len(lines)

            brace_count = 0
            found_brace = False
            for l in range(start_line - 1, len(lines)):
                line = lines[l]
                for ch in line:
                    if ch == '{':
                        brace_count += 1
                        found_brace = True
                    elif ch == '}':
                        brace_count -= 1
                        if found_brace and brace_count == 0:
                            end_line = l + 1
                            break
                if found_brace and brace_count == 0:
                    break

            func_lines = end_line - start_line + 1
            if func_lines > max_lines:
                issues.append({
                    "line": start_line,
                    "type": "long_function",
                    "function_name": func_name,
                    "lines": func_lines,
                    "severity": "medium",
                    "description": f"函数 {func_name} 过长（{func_lines} 行），建议拆分",
                })

    return issues


def analyze_file_static(content: str, language: str) -> Dict[str, Any]:
    todos = find_todos(content, language)
    hardcodes = find_hardcoded_values(content, language)
    long_funcs = find_long_functions(content, language)

    line_count = len(content.splitlines())

    static_issues = todos + hardcodes + long_funcs

    return {
        "todos": todos,
        "hardcodes": hardcodes,
        "long_functions": long_funcs,
        "static_issues": static_issues,
        "stats": {
            "total_lines": line_count,
            "todo_count": len(todos),
            "hardcode_count": len(hardcodes),
            "long_function_count": len(long_funcs),
            "static_issue_count": len(static_issues),
        }
    }
