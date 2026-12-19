"""Thin wrapper around the Gemini API that always returns parsed JSON.

The app never fakes AI output: if the call fails, the error is shown to the user.
"""
from __future__ import annotations

import json
import re
import time
from typing import Callable, Optional

DEFAULT_MODELS = ("gemini-3.8-flash", "gemini-flash-latest", "gemini-2.5-flash")

REQUEST_TIMEOUT_MS = 60_000
MAX_ATTEMPTS_PER_MODEL = 2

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


def openai_compatible_generate(api_key: str, base_url: str, model: str) -> GenerateFn:
    """Generate function for any OpenAI-compatible /chat/completions endpoint (no extra dependency)."""
    import urllib.error
    import urllib.request

    url = base_url.rstrip("/") + "/chat/completions"

    def generate(system: str, prompt: str, temperature: float) -> str:
        body = json.dumps({
            "model": model, "temperature": temperature,
            "messages": [{"role": "system", "content": system + " Reply with one JSON object only."},
                         {"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        }).encode()
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_MS / 1000) as resp:
                data = json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:200]
            if exc.code == 400 and "response_format" in detail:  # provider without JSON mode: retry plain
                body2 = json.loads(body)
                body2.pop("response_format")
                req2 = urllib.request.Request(url, data=json.dumps(body2).encode(), method="POST",
                                              headers=dict(req.header_items()))
                with urllib.request.urlopen(req2, timeout=REQUEST_TIMEOUT_MS / 1000) as resp:
                    data = json.loads(resp.read().decode())
            else:
                raise LLMError(f"Backup AI call failed: HTTP {exc.code} {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise LLMError(f"Backup AI call failed: {exc}") from exc
        return data["choices"][0]["message"]["content"] or ""
    return generate


class FallbackLLM:
    """Tries each provider in order (e.g. Gemini, then an OpenAI-compatible backup)."""

    def __init__(self, providers: list) -> None:
        if not providers:
            raise LLMError("No AI provider configured.")
        self.providers = providers
        self.model = providers[0].model

    def json(self, system: str, prompt: str, temperature: float = 0.3) -> dict:
        errors = []
        for p in self.providers:
            try:
                result = p.json(system, prompt, temperature)
                self.model = p.model
                return result
            except Exception as exc:  # try the next provider
                errors.append(str(exc)[:160])
        raise LLMError(" | ".join(errors))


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
        from google.genai import types
        # fail fast on a hung request (ms) so we can move on to another model
        self._client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
        self._models = ([model] if model else []) + [m for m in DEFAULT_MODELS if m != model]
        self._discovered = False
        self.model = self._models[0]
        self._generate = self._gemini_generate

    def _discover_models(self) -> list[str]:
        """Ask the API which models exist and return the newest 'flash' text models first."""
        found: list[str] = []
        try:
            for m in self._client.models.list():
                name = (getattr(m, "name", "") or "").removeprefix("models/")
                actions = getattr(m, "supported_actions", None) or []
                if "flash" not in name or any(x in name for x in ("image", "tts", "audio", "live", "embed")):
                    continue
                if actions and "generateContent" not in actions:
                    continue
                found.append(name)
        except Exception:
            return []
        def version(n: str) -> tuple:
            nums = re.findall(r"\d+(?:\.\d+)?", n)
            return ("lite" not in n, float(nums[0]) if nums else 0.0, "preview" not in n and "exp" not in n)
        return sorted(set(found) - set(self._models), key=version, reverse=True)

    def _gemini_generate(self, system: str, prompt: str, temperature: float) -> str:
        from google.genai import types
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
        )
        last_error: Optional[Exception] = None
        i = 0
        while i < len(self._models):
            model = self._models[i]
            i += 1
            for attempt in range(MAX_ATTEMPTS_PER_MODEL):
                try:
                    response = self._client.models.generate_content(model=model, contents=prompt, config=config)
                    self.model = model
                    if self._models[0] != model:  # remember the working model
                        self._models.remove(model)
                        self._models.insert(0, model)
                        i = 0
                    return response.text or ""
                except Exception as exc:  # SDK raises several error types
                    last_error = exc
                    msg = str(exc)
                    if "404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower():
                        break  # try the next model name
                    if "timed out" in msg.lower() or "timeout" in msg.lower():
                        break  # too slow: try the next model instead of waiting again
                    if "504" in msg or "DEADLINE_EXCEEDED" in msg:
                        break  # server too slow on this model: move on to the next one
                    if any(code in msg for code in ("429", "503", "500", "UNAVAILABLE", "RESOURCE_EXHAUSTED")):
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    raise LLMError(f"Gemini call failed: {msg[:300]}") from exc
            # this model is missing or overloaded: move on, and when the list runs out, ask the API for more
            if i >= len(self._models) and not self._discovered:
                self._discovered = True
                self._models.extend(self._discover_models())
        raise LLMError(f"Gemini call failed: {str(last_error)[:300]}")

    def json(self, system: str, prompt: str, temperature: float = 0.3) -> dict:
        raw = self._generate(system, prompt, temperature)
        try:
            return parse_json(raw)
        except LLMError:
            # one repair attempt
            raw = self._generate(system, prompt + "\n\nReturn ONLY one valid JSON object.", 0.0)
            return parse_json(raw)
