import os
import threading
import time
import uuid
from typing import Dict, Any
from flask import Flask, request, jsonify
from flask_cors import CORS

from llm_service import analyze_code
from scanner import scan_project
from static_analyzer import analyze_file_static
from tech_debt import calculate_project_score, calculate_file_score

app = Flask(__name__)
CORS(app)


SUPPORTED_LANGUAGES = {"go", "python"}


scan_tasks: Dict[str, Dict[str, Any]] = {}


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "message": "服务运行正常"})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    code = data.get("code", "").strip()
    language = data.get("language", "").lower()

    if not code:
        return jsonify({"error": "代码不能为空"}), 400

    if language not in SUPPORTED_LANGUAGES:
        return jsonify({"error": f"不支持的语言: {language}，仅支持 go 和 python"}), 400

    try:
        result = analyze_code(code, language)

        static_result = analyze_file_static(code, language)

        file_analysis = {
            "total_lines": static_result["stats"]["total_lines"],
            "static_issues": static_result["static_issues"],
            "llm_issues": result.get("issues", []),
            "todo_count": static_result["stats"]["todo_count"],
            "hardcode_count": static_result["stats"]["hardcode_count"],
            "long_function_count": static_result["stats"]["long_function_count"],
        }

        score_result = calculate_file_score(file_analysis)

        return jsonify({
            "success": True,
            "commented_code": result["commented_code"],
            "issues": result["issues"],
            "static_analysis": static_result,
            "file_score": score_result,
        })
    except Exception as e:
        return jsonify({"success": False, "error": f"分析失败: {str(e)}"}), 500


@app.route("/api/scan", methods=["POST"])
def start_scan():
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    project_path = data.get("path", "").strip()
    enable_llm = data.get("enable_llm", True)
    extra_ignore_dirs = data.get("ignore_dirs", [])
    extra_ignore_files = data.get("ignore_files", [])

    if not project_path:
        return jsonify({"error": "项目路径不能为空"}), 400

    if not os.path.exists(project_path):
        return jsonify({"error": f"路径不存在: {project_path}"}), 400

    if not os.path.isdir(project_path):
        return jsonify({"error": f"路径不是目录: {project_path}"}), 400

    task_id = str(uuid.uuid4())

    task_info = {
        "task_id": task_id,
        "status": "scanning",
        "project_path": project_path,
        "start_time": time.time(),
        "end_time": None,
        "total_files": 0,
        "processed_files": 0,
        "files": [],
        "file_results": [],
        "error": None,
    }
    scan_tasks[task_id] = task_info

    thread = threading.Thread(
        target=_process_scan_task,
        args=(task_id, project_path, enable_llm, extra_ignore_dirs, extra_ignore_files),
        daemon=True,
    )
    thread.start()

    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "扫描任务已启动",
    })


def _process_scan_task(task_id: str, project_path: str, enable_llm: bool,
                       extra_ignore_dirs: list, extra_ignore_files: list):
    task = scan_tasks.get(task_id)
    if not task:
        return

    try:
        files = scan_project(project_path, extra_ignore_dirs, extra_ignore_files)
        task["total_files"] = len(files)
        task["files"] = files

        if len(files) == 0:
            task["status"] = "completed"
            task["end_time"] = time.time()
            return

        task["status"] = "analyzing"

        file_results = []
        for idx, file_info in enumerate(files):
            try:
                static_result = analyze_file_static(file_info["content"], file_info["language"])

                llm_result = {"commented_code": file_info["content"], "issues": []}
                if enable_llm:
                    try:
                        llm_result = analyze_code(file_info["content"], file_info["language"])
                    except Exception as llm_err:
                        llm_result = {
                            "commented_code": file_info["content"],
                            "issues": [{"line": 0, "severity": "low",
                                        "description": f"LLM 分析失败: {str(llm_err)[:100]}",
                                        "suggestion": "稍后重试"}],
                        }

                file_result = {
                    "path": file_info["path"],
                    "relative_path": file_info["relative_path"],
                    "filename": file_info["filename"],
                    "language": file_info["language"],
                    "total_lines": file_info["lines"],
                    "size": file_info["size"],
                    "original_code": file_info["content"],
                    "commented_code": llm_result["commented_code"],
                    "static_issues": static_result["static_issues"],
                    "llm_issues": llm_result.get("issues", []),
                    "todo_count": static_result["stats"]["todo_count"],
                    "hardcode_count": static_result["stats"]["hardcode_count"],
                    "long_function_count": static_result["stats"]["long_function_count"],
                    "todos": static_result["todos"],
                    "hardcodes": static_result["hardcodes"],
                    "long_functions": static_result["long_functions"],
                }
                file_results.append(file_result)

            except Exception as file_err:
                file_results.append({
                    "path": file_info["path"],
                    "relative_path": file_info["relative_path"],
                    "filename": file_info["filename"],
                    "language": file_info["language"],
                    "total_lines": file_info["lines"],
                    "size": file_info["size"],
                    "original_code": file_info["content"],
                    "commented_code": file_info["content"],
                    "static_issues": [],
                    "llm_issues": [],
                    "todo_count": 0,
                    "hardcode_count": 0,
                    "long_function_count": 0,
                    "todos": [],
                    "hardcodes": [],
                    "long_functions": [],
                    "error": str(file_err),
                })

            task["processed_files"] = idx + 1
            task["file_results"] = file_results

        project_score = calculate_project_score(file_results)
        task["project_score"] = project_score

        task["status"] = "completed"
        task["end_time"] = time.time()

    except Exception as e:
        task["status"] = "failed"
        task["error"] = str(e)
        task["end_time"] = time.time()


