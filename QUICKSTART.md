# 빠른 시작 가이드

## 🚀 5분 만에 시작하기

### 1단계: 슬랙 앱 생성 및 설정

1. **슬랙 앱 생성**
   - https://api.slack.com/apps 접속
   - "Create New App" → "From scratch" 선택
   - 앱 이름 입력 후 워크스페이스 선택

2. **OAuth 설정**
   - "OAuth & Permissions" 메뉴로 이동
   - "Redirect URLs" 섹션에서 "Add New Redirect URL" 클릭
   - `http://localhost:5000/oauth/callback` 추가
   - "Save URLs" 클릭

3. **권한(Scopes) 설정**
   - "Bot Token Scopes" 섹션에서 다음 권한 추가:
     - `chat:write` - 메시지 전송
     - `commands` - 슬래시 명령어
     - `actions` - 버튼 클릭 등
   - "Save Changes" 클릭

4. **Client ID와 Secret 복사**
   - "Basic Information" 메뉴로 이동
   - "App Credentials" 섹션에서 다음을 복사:
     - **Client ID** (앱 ID 아래에 있음)
     - **Client Secret** (Show 클릭 후 복사)

### 2단계: OAuth 서버 실행하여 토큰 획득

1. **환경 변수 설정**
   `.env` 파일을 프로젝트 루트에 생성하고 다음 내용을 입력하세요:

   ```env
   SLACK_CLIENT_ID=your-client-id-here
   SLACK_CLIENT_SECRET=your-client-secret-here
   REDIRECT_URI=http://localhost:5000/oauth/callback
   ```

2. **OAuth 서버 실행**
   ```bash
   python oauth_server.py
   ```

3. **브라우저에서 토큰 획득**
   - 브라우저에서 http://localhost:5000 열기
   - "Add to Slack" 버튼 클릭
   - 슬랙 워크스페이스 선택 및 권한 승인
   - 완료 후 표시되는 **Bot Token**과 **채널 ID**를 복사

4. **.env 파일 업데이트**
   복사한 토큰을 `.env` 파일에 추가:
   ```env
   SLACK_CLIENT_ID=your-client-id-here
   SLACK_CLIENT_SECRET=your-client-secret-here
   REDIRECT_URI=http://localhost:5000/oauth/callback
   
   SLACK_BOT_TOKEN=xoxb-복사한-토큰-여기
   SLACK_CHANNEL=복사한-채널-ID-여기
   VECTOR_DB_PATH=./chroma_db
   FEEDBACK_DB_PATH=./feedback_db.json
   NEWS_COLLECTION_INTERVAL_HOURS=6
   ```

### 3단계: 패키지 설치

```bash
pip install -r requirements.txt
```

### 4단계: 실행

**방법 1: 한 번만 실행 (테스트용)**

```bash
python main.py
```

**방법 2: 스케줄 실행 (6시간마다 자동 실행)**

`main.py` 파일을 열고 마지막 부분을 다음과 같이 수정:

```python
def main():
    """메인 함수"""
    pipeline = NewsMonitoringPipeline()
    
    # 스케줄 실행 (주석 해제)
    pipeline.run_scheduled()
    
    # 또는 한 번만 실행 (주석 처리)
    # pipeline.run_once()
```

그 다음 실행:

```bash
python main.py
```

### 5단계: 슬랙 봇 실행 (피드백 수집용)

새 터미널 창에서:

```bash
python slack_bot.py
```

이제 슬랙에서:
- 뉴스 메시지의 버튼을 클릭하여 피드백 제공
- `/feedback_stats` 명령어로 피드백 통계 확인

## 📋 전체 작업 흐름

```
1. 뉴스 수집 (Google News RSS)
   ↓
2. 최근 7일 이내 뉴스 필터링
   ↓
3. RAG 시스템에 뉴스 추가 (벡터 DB 저장)
   ↓
4. 적응증별 관련 뉴스 검색 (5개 적응증)
   ↓
5. RLHF 기반 임계값으로 필터링
   ↓
6. 슬랙에 뉴스 전송
   ↓
7. 사용자 피드백 수집 (슬랙 버튼)
   ↓
8. 피드백 기반 임계값 자동 조정
```

## 🎯 주요 적응증

시스템이 자동으로 필터링하는 적응증:
- 뇌전증
- 파킨슨
- 알츠하이머
- 수면장애
- 정신과 질환

## 🏢 모니터링 제약사

자동으로 뉴스를 수집하는 제약사:
- Otsuka
- Takeda
- Biogen
- UCB
- Jazz
- Eisai
- Teva
- SK바이오팜

## 💡 팁

### 뉴스가 너무 많이 나오는 경우
- `rlhf_system.py`의 `adjust_search_threshold` 함수에서 기본 임계값을 높이세요 (0.7 → 0.8)
- 슬랙에서 "👎 관련 없음" 버튼을 많이 클릭하면 자동으로 임계값이 높아집니다

### 뉴스가 너무 적게 나오는 경우
- 임계값을 낮추세요 (0.7 → 0.6)
- 슬랙에서 "👍 관련 있음" 버튼을 많이 클릭하면 자동으로 임계값이 낮아집니다

### 수집 간격 조정
`.env` 파일에서 `NEWS_COLLECTION_INTERVAL_HOURS` 값을 변경하세요:
- `6` = 6시간마다
- `12` = 12시간마다
- `24` = 하루에 한 번

## ❓ 문제 해결

### "ModuleNotFoundError" 오류
```bash
pip install -r requirements.txt
```

### "슬랙 메시지 전송 실패" 오류
- `.env` 파일의 `SLACK_BOT_TOKEN` 확인
- 슬랙 앱에 `chat:write` 권한이 있는지 확인
- 채널 ID가 올바른지 확인

### "벡터 DB 오류" 오류
```bash
# chroma_db 폴더 삭제 후 재실행
rm -rf chroma_db
python main.py
```

### "뉴스가 수집되지 않음"
- 인터넷 연결 확인
- Google News RSS 접근 가능 여부 확인
- 방화벽 설정 확인

## 📞 예제 실행 결과

성공적으로 실행되면 다음과 같은 로그가 출력됩니다:

```
2024-01-01 10:00:00 - INFO - 뉴스 수집 및 처리 시작
2024-01-01 10:00:01 - INFO - 수집된 뉴스: 45개
2024-01-01 10:00:02 - INFO - 최근 뉴스: 38개
2024-01-01 10:00:05 - INFO - RAG 시스템에 뉴스 추가 중...
2024-01-01 10:00:10 - INFO - 뇌전증 관련 뉴스: 5개
2024-01-01 10:00:10 - INFO - 파킨슨 관련 뉴스: 3개
2024-01-01 10:00:10 - INFO - 슬랙 전송 완료
```

슬랙 채널에는 다음과 같은 형식으로 메시지가 전송됩니다:

```
📰 뇌전증 관련 뉴스

🟢 관련성: 0.25
📅 2024-01-01
📰 Reuters

[버튼: 👍 관련 있음] [버튼: 👎 관련 없음] [버튼: 🔗 원문 보기]
```

