from flask import Flask, request, jsonify
from flask_cors import CORS

from llm_service import analyze_code

app = Flask(__name__)
CORS(app)


SUPPORTED_LANGUAGES = {"go", "python"}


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
        return jsonify({
            "success": True,
            "commented_code": result["commented_code"],
            "issues": result["issues"],
        })
    except Exception as e:
        return jsonify({"success": False, "error": f"分析失败: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