@app.route("/api/scan/<task_id>", methods=["GET"])
def get_scan_status(task_id: str):
    task = scan_tasks.get(task_id)
    if not task:
        return jsonify({"error": f"任务不存在: {task_id}"}), 404

    response = {
        "task_id": task["task_id"],
        "status": task["status"],
        "project_path": task["project_path"],
        "start_time": task["start_time"],
        "end_time": task["end_time"],
        "total_files": task["total_files"],
        "processed_files": task["processed_files"],
        "error": task["error"],
    }

    if task["status"] == "completed":
        response["project_score"] = task.get("project_score", {})
        response["files"] = [
            {
                "relative_path": f["relative_path"],
                "filename": f["filename"],
                "language": f["language"],
                "total_lines": f["total_lines"],
                "todo_count": f.get("todo_count", 0),
                "hardcode_count": f.get("hardcode_count", 0),
                "long_function_count": f.get("long_function_count", 0),
            }
            for f in task.get("file_results", [])
        ]

    return jsonify({"success": True, "data": response})


@app.route("/api/scan/<task_id>/files", methods=["GET"])
def get_scan_files(task_id: str):
    task = scan_tasks.get(task_id)
    if not task:
        return jsonify({"error": f"任务不存在: {task_id}"}), 404

    files = task.get("file_results", [])

    file_list = []
    for f in files:
        file_analysis = {
            "total_lines": f.get("total_lines", 0),
            "static_issues": f.get("static_issues", []),
            "llm_issues": f.get("llm_issues", []),
            "todo_count": f.get("todo_count", 0),
            "hardcode_count": f.get("hardcode_count", 0),
            "long_function_count": f.get("long_function_count", 0),
        }
        score = calculate_file_score(file_analysis)
        file_list.append({
            "relative_path": f["relative_path"],
            "filename": f["filename"],
            "language": f["language"],
            "total_lines": f["total_lines"],
            "size": f.get("size", 0),
            "todo_count": f.get("todo_count", 0),
            "hardcode_count": f.get("hardcode_count", 0),
            "long_function_count": f.get("long_function_count", 0),
            "static_issue_count": len(f.get("static_issues", [])),
            "llm_issue_count": len(f.get("llm_issues", [])),
            "score": score["score"],
            "grade": score["grade"],
            "grade_color": score["grade_color"],
            "has_error": "error" in f,
        })

    file_list.sort(key=lambda x: x["score"])

    return jsonify({
        "success": True,
        "total_files": len(file_list),
        "files": file_list,
    })


@app.route("/api/scan/<task_id>/file/<path:relative_path>", methods=["GET"])
def get_file_detail(task_id: str, relative_path: str):
    task = scan_tasks.get(task_id)
    if not task:
        return jsonify({"error": f"任务不存在: {task_id}"}), 404

    target_file = None
    for f in task.get("file_results", []):
        if f["relative_path"] == relative_path:
            target_file = f
            break

    if not target_file:
        return jsonify({"error": f"文件不存在: {relative_path}"}), 404

    file_analysis = {
        "total_lines": target_file.get("total_lines", 0),
        "static_issues": target_file.get("static_issues", []),
        "llm_issues": target_file.get("llm_issues", []),
        "todo_count": target_file.get("todo_count", 0),
        "hardcode_count": target_file.get("hardcode_count", 0),
        "long_function_count": target_file.get("long_function_count", 0),
    }
    score = calculate_file_score(file_analysis)

    all_issues = []
    for issue in target_file.get("todos", []):
        all_issues.append({
            **issue,
            "source": "static",
        })
    for issue in target_file.get("hardcodes", []):
        all_issues.append({
            **issue,
            "source": "static",
        })
    for issue in target_file.get("long_functions", []):
        all_issues.append({
            **issue,
            "source": "static",
        })
    for issue in target_file.get("llm_issues", []):
        all_issues.append({
            **issue,
            "source": "llm",
        })

    all_issues.sort(key=lambda x: (
        {"high": 0, "medium": 1, "low": 2}.get(x.get("severity", "low"), 3),
        x.get("line", 0)
    ))

    return jsonify({
        "success": True,
        "data": {
            "path": target_file["path"],
            "relative_path": target_file["relative_path"],
            "filename": target_file["filename"],
            "language": target_file["language"],
            "total_lines": target_file["total_lines"],
            "size": target_file.get("size", 0),
            "original_code": target_file["original_code"],
            "commented_code": target_file["commented_code"],
            "score": score,
            "todos": target_file.get("todos", []),
            "hardcodes": target_file.get("hardcodes", []),
            "long_functions": target_file.get("long_functions", []),
            "llm_issues": target_file.get("llm_issues", []),
            "all_issues": all_issues,
        }
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
