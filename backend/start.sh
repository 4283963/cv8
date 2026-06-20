#!/bin/bash

cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "创建 Python 虚拟环境..."
    python3 -m venv venv
fi

source venv/bin/activate

echo "安装 Python 依赖..."
pip install -r requirements.txt

if [ ! -f ".env" ]; then
    echo "复制环境变量配置..."
    cp .env.example .env
    echo "请修改 backend/.env 中的大模型配置后重新运行"
fi

echo "启动后端服务 (端口 5001)..."
python app.py
