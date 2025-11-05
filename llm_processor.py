import openai
from anthropic import Anthropic
from typing import Dict, List, Optional
from loguru import logger
import config
import json
import time
from datetime import datetime


class LLMProcessor:
    def __init__(self):
        self.provider = config.LLM_PROVIDER

        if self.provider == "openai":
            openai.api_key = config.OPENAI_API_KEY
            self.client = openai.OpenAI()
        elif self.provider == "anthropic":
            self.client = Anthropic(api_key=config.ANTHROPIC_API_KEY)

        logger.info(f"LLM Processor initialized with {self.provider}")

    def check_relevance(self, article: Dict, relevance_feedback: str = "") -> Dict:
        """
        Check if article is relevant to target indications
        Returns: {"is_relevant": bool, "indication": str, "relevance_score": float, "reason": str}
        """
        indications_text = "\n".join([
            f"- {key}: {', '.join(terms)}"
            for key, terms in config.INDICATIONS.items()
        ])

        feedback_section = ""
        if relevance_feedback:
            feedback_section = f"\n\n과거 관련성 피드백:\n{relevance_feedback}\n"

        prompt = f"""다음 뉴스 기사가 우리가 관심있는 적응증과 관련이 있는지 분석해주세요.{feedback_section}

**중요 지침:**
1. 기사 제목과 내용에 실제로 명시된 내용만을 바탕으로 판단하세요
2. 추측하지 마세요 - 명확하지 않으면 관련 없음으로 판단하세요
3. 키워드가 있어도 맥락이 맞지 않으면 관련 없음으로 판단하세요

관심 적응증:
{indications_text}

기사 제목: {article['title']}
기사 내용: {article['content'][:1000]}

다음 JSON 형식으로 답변해주세요:
{{
    "is_relevant": true/false,
    "indication": "관련 적응증 카테고리 (epilepsy/parkinsons/alzheimers/sleep_disorders/psychiatric/multiple_sclerosis/migraine/adhd/anxiety_disorders/cns_general) 또는 null",
    "relevance_score": 0.0-1.0 사이의 관련도 점수,
    "reason": "관련 있는/없는 이유를 한 문장으로"
}}"""

        try:
            response = self._call_llm(prompt, temperature=0.05, json_mode=True)  # 0.1 -> 0.05 (더욱 정확하게)
            result = json.loads(response)
            return result
        except Exception as e:
            logger.error(f"Error checking relevance: {e}")
            return {
                "is_relevant": False,
                "indication": None,
                "relevance_score": 0.0,
                "reason": "Error in processing"
            }

    def generate_summary(self, article: Dict, context: str = "", feedback_examples: str = "") -> str:
        """
        Generate Korean summary of the article with optional feedback examples
        """
        feedback_section = ""
        if feedback_examples:
            feedback_section = f"\n\n과거 피드백 예시:\n{feedback_examples}\n"

        prompt = f"""다음 제약/바이오 뉴스를 간결하게 요약해주세요.

**중요 지침:**
1. 주어진 기사 내용만을 바탕으로 요약하세요
2. 추측이나 외부 정보를 추가하지 마세요
3. 기사에 명시되지 않은 내용은 절대 포함하지 마세요
4. 숫자, 날짜, 회사명 등은 정확하게 인용하세요
5. 확실하지 않은 정보는 "~로 알려짐" 등으로 표현하세요

{context}{feedback_section}

기사 제목: {article['title']}
회사: {article.get('company', 'Unknown')}
적응증: {article.get('indication', 'Unknown')}
내용: {article['content']}

다음 형식으로 요약해주세요:
**[회사명] - [핵심 내용 한 줄]**

• 주요 내용 1
• 주요 내용 2
• 주요 내용 3

_적응증: {article.get('indication', 'N/A')}_
_출처: [기사 제목]({article['url']})_"""

        try:
            summary = self._call_llm(prompt, temperature=0.1)  # 0.3 -> 0.1 (더 정확하게)
            return summary
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return f"요약 생성 실패: {article['title']}"

    def improve_summary_with_feedback(self,
                                     original_summary: str,
                                     feedback: str,
                                     article: Dict) -> str:
        """
        Improve summary based on human feedback (RLHF)
        """
        prompt = f"""다음은 제약/바이오 뉴스 요약입니다.

원문 기사: {article['title']}
현재 요약:
{original_summary}

사용자 피드백: {feedback}

피드백을 반영하여 요약을 개선해주세요. 같은 형식을 유지하세요."""

        try:
            improved_summary = self._call_llm(prompt, temperature=0.3)
            return improved_summary
        except Exception as e:
            logger.error(f"Error improving summary: {e}")
            return original_summary

    def _call_llm(self, prompt: str, temperature: float = None, json_mode: bool = False) -> str:
        """Call LLM API with rate limiting"""
        temp = temperature if temperature is not None else config.TEMPERATURE

        try:
            if self.provider == "openai":
                # Add delay to avoid rate limits (tier 1: 3 RPM)
                time.sleep(2)  # 2 seconds between requests

                kwargs = {
                    "model": config.MODEL_NAME,
                    "messages": [
                        {"role": "system", "content": "You are a pharmaceutical industry analyst specializing in neurology and psychiatry."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": temp
                }
                if json_mode:
                    kwargs["response_format"] = {"type": "json_object"}

                response = self.client.chat.completions.create(**kwargs)
                return response.choices[0].message.content

            elif self.provider == "anthropic":
                response = self.client.messages.create(
                    model=config.MODEL_NAME,
                    max_tokens=2000,
                    temperature=temp,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.content[0].text

        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            raise


class FeedbackCollector:
    """Collect and store human feedback for RLHF"""

    def __init__(self):
        self.feedback_store = []

    def add_feedback(self, message_ts: str, reaction: str, summary: str, article: Dict):
        """Store feedback from Slack reactions"""
        feedback = {
            "message_ts": message_ts,
            "reaction": reaction,
            "summary": summary,
            "article": article,
            "timestamp": str(datetime.now())
        }
        self.feedback_store.append(feedback)
        logger.info(f"Added feedback: {reaction} for message {message_ts}")

    def get_positive_examples(self) -> List[Dict]:
        """Get summaries with positive feedback (thumbs up, etc.)"""
        positive_reactions = ["thumbsup", "+1", "white_check_mark"]
        return [f for f in self.feedback_store if f["reaction"] in positive_reactions]

    def get_negative_examples(self) -> List[Dict]:
        """Get summaries with negative feedback"""
        negative_reactions = ["thumbsdown", "-1", "x"]
        return [f for f in self.feedback_store if f["reaction"] in negative_reactions]

    def get_positive_examples_text(self, limit: int = 3) -> str:
        """Get positive examples as formatted text for prompt"""
        positive = self.get_positive_examples()[-limit:]  # Get most recent
        if not positive:
            return ""

        examples = []
        for i, ex in enumerate(positive, 1):
            examples.append(f"좋은 요약 예시 {i}:\n{ex['summary']}")

        return "\n\n".join(examples)


if __name__ == "__main__":
    from datetime import datetime

    processor = LLMProcessor()

    # Test relevance check
    test_article = {
        "title": "Biogen's Alzheimer's Drug Shows Promise in Phase 3 Trial",
        "content": "Biogen announced today that their investigational Alzheimer's disease treatment demonstrated significant cognitive improvements in a Phase 3 clinical trial...",
        "company": "Biogen"
    }

    relevance = processor.check_relevance(test_article)
    print(f"Relevance: {relevance}")

    if relevance["is_relevant"]:
        test_article["indication"] = relevance["indication"]
        summary = processor.generate_summary(test_article)
        print(f"\nSummary:\n{summary}")
