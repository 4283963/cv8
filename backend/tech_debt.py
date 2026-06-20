from typing import List, Dict, Any


SEVERITY_WEIGHTS = {
    "high": 10,
    "medium": 3,
    "low": 1,
}

ISSUE_TYPE_WEIGHTS = {
    "hardcode": 1.5,
    "long_function": 1.0,
    "TODO": 0.5,
    "llm_high": 1.2,
    "llm_medium": 1.0,
    "llm_low": 0.5,
}

MAX_SCORE = 100
PERFECT_LINES_PER_ISSUE = 100


def get_grade(score: float) -> Dict[str, Any]:
    if score >= 90:
        return {"grade": "A", "label": "优秀", "color": "#67c23a", "grade_color": "#67c23a"}
    elif score >= 80:
        return {"grade": "B", "label": "良好", "color": "#85ce61", "grade_color": "#85ce61"}
    elif score >= 70:
        return {"grade": "C", "label": "一般", "color": "#e6a23c", "grade_color": "#e6a23c"}
    elif score >= 60:
        return {"grade": "D", "label": "较差", "color": "#f56c6c", "grade_color": "#f56c6c"}
    else:
        return {"grade": "F", "label": "危险", "color": "#f56c6c", "grade_color": "#f56c6c"}


def calculate_file_score(file_analysis: Dict[str, Any]) -> Dict[str, Any]:
    total_lines = file_analysis.get("total_lines", 1)
    static_issues = file_analysis.get("static_issues", [])
    llm_issues = file_analysis.get("llm_issues", [])

    weighted_penalty = 0.0

    for issue in static_issues:
        severity = issue.get("severity", "low")
        issue_type = issue.get("type", "TODO")
        base_weight = SEVERITY_WEIGHTS.get(severity, 1)
        type_multiplier = ISSUE_TYPE_WEIGHTS.get(issue_type, 1.0)
        weighted_penalty += base_weight * type_multiplier

    for issue in llm_issues:
        severity = issue.get("severity", "low")
        type_key = f"llm_{severity}"
        base_weight = SEVERITY_WEIGHTS.get(severity, 1)
        type_multiplier = ISSUE_TYPE_WEIGHTS.get(type_key, 1.0)
        weighted_penalty += base_weight * type_multiplier

    expected_max_issues = total_lines / PERFECT_LINES_PER_ISSUE + 1
    normalized_penalty = min(weighted_penalty / (expected_max_issues * 5), 1.0)

    raw_score = MAX_SCORE * (1 - normalized_penalty)
    score = max(0, min(MAX_SCORE, int(round(raw_score))))

    grade_info = get_grade(score)

    return {
        "score": score,
        "grade": grade_info["grade"],
        "grade_label": grade_info["label"],
        "grade_color": grade_info["color"],
        "weighted_penalty": round(weighted_penalty, 2),
        "issue_summary": {
            "total_static": len(static_issues),
            "total_llm": len(llm_issues),
            "by_severity": _count_by_severity(static_issues + llm_issues),
            "by_type": _count_by_type(static_issues + llm_issues),
        }
    }


def _count_by_severity(issues: List[Dict]) -> Dict[str, int]:
    result = {"high": 0, "medium": 0, "low": 0}
    for issue in issues:
        sev = issue.get("severity", "low")
        if sev in result:
            result[sev] += 1
    return result


def _count_by_type(issues: List[Dict]) -> Dict[str, int]:
    result = {}
    for issue in issues:
        t = issue.get("type", "unknown")
        if t not in result:
            result[t] = 0
        result[t] += 1
    return result


def calculate_project_score(file_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not file_results:
        return {
            "score": 0,
            "grade": "F",
            "grade_label": "无数据",
            "grade_color": "#909399",
            "total_lines": 0,
            "total_files": 0,
            "file_scores": [],
            "issue_summary": {
                "total_static": 0,
                "total_llm": 0,
                "by_severity": {"high": 0, "medium": 0, "low": 0},
                "by_type": {},
            },
            "debt_items": {
                "todos": 0,
                "hardcodes": 0,
                "long_functions": 0,
                "llm_issues": 0,
            }
        }

    total_lines = sum(fr.get("total_lines", 0) for fr in file_results)
    total_weighted_penalty = 0.0
    total_expected_issues = 0.0

    file_scores = []
    issue_summary = {
        "total_static": 0,
        "total_llm": 0,
        "by_severity": {"high": 0, "medium": 0, "low": 0},
        "by_type": {},
    }
    debt_items = {
        "todos": 0,
        "hardcodes": 0,
        "long_functions": 0,
        "llm_issues": 0,
    }

    for fr in file_results:
        file_score_data = calculate_file_score(fr)
        file_scores.append({
            "path": fr.get("relative_path", fr.get("path", "")),
            "language": fr.get("language", ""),
            "score": file_score_data["score"],
            "grade": file_score_data["grade"],
            "grade_color": file_score_data["grade_color"],
            "total_lines": fr.get("total_lines", 0),
            "static_issues": len(fr.get("static_issues", [])),
            "llm_issues": len(fr.get("llm_issues", [])),
        })

        total_weighted_penalty += file_score_data["weighted_penalty"]
        file_lines = fr.get("total_lines", 1)
        total_expected_issues += file_lines / PERFECT_LINES_PER_ISSUE + 1

        issue_summary["total_static"] += file_score_data["issue_summary"]["total_static"]
        issue_summary["total_llm"] += file_score_data["issue_summary"]["total_llm"]

        for sev in ["high", "medium", "low"]:
            issue_summary["by_severity"][sev] += file_score_data["issue_summary"]["by_severity"].get(sev, 0)

        for t, count in file_score_data["issue_summary"]["by_type"].items():
            if t not in issue_summary["by_type"]:
                issue_summary["by_type"][t] = 0
            issue_summary["by_type"][t] += count

        debt_items["todos"] += fr.get("todo_count", 0)
        debt_items["hardcodes"] += fr.get("hardcode_count", 0)
        debt_items["long_functions"] += fr.get("long_function_count", 0)
        debt_items["llm_issues"] += len(fr.get("llm_issues", []))

    total_expected_issues = max(total_expected_issues, 1)
    normalized_penalty = min(total_weighted_penalty / (total_expected_issues * 5), 1.0)
    raw_score = MAX_SCORE * (1 - normalized_penalty)
    project_score = max(0, min(MAX_SCORE, int(round(raw_score))))

    grade_info = get_grade(project_score)

    file_scores.sort(key=lambda x: x["score"])

    return {
        "score": project_score,
        "grade": grade_info["grade"],
        "grade_label": grade_info["label"],
        "grade_color": grade_info["grade_color"],
        "total_lines": total_lines,
        "total_files": len(file_results),
        "file_scores": file_scores,
        "worst_files": file_scores[:10],
        "best_files": file_scores[-5:][::-1],
        "issue_summary": issue_summary,
        "debt_items": debt_items,
    }
