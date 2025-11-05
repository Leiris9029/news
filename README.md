# 제약/바이오 뉴스 자동화 시스템 (RLHF + RAG)

8개 주요 제약사의 최신 뉴스를 자동으로 수집하고, 관심 적응증에 맞게 필터링하여 Slack으로 전송하는 시스템입니다.

## 주요 기능

- 🔍 **자동 뉴스 수집**: RSS 피드 및 회사 웹사이트에서 자동 크롤링
- 🎯 **적응증 필터링**: LLM을 사용한 관련성 자동 판단
- 🤖 **RAG 시스템**: 과거 뉴스 맥락을 활용한 더 나은 요약
- 📝 **RLHF**: Slack 리액션을 통한 지속적인 품질 개선
- 💬 **Slack 연동**: 자동으로 정리된 뉴스를 Slack 채널에 전송

## 대상 제약사

- Otsuka (오츠카)
- Takeda (다케다)
- Biogen (바이오젠)
- UCB
- Jazz Pharmaceuticals
- Eisai (에자이)
- Teva (테바)
- SK바이오팜

## 관심 적응증

- 뇌전증 (Epilepsy)
- 파킨슨병 (Parkinson's Disease)
- 알츠하이머 (Alzheimer's Disease)
- 수면장애 (Sleep Disorders)
- 정신과 질환 (Psychiatric Disorders)

## 시스템 아키텍처

```
뉴스 수집 → 관련성 필터링 (LLM) → RAG 시스템 → 요약 생성 → Slack 전송
    ↓                                    ↑
   저장 ←───────────────────────────────┘
    ↓
RLHF 피드백 수집 (Slack 리액션)
```

## 설치 방법

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경 변수 설정

`.env.example`을 복사하여 `.env` 파일을 생성하고 필요한 값을 입력하세요:

```bash
cp .env.example .env
```

필수 설정:
- `OPENAI_API_KEY` 또는 `ANTHROPIC_API_KEY`: LLM API 키
- `SLACK_BOT_TOKEN`: Slack 봇 토큰
- `SLACK_CHANNEL_ID`: 뉴스를 전송할 Slack 채널 ID

### 3. Slack 봇 설정

1. [Slack API](https://api.slack.com/apps)에서 새 앱 생성
2. 다음 권한 추가:
   - `chat:write` - 메시지 전송
   - `reactions:read` - 리액션 읽기
   - `reactions:write` - 리액션 추가
3. 봇 토큰을 `.env`에 추가
4. 봇을 원하는 채널에 초대

## 사용 방법

### 테스트 실행

```bash
# Slack 연결 테스트
python main.py --test

# 한 번만 실행 (스케줄링 없이)
python main.py --once
```

### 스케줄 실행

```bash
# 6시간마다 자동 실행 (기본값)
python main.py
```

### 설정 변경

`config.py`에서 다음을 조정할 수 있습니다:
- `SCRAPE_INTERVAL_HOURS`: 실행 주기 (기본: 6시간)
- `MAX_NEWS_AGE_DAYS`: 수집할 뉴스의 최대 나이 (기본: 7일)
- `LLM_PROVIDER`: 사용할 LLM (openai 또는 anthropic)
- `MODEL_NAME`: 모델 이름

## 파일 구조

```
article_auto/
├── main.py                 # 메인 실행 파일
├── config.py              # 설정 파일
├── news_scraper.py        # 뉴스 수집 모듈
├── llm_processor.py       # LLM 처리 (필터링, 요약, RLHF)
├── rag_system.py          # RAG 시스템 (ChromaDB)
├── slack_notifier.py      # Slack 연동
├── database.py            # DB 모델 (선택사항)
├── requirements.txt       # 의존성
└── .env                   # 환경 변수 (생성 필요)
```

## RLHF 작동 방식

1. 봇이 Slack에 뉴스 요약 전송
2. 자동으로 👍 👎 👀 리액션 추가
3. 사용자가 리액션으로 피드백 제공
4. 시스템이 피드백을 수집하여 향후 요약 품질 개선

## RAG 시스템 작동 방식

1. 모든 뉴스를 ChromaDB에 벡터로 저장
2. 새 뉴스 요약 시 유사한 과거 뉴스 검색
3. 과거 맥락을 활용하여 더 풍부한 요약 생성

## 문제 해결

### Slack 연결 실패
- `.env`의 `SLACK_BOT_TOKEN`과 `SLACK_CHANNEL_ID` 확인
- 봇이 채널에 초대되었는지 확인

### LLM API 오류
- API 키가 올바른지 확인
- API 사용량 제한을 확인

### 뉴스가 수집되지 않음
- 인터넷 연결 확인
- `config.py`의 뉴스 소스 URL 확인

## 향후 개선 사항

- [ ] 더 많은 뉴스 소스 추가
- [ ] 바이오텍 파트너십 자동 탐지
- [ ] 임상 시험 결과 상세 분석
- [ ] 이메일 다이제스트 기능
- [ ] 웹 대시보드
- [ ] Fine-tuning을 통한 RLHF 구현

## 라이선스

MIT License
