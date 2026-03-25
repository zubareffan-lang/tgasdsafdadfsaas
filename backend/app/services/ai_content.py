"""
services/ai_content.py
Генерация контента через OpenAI GPT или Groq (Llama).
"""
import logging
from typing import Literal
from openai import AsyncOpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)

PersonaType = Literal["expert", "friendly", "informative"]

PERSONA_PROMPTS: dict[PersonaType, str] = {
    "expert": (
        "Ты эксперт в данной теме. Пиши авторитетно, конкретно, приводи факты "
        "и профессиональные наблюдения. Тон деловой, но не сухой."
    ),
    "friendly": (
        "Ты дружелюбный пользователь, искренне заинтересованный темой. "
        "Пиши тепло, иногда используй лёгкий юмор, задавай уточняющие вопросы."
    ),
    "informative": (
        "Ты информативный комментатор. Дополняй пост полезными деталями, "
        "ссылками на контекст и структурированными мыслями."
    ),
}

def get_client(api_key: str = None):
    target_key = api_key or settings.OPENAI_API_KEY
    if target_key and target_key.startswith("gsk_"):
        return AsyncOpenAI(
            api_key=target_key,
            base_url="https://api.groq.com/openai/v1"
        )
    return AsyncOpenAI(api_key=target_key)

async def generate_comment(
    post_text: str,
    channel_title: str,
    persona: PersonaType = "friendly",
    language: str = "ru",
    max_length: int = 280,
    user_api_key: str = None,
    user_model: str = None
) -> str:
    client = get_client(user_api_key)
    model = user_model or settings.OPENAI_MODEL
    system_prompt = (
        f"{PERSONA_PROMPTS[persona]}\n\n"
        f"Язык ответа: {language}.\n"
        f"Отвечай только самим комментарием — без кавычек, без пояснений. "
        f"Максимум {max_length} символов. "
        f"Не начинай с 'Интересно!' или похожих клише."
    )
    user_prompt = f"Канал: «{channel_title}»\n\nПост:\n{post_text[:1500]}\n\nНапиши один комментарий."
    try:
        resp = await client.chat.completions.create(
            model=model,
            max_tokens=settings.OPENAI_MAX_TOKENS,
            temperature=0.85,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
        )
        comment = resp.choices[0].message.content.strip()
        return comment[:max_length]
    except Exception as e:
        logger.error("AI generation failed: %s", e)
        return ""

async def generate_profile_bio(
    current_bio: str, 
    account_name: str, 
    persona: PersonaType = "friendly", 
    user_api_key: str = None,
    user_model: str = None
) -> str:
    client = get_client(user_api_key)
    model = user_model or settings.OPENAI_MODEL
    prompt = f"Напиши короткое Telegram bio (до 70 символов) для пользователя {account_name}. Стиль: {persona}. Текущее bio: «{current_bio}»."
    try:
        resp = await client.chat.completions.create(
            model=model,
            max_tokens=100,
            temperature=0.9,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()[:70]
    except Exception as e:
        logger.error("Bio generation failed: %s", e)
        return current_bio

async def score_channel(
    title: str,
    description: str,
    member_count: int,
    avg_views: int,
    post_frequency: float,
    user_api_key: str = None,
    user_model: str = None
) -> float:
    client = get_client(user_api_key)
    model = user_model or settings.OPENAI_MODEL
    prompt = f"Оцени качество канала от 0 до 100. Название: {title}, Подписчики: {member_count}."
    try:
        resp = await client.chat.completions.create(model=model, max_tokens=10, messages=[{"role": "user", "content": prompt}])
        return float(resp.choices[0].message.content.strip())
    except:
        return 50.0