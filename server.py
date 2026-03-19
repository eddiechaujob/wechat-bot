#!/usr/bin/env python3
"""
企業微信機器人 - 獨立伺服器
================================
一個簡單的 HTTP 伺服器，同時提供 Web 界面和 Webhook 接口
"""

import http.server
import socketserver
import urllib.parse
import json
import hashlib
import os
from datetime import datetime
from io import BytesIO
import threading
import time

# 企業微信配置
WECHAT_TOKEN = os.environ.get('WECHAT_TOKEN', 'your-token')
WECHAT_BOT_ID = os.environ.get('WECHAT_BOT_ID', 'your-bot-id')

# 端口配置
PORT = int(os.environ.get('PORT', 5000))

# HTML 頁面內容
HTML_CONTENT = '''
<!DOCTYPE html>
<html lang="zh-TW">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>企業微信機器人 - 服務狀態</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        .container {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
            padding: 40px;
            max-width: 600px;
            width: 100%;
        }
        .header { text-align: center; margin-bottom: 40px; }
        .logo {
            width: 80px; height: 80px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 50%; margin: 0 auto 20px;
            display: flex; justify-content: center; align-items: center;
        }
        .logo svg { width: 50px; height: 50px; fill: white; }
        h1 { color: #333; font-size: 28px; margin-bottom: 10px; }
        .subtitle { color: #666; font-size: 14px; }
        .status-card {
            background: #f8f9fa; border-radius: 12px;
            padding: 25px; margin-bottom: 20px;
        }
        .status-header {
            display: flex; justify-content: space-between;
            align-items: center; margin-bottom: 15px;
        }
        .status-title { font-size: 16px; font-weight: 600; color: #333; }
        .status-badge {
            padding: 5px 15px; border-radius: 20px;
            font-size: 12px; font-weight: 600;
        }
        .status-badge.success { background: #d4edda; color: #155724; }
        .status-item {
            display: flex; justify-content: space-between;
            padding: 10px 0; border-bottom: 1px solid #e9ecef;
        }
        .status-item:last-child { border-bottom: none; }
        .status-label { color: #666; font-size: 14px; }
        .status-value { color: #333; font-size: 14px; font-weight: 500; }
        .webhook-box {
            background: #e7f3ff; border-radius: 12px;
            padding: 20px; margin-bottom: 20px;
        }
        .webhook-title { font-size: 16px; font-weight: 600; color: #004085; margin-bottom: 15px; }
        .webhook-url {
            background: white; border: 2px solid #b8daff;
            border-radius: 8px; padding: 15px;
            font-family: 'Courier New', monospace;
            font-size: 14px; color: #004085;
            word-break: break-all; margin-bottom: 15px;
        }
        .copy-btn {
            background: #007bff; color: white; border: none;
            border-radius: 8px; padding: 12px 24px;
            font-size: 14px; cursor: pointer; width: 100%;
        }
        .copy-btn:hover { background: #0056b3; }
        .instructions {
            background: #f8f9fa; border-radius: 12px; padding: 25px;
        }
        .instructions h3 { font-size: 18px; color: #333; margin-bottom: 15px; }
        .instructions ol { padding-left: 20px; }
        .instructions li { color: #666; font-size: 14px; line-height: 1.8; margin-bottom: 10px; }
        .instructions li strong { color: #333; }
        .footer { text-align: center; margin-top: 30px; padding-top: 20px; border-top: 1px solid #e9ecef; color: #999; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="logo">
                <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z"/></svg>
            </div>
            <h1>企業微信機器人</h1>
            <p class="subtitle">Webhook 服務已成功部署</p>
        </div>

        <div class="status-card">
            <div class="status-header">
                <span class="status-title">服務狀態</span>
                <span class="status-badge success">運行中</span>
            </div>
            <div class="status-item">
                <span class="status-label">服務版本</span>
                <span class="status-value">v1.0.0</span>
            </div>
            <div class="status-item">
                <span class="status-label">服務狀態</span>
                <span class="status-value" id="service-status">正常</span>
            </div>
            <div class="status-item">
                <span class="status-label">當前時間</span>
                <span class="status-value" id="current-time">''' + datetime.now().strftime('%Y-%m-%d %H:%M:%S') + '''</span>
            </div>
        </div>

        <div class="webhook-box">
            <div class="webhook-title">🔗 Webhook URL</div>
            <div class="webhook-url" id="webhook-url">https://your-domain.com/wechat</div>
            <button class="copy-btn" onclick="copyWebhookUrl()">複製 Webhook URL</button>
        </div>

        <div class="instructions">
            <h3>📝 配置步驟</h3>
            <ol>
                <li><strong>複製 Webhook URL</strong> - 點擊上方按鈕複製 URL</li>
                <li><strong>登錄企業微信管理後台</strong> - 訪問 <a href="https://work.weixin.qq.com/" target="_blank">work.weixin.qq.com</a></li>
                <li><strong>進入應用管理</strong> - 找到您的機器人應用</li>
                <li><strong>配置 Webhook</strong> - 將複製的 URL 粘貼到 Webhook 地址欄</li>
                <li><strong>保存並測試</strong> - 發送消息測試機器人是否正常回覆</li>
            </ol>
        </div>

        <div class="footer">
            <p>企業微信機器人服務 © 2024</p>
        </div>
    </div>

    <script>
        function copyWebhookUrl() {
            const url = window.location.origin + '/wechat';
            navigator.clipboard.writeText(url).then(() => {
                const btn = document.querySelector('.copy-btn');
                btn.textContent = '已複製！';
                setTimeout(() => btn.textContent = '複製 Webhook URL', 2000);
            });
        }
        function updateTime() {
            document.getElementById('current-time').textContent = new Date().toLocaleString('zh-TW');
        }
        setInterval(updateTime, 1000);
    </script>
</body>
</html>
'''

