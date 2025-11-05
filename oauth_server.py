"""슬랙 OAuth 서버"""
from flask import Flask, request, redirect, render_template_string
import requests
import logging
import os
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# 슬랙 앱 설정 (슬랙 앱 관리 페이지에서 확인)
SLACK_CLIENT_ID = os.getenv("SLACK_CLIENT_ID")
SLACK_CLIENT_SECRET = os.getenv("SLACK_CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI", "http://localhost:5000/oauth/callback")

# 필요한 권한 (scopes)
SCOPES = "chat:write,commands,actions"

# HTML 템플릿
SUCCESS_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>슬랙 앱 설치 완료</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 600px;
            margin: 50px auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .success {
            color: #2eb886;
            font-size: 24px;
            margin-bottom: 20px;
        }
        .token-box {
            background: #f8f8f8;
            padding: 15px;
            border-radius: 4px;
            margin: 20px 0;
            word-break: break-all;
        }
        .copy-btn {
            background: #4a154b;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 4px;
            cursor: pointer;
            margin-top: 10px;
        }
        .copy-btn:hover {
            background: #611f69;
        }
        .instructions {
            margin-top: 20px;
            padding: 15px;
            background: #fff4e6;
            border-radius: 4px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="success">✓ 슬랙 앱 설치가 완료되었습니다!</div>
        
        <h3>Bot Token (xoxb-로 시작):</h3>
        <div class="token-box" id="botToken">{{ bot_token }}</div>
        <button class="copy-btn" onclick="copyToken('botToken')">복사하기</button>
        
        <h3>채널 ID:</h3>
        <div class="token-box" id="channelId">{{ channel_id }}</div>
        <button class="copy-btn" onclick="copyToken('channelId')">복사하기</button>
        
        <div class="instructions">
            <h4>다음 단계:</h4>
            <ol>
                <li>위의 Bot Token을 복사하세요</li>
                <li>프로젝트 루트에 <code>.env</code> 파일을 생성하세요</li>
                <li>다음 내용을 추가하세요:</li>
            </ol>
            <pre style="background: #f0f0f0; padding: 10px; border-radius: 4px;">
SLACK_BOT_TOKEN={{ bot_token }}
SLACK_CHANNEL={{ channel_id }}
VECTOR_DB_PATH=./chroma_db
FEEDBACK_DB_PATH=./feedback_db.json
NEWS_COLLECTION_INTERVAL_HOURS=6
            </pre>
            <p><strong>이제 <code>python main.py</code>를 실행하면 됩니다!</strong></p>
        </div>
    </div>
    
    <script>
        function copyToken(elementId) {
            const element = document.getElementById(elementId);
            const text = element.textContent.trim();
            navigator.clipboard.writeText(text).then(function() {
                alert('복사되었습니다!');
            }, function(err) {
                console.error('복사 실패:', err);
            });
        }
    </script>
</body>
</html>
"""

ERROR_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>오류 발생</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 600px;
            margin: 50px auto;
            padding: 20px;
        }
        .error {
            color: #e01e5a;
            padding: 20px;
            background: #fee;
            border-radius: 4px;
        }
    </style>
</head>
<body>
    <div class="error">
        <h2>오류가 발생했습니다</h2>
        <p>{{ error }}</p>
        <a href="/">다시 시도</a>
    </div>
</body>
</html>
"""


@app.route('/')
def index():
    """시작 페이지 - Slack OAuth URL로 리다이렉트"""
    if not SLACK_CLIENT_ID:
        return render_template_string(ERROR_TEMPLATE, error="SLACK_CLIENT_ID가 설정되지 않았습니다. .env 파일을 확인하세요.")
    
    # Slack OAuth URL 생성
    auth_url = (
        f"https://slack.com/oauth/v2/authorize?"
        f"client_id={SLACK_CLIENT_ID}&"
        f"scope={SCOPES}&"
        f"redirect_uri={REDIRECT_URI}"
    )
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>슬랙 앱 설치</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 50px auto;
                padding: 20px;
                text-align: center;
            }}
            .install-btn {{
                background: #4a154b;
                color: white;
                padding: 15px 30px;
                text-decoration: none;
                border-radius: 4px;
                display: inline-block;
                font-size: 18px;
            }}
            .install-btn:hover {{
                background: #611f69;
            }}
            .instructions {{
                margin-top: 30px;
                text-align: left;
                padding: 20px;
                background: #f8f8f8;
                border-radius: 4px;
            }}
        </style>
    </head>
    <body>
        <h1>슬랙 앱 설치</h1>
        <p>아래 버튼을 클릭하여 슬랙 워크스페이스에 앱을 설치하세요.</p>
        <a href="{auth_url}" class="install-btn">Add to Slack</a>
        
        <div class="instructions">
            <h3>설치 전 확인사항:</h3>
            <ol>
                <li>슬랙 앱 관리 페이지에서 Redirect URL을 설정했는지 확인하세요</li>
                <li>Redirect URL: <code>{REDIRECT_URI}</code></li>
                <li>필요한 권한(Scopes)이 설정되어 있는지 확인하세요:
                    <ul>
                        <li>chat:write</li>
                        <li>commands</li>
                        <li>actions</li>
                    </ul>
                </li>
            </ol>
        </div>
    </body>
    </html>
    """


@app.route('/oauth/callback')
def oauth_callback():
    """OAuth 콜백 - authorization code를 access token으로 교환"""
    code = request.args.get('code')
    error = request.args.get('error')
    
    if error:
        return render_template_string(ERROR_TEMPLATE, error=f"슬랙에서 오류: {error}")
    
    if not code:
        return render_template_string(ERROR_TEMPLATE, error="authorization code가 없습니다.")
    
    # authorization code를 access token으로 교환
    token_url = "https://slack.com/api/oauth.v2.access"
    data = {
        'code': code,
        'client_id': SLACK_CLIENT_ID,
        'client_secret': SLACK_CLIENT_SECRET,
        'redirect_uri': REDIRECT_URI
    }
    
    try:
        response = requests.post(token_url, data=data)
        result = response.json()
        
        if not result.get('ok'):
            error_msg = result.get('error', '알 수 없는 오류')
            return render_template_string(ERROR_TEMPLATE, error=f"토큰 획득 실패: {error_msg}")
        
        # Bot Token 추출
        bot_token = result.get('access_token')
        bot_user_id = result.get('bot_user_id')
        team_id = result.get('team', {}).get('id')
        
        if not bot_token:
            return render_template_string(ERROR_TEMPLATE, error="Bot Token을 찾을 수 없습니다.")
        
        # 채널 ID는 기본값으로 설정 (사용자가 나중에 변경 가능)
        channel_id = f"C{team_id}" if team_id else "C1234567890"
        
        logger.info(f"Bot Token 획득 성공: {bot_token[:20]}...")
        
        # 성공 페이지 렌더링
        return render_template_string(
            SUCCESS_TEMPLATE,
            bot_token=bot_token,
            channel_id=channel_id
        )
        
    except Exception as e:
        logger.error(f"OAuth 처리 중 오류: {e}", exc_info=True)
        return render_template_string(ERROR_TEMPLATE, error=f"서버 오류: {str(e)}")


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    logger.info(f"OAuth 서버 시작: http://localhost:{port}")
    logger.info("브라우저에서 http://localhost:5000 을 열어주세요")
    app.run(host='0.0.0.0', port=port, debug=True)

