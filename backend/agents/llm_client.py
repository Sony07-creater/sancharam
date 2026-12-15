import json
import logging
import re
from typing import Any, Dict, Optional
from config import get_settings

logger = logging.getLogger(__name__)


async def invoke_llm_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> Optional[Dict[str, Any]]:
    """Invoke configured LLM (OpenAI or Gemini) and parse JSON response; returns None in demo mode or on failure."""
    settings = get_settings()
    provider = settings.active_llm_provider
    if provider == "demo":
        return None

    try:
        if provider == "openai":
            from langchain_openai import ChatOpenAI
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = ChatOpenAI(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=temperature,
                model_kwargs={"response_format": {"type": "json_object"}},
            )
            resp = await llm.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
            content = resp.content
        elif provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = ChatGoogleGenerativeAI(
                google_api_key=settings.gemini_api_key,
                model=settings.gemini_model,
                temperature=temperature,
            )
            resp = await llm.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
            content = resp.content
        else:
            return None

        if isinstance(content, list):
            content = "".join(str(p) for p in content)

        match = re.search(r"\{[\s\S]*\}", content)
        if match:
            return json.loads(match.group(0))
        return json.loads(content)
    except Exception as exc:
        logger.warning("LLM invocation (%s) failed, continuing with deterministic logic: %s", provider, exc)
        return None


async def invoke_llm_text(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
) -> Optional[str]:
    """Invoke configured LLM for natural-language summary enrichment; returns None if unavailable."""
    settings = get_settings()
    provider = settings.active_llm_provider
    if provider == "demo":
        return None

    try:
        if provider == "openai":
            from langchain_openai import ChatOpenAI
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = ChatOpenAI(api_key=settings.openai_api_key, model=settings.openai_model, temperature=temperature)
            resp = await llm.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
            return str(resp.content).strip()
        elif provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            from langchain_core.messages import HumanMessage, SystemMessage

            llm = ChatGoogleGenerativeAI(google_api_key=settings.gemini_api_key, model=settings.gemini_model, temperature=temperature)
            resp = await llm.ainvoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
            return str(resp.content).strip()
    except Exception as exc:
        logger.warning("LLM text invocation (%s) failed: %s", provider, exc)
    return None
