# ngrok을 사용한 HTTPS 설정 가이드

## ngrok 설치

1. **ngrok 다운로드**
   - https://ngrok.com/download 접속
   - Windows용 다운로드 및 설치
   - 또는 Chocolatey 사용: `choco install ngrok`

2. **ngrok 계정 생성 (무료)**
   - https://dashboard.ngrok.com/signup
   - 가입 후 Authtoken 복사

3. **ngrok 인증**
   ```bash
   ngrok config add-authtoken YOUR_AUTH_TOKEN
   ```

## ngrok 실행

1. **OAuth 서버 실행**
   ```bash
   python oauth_server.py
   ```

2. **새 터미널에서 ngrok 실행**
   ```bash
   ngrok http 5000
   ```

3. **ngrok URL 확인**
   - ngrok이 제공하는 HTTPS URL을 복사
   - 예: `https://abc123.ngrok-free.app`

4. **슬랙 앱 설정 업데이트**
   - 슬랙 앱 관리 페이지 → "OAuth & Permissions"
   - Redirect URLs에 `https://abc123.ngrok-free.app/oauth/callback` 추가
   - `.env` 파일의 `REDIRECT_URI`도 동일하게 업데이트

5. **브라우저에서 접속**
   - `https://abc123.ngrok-free.app` 접속
   - "Add to Slack" 버튼 클릭

## 주의사항

- ngrok 무료 버전은 세션이 종료되면 URL이 변경됩니다
- 매번 새로운 URL을 슬랙 앱에 등록해야 합니다
- ngrok을 계속 실행해야 합니다

