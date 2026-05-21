"""
LLM client avec tournante Mistral → Gemini.
Mistral est le primaire. Si rate limit ou erreur → fallback Gemini automatique.
"""

import json
import os
from loguru import logger

from config import AUTO_TAG_ENABLED

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY", "")
MISTRAL_MODEL = os.getenv("MISTRAL_MODEL", "mistral-small-latest")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


def llm_chat(
    messages: list[dict],
    temperature: float = 0.3,
    max_tokens: int = 4096,
) -> str:
    """Appel LLM avec tournante Mistral → Gemini sur rate limit / erreur."""
    try:
        return _mistral_chat(messages, temperature, max_tokens)
    except Exception as e:
        if _is_rate_limit(e):
            logger.warning(f"Mistral rate limit — fallback Gemini | {e}")
            return _gemini_chat(messages, temperature, max_tokens)
        raise


def _is_rate_limit(e: Exception) -> bool:
    msg = str(e).lower()
    return any(x in msg for x in ["429", "rate limit", "quota", "too many", "resource_exhausted"])


def _mistral_chat(
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> str:
    if not MISTRAL_API_KEY:
        raise ValueError("MISTRAL_API_KEY manquant dans .env")

    from mistralai import Mistral

    client = Mistral(api_key=MISTRAL_API_KEY)
    resp = client.chat.complete(
        model=MISTRAL_MODEL,
        messages=messages,  # type: ignore[arg-type]
        temperature=temperature,
        max_tokens=max_tokens,
    )
    content = resp.choices[0].message.content or ""
    logger.debug(f"Mistral OK | model={MISTRAL_MODEL} | tokens={resp.usage.total_tokens if resp.usage else '?'}")
    return content.strip()


def _gemini_chat(
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> str:
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY manquant dans .env — impossible de fallback")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_API_KEY)

    system_parts = [m["content"] for m in messages if m.get("role") == "system"]
    user_parts = [m["content"] for m in messages if m.get("role") != "system"]

    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
        system_instruction="\n".join(system_parts) if system_parts else None,
    )

    logger.info(f"Gemini fallback | model={GEMINI_MODEL}")
    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="\n\n".join(user_parts),
        config=config,
    )
    return (resp.text or "").strip()


def auto_tag(content: str, mem_type: str, project: str) -> list[str]:
    if not AUTO_TAG_ENABLED:
        return []
    try:
        resp = llm_chat(
            [{
                "role": "user",
                "content": (
                    f"Génère 3 à 5 tags lowercase en anglais pour ce souvenir de type '{mem_type}'"
                    f"{f' (projet: {project})' if project else ''}.\n"
                    f"Réponds UNIQUEMENT avec un JSON array. Ex: [\"tag1\", \"tag2\"]\n\n"
                    f"Souvenir: {content[:500]}"
                ),
            }],
            temperature=0.1,
            max_tokens=80,
        )
        start, end = resp.find("["), resp.rfind("]") + 1
        tags = json.loads(resp[start:end])
        return [t.lower().strip() for t in tags if isinstance(t, str)][:5]
    except Exception as e:
        logger.warning(f"Auto-tag échoué : {e}")
        return []