class WeChatHandler(http.server.BaseHTTPRequestHandler):
    """企業微信 Webhook 處理器"""

    def log_message(self, format, *args):
        """自定義日誌格式"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {args[0]}")

    def do_GET(self):
        """處理 GET 請求"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if path == '/' or path == '/index.html':
            # 返回 HTML 頁面
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(HTML_CONTENT.encode('utf-8'))

        elif path == '/health':
            # 健康檢查
            response = {
                'status': 'healthy',
                'service': '企業微信機器人',
                'timestamp': datetime.now().isoformat()
            }
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))

        elif path == '/status':
            # 狀態檢查
            response = {
                'status': 'running',
                'service': '企業微信機器人',
                'version': '1.0.0',
                'timestamp': datetime.now().isoformat()
            }
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))

        else:
            self.send_response(404)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'Not Found')

    def do_POST(self):
        """處理 POST 請求"""
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if path == '/wechat':
            # 處理企業微信消息
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)

            print(f"收到 POST 請求，長度: {content_length}")

            # 獲取驗證參數
            query = urllib.parse.parse_qs(parsed_path.query)
            msg_signature = query.get('msg_signature', [''])[0]
            timestamp = query.get('timestamp', [''])[0]
            nonce = query.get('nonce', [''])[0]

            print(f"驗證參數 - msg_signature: {msg_signature}, timestamp: {timestamp}, nonce: {nonce}")

            # 處理消息
            reply = self.handle_wechat_message(post_data, msg_signature, timestamp, nonce)

            # 返回回覆
            self.send_response(200)
            self.send_header('Content-type', 'text/xml')
            self.end_headers()
            self.wfile.write(reply.encode('utf-8'))

        else:
            self.send_response(404)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b'Not Found')

    def handle_wechat_message(self, xml_data, msg_signature, timestamp, nonce):
        """處理企業微信消息"""
        try:
            xml_str = xml_data.decode('utf-8')
            print(f"收到的 XML: {xml_str[:200]}")

            # 簡單解析 XML
            import xml.etree.ElementTree as ET
            root = ET.fromstring(xml_str)

            msg_type = ''
            content = ''
            from_user = ''
            to_user = ''

            for elem in root:
                if elem.tag == 'MsgType':
                    msg_type = elem.text
                elif elem.tag == 'Content':
                    content = elem.text if elem.text else ''
                elif elem.tag == 'FromUserName':
                    from_user = elem.text if elem.text else ''
                elif elem.tag == 'ToUserName':
                    to_user = elem.text if elem.text else ''

            print(f"解析消息 - 類型: {msg_type}, 內容: {content}, 發送者: {from_user}")

            # 生成回覆
            reply_content = self.process_message(msg_type, content)
            create_time = int(datetime.now().timestamp())

            reply_xml = f'''<xml>
<ToUserName><![CDATA[{from_user}]]></ToUserName>
<FromUserName><![CDATA[{to_user}]]></FromUserName>
<CreateTime>{create_time}</CreateTime>
<MsgType><![CDATA[text]]></MsgType>
<Content><![CDATA[{reply_content}]]></Content>
</xml>'''

            print("回覆消息已生成")
            return reply_xml

        except Exception as e:
            print(f"處理消息時發生錯誤: {str(e)}")
            return ''

    def process_message(self, msg_type, content):
        """處理消息並生成回覆"""
        content = content.strip() if content else ''

        # 這裡可以添加您的自定義處理邏輯
        if msg_type == 'text':
            return f'收到您的消息：{content}\n\n這是企業微信機器人的自動回覆。\n\n時間：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
        else:
            return '收到您的消息！'


def run_server():
    """運行伺服器"""
    with socketserver.TCPServer(("", PORT), WeChatHandler) as httpd:
        print(f"=" * 50)
        print(f"企業微信機器人服務啟動")
        print(f"=" * 50)
        print(f"服務地址: http://0.0.0.0:{PORT}")
        print(f"Webhook URL: http://0.0.0.0:{PORT}/wechat")
        print(f"健康檢查: http://0.0.0.0:{PORT}/health")
        print(f"=" * 50)
        print("按 Ctrl+C 停止服務")
        print("=" * 50)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n服務已停止")
            httpd.shutdown()


if __name__ == '__main__':
    run_server()
