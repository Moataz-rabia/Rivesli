# =============================================================================
# Fichier: ai_client.py
# Projet: Rivesli - Application de révision en français
# Description: Client pour l'appel au modèle IA avec gestion des retry et de la sortie structurée.
# =============================================================================
import json
import logging
import time
from asyncio import sleep
from pathlib import Path
from typing import Any

import httpx
from pydantic import ValidationError

from ..core.config import settings
from ..core.exceptions import AiUnavailableError, InvalidAiResponseError
from ..schemas.quiz import QuizContent
from ..schemas.summary import Fiche

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "summary.md"
QUIZ_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "quiz.md"
logger = logging.getLogger(__name__)
_TRANSIENT = (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError)


def _gemini_schema(model: Any) -> dict[str, Any]:
    schema = model.model_json_schema()
    defs = schema.get("$defs", {})

    def resolve(node: Any) -> Any:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if ref:
                return resolve(defs[ref.rsplit("/", 1)[-1]])
            variants = node.get("anyOf")
            if variants:
                resolved = [resolve(variant) for variant in variants]
                allowed = [variant for variant in resolved if variant.get("type") != "null"]
                if len(allowed) == 1 and len(allowed) != len(resolved):
                    result = dict(allowed[0])
                    result["nullable"] = True
                    return result
                return {"anyOf": resolved}
            return {
                key: resolve(value)
                for key, value in node.items()
                if key not in {"$defs", "title", "default"}
            }
        if isinstance(node, list):
            return [resolve(value) for value in node]
        return node

    return resolve(schema)


FICHE_SCHEMA = _gemini_schema(Fiche)
QUIZ_SCHEMA = _gemini_schema(QuizContent)


def _log_step(step: str, started: float, summary_id: str | None, ok: bool = True) -> None:
    logger.info(
        "generation etape",
        extra={
            "summary_id": summary_id,
            "etape": step,
            "duree_ms": round((time.perf_counter() - started) * 1000, 1),
            "succes": ok,
        },
    )


class AIClient:
    def __init__(self, api_key: str | None = None, model: str | None = None, transport=None):
        self._api_key = api_key if api_key is not None else settings.gemini_api_key
        self._model = model or settings.gemini_model
        self._transport = transport

    async def _post(self, body: dict) -> httpx.Response:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._model}:generateContent"
        async with httpx.AsyncClient(timeout=120, transport=self._transport) as client:
            response = await client.post(
                url,
                params={"key": self._api_key},
                json=body,
            )
            response.raise_for_status()
            return response

    async def _generate_json(
        self,
        *,
        prompt_path: Path,
        user_text: str,
        schema: dict[str, Any],
        model: type[Fiche] | type[QuizContent],
        summary_id: str | None = None,
    ) -> dict:
        try:
            prompt = prompt_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise AiUnavailableError() from exc
        body = {
            "system_instruction": {"parts": [{"text": prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_text}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.2,
            },
        }

        max_attempts = max(1, settings.ai_max_attempts)
        validation_retries = 0
        call_started = time.perf_counter()

        for attempt in range(1, max_attempts + 1):
            try:
                response = await self._post(body)
            except _TRANSIENT as exc:
                if attempt == max_attempts:
                    _log_step("appel_ia", call_started, summary_id, False)
                    raise AiUnavailableError() from exc
                await sleep(settings.ai_retry_base_seconds * 2 ** (attempt - 1))
                continue
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code in {408, 429} or exc.response.status_code >= 500:
                    if attempt == max_attempts:
                        _log_step("appel_ia", call_started, summary_id, False)
                        raise AiUnavailableError() from exc
                    await sleep(settings.ai_retry_base_seconds * 2 ** (attempt - 1))
                    continue
                _log_step("appel_ia", call_started, summary_id, False)
                raise AiUnavailableError() from exc
            except httpx.HTTPError as exc:
                _log_step("appel_ia", call_started, summary_id, False)
                raise AiUnavailableError() from exc

            validation_started = time.perf_counter()
            try:
                payload = response.json()
                raw = payload["candidates"][0]["content"]["parts"][0]["text"]
                parsed = model.model_validate(json.loads(raw))
            except (TypeError, ValueError, KeyError, IndexError, ValidationError) as exc:
                _log_step("validation", validation_started, summary_id, False)
                if validation_retries >= 1:
                    _log_step("appel_ia", call_started, summary_id, False)
                    raise InvalidAiResponseError() from exc
                validation_retries += 1
                continue

            _log_step("validation", validation_started, summary_id)
            _log_step("appel_ia", call_started, summary_id)
            return parsed.model_dump()

        _log_step("appel_ia", call_started, summary_id, False)
        if validation_retries:
            raise InvalidAiResponseError()
        raise AiUnavailableError()

    async def generate_summary(
        self,
        text: str,
        source_name: str,
        summary_id: str | None = None,
    ) -> dict:
        return await self._generate_json(
            prompt_path=PROMPT_PATH,
            user_text=f"Nom du fichier source: {source_name}\n\nContenu du cours:\n{text}",
            schema=FICHE_SCHEMA,
            model=Fiche,
            summary_id=summary_id,
        )

    async def generate_quiz(self, fiche: dict, summary_id: str | None = None) -> dict:
        return await self._generate_json(
            prompt_path=QUIZ_PROMPT_PATH,
            user_text="Fiche de révision (JSON):\n" + json.dumps(fiche, ensure_ascii=False),
            schema=QUIZ_SCHEMA,
            model=QuizContent,
            summary_id=summary_id,
        )
