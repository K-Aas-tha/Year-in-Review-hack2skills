"""Thin wrapper around the Gemini API that always returns parsed JSON.

The app never fakes AI output: if the call fails, the error is shown to the user.
"""
from __future__ import annotations

import json
import re
import time
from typing import Callable, Optional

DEFAULT_MODELS = ("gemini-flash-latest", "gemini-2.5-flash", "gemini-2.0-flash")

GenerateFn = Callable[[str, str, float], str]  # (system, prompt, temperature) -> raw text


class LLMError(RuntimeError):
    """Raised when the model cannot be reached or returns unusable output."""


def parse_json(raw: str) -> dict:
    """Parse model output as a JSON object, tolerating ```json fences."""
    text = (raw or "").strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise LLMError("The AI returned text that is not JSON.")
        try:
            data = json.loads(text[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError("The AI returned malformed JSON.") from exc
    if not isinstance(data, dict):
        raise LLMError("The AI returned JSON that is not an object.")
    return data


class LLM:
    """Calls Gemini (or an injected generate function, used by the tests)."""

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None,
                 generate: Optional[GenerateFn] = None) -> None:
        if generate is not None:
            self._generate = generate
            self.model = "injected"
            return
        if not api_key:
            raise LLMError("No Gemini API key configured.")
        from google import genai  # imported lazily so tests run without the SDK
        self._client = genai.Client(api_key=api_key)
        self._models = [model] if model else list(DEFAULT_MODELS)
        self.model = self._models[0]
        self._generate = self._gemini_generate

    def _gemini_generate(self, system: str, prompt: str, temperature: float) -> str:
        from google.genai import types
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
        )
        last_error: Optional[Exception] = None
        for model in list(self._models):
            for attempt in range(3):
                try:
                    response = self._client.models.generate_content(model=model, contents=prompt, config=config)
                    self.model = model
                    return response.text or ""
                except Exception as exc:  # SDK raises several error types
                    last_error = exc
                    msg = str(exc)
                    if "404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower():
                        break  # try the next model name
                    if any(code in msg for code in ("429", "503", "500", "UNAVAILABLE", "RESOURCE_EXHAUSTED")):
                        time.sleep(2 * (attempt + 1))
                        continue
                    raise LLMError(f"Gemini call failed: {msg[:300]}") from exc
        raise LLMError(f"Gemini call failed: {str(last_error)[:300]}")

    def json(self, system: str, prompt: str, temperature: float = 0.3) -> dict:
        raw = self._generate(system, prompt, temperature)
        try:
            return parse_json(raw)
        except LLMError:
            # one repair attempt
            raw = self._generate(system, prompt + "\n\nReturn ONLY one valid JSON object.", 0.0)
            return parse_json(raw)
