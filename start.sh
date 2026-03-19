#!/bin/bash

# 企業微信機器人 Railway 部署腳本
# ====================================

# 企業微信配置
export WECHAT_TOKEN=${WECHAT_TOKEN:-"your-token-change-me"}
export WECHAT_BOT_ID=${WECHAT_BOT_ID:-"aibuXxpkdrxhypm0jjxrhlv7yqA8dqfxcS4"}
export PORT=${PORT:-5000}

# 啟動命令
echo "=========================================="
echo "企業微信機器人啟動中..."
echo "=========================================="
echo "Bot ID: $WECHAT_BOT_ID"
echo "Token: $WECHAT_TOKEN"
echo "Port: $PORT"
echo "=========================================="

# 運行 Python 伺服器
python server.py
