from __future__ import annotations

import json
import time
import threading
from typing import Callable, Optional

import requests


class OllamaError(RuntimeError):
    pass


class OllamaClient:
    def __init__(
        self,
        model: str,
        temperature: float = 0.35,
        max_tokens: int = 180,
        num_ctx: int = 3072,
        base_url: str = "http://127.0.0.1:11434",
    ):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.num_ctx = num_ctx
        self.base_url = base_url.rstrip("/")
        self._request_lock = threading.Lock()

    def is_available(self) -> bool:
        try:
            response = requests.get(
                f"{self.base_url}/api/tags",
                timeout=1.5,
            )
            return response.ok
        except requests.RequestException:
            return False

    def _payload(self, messages: list[dict], stream: bool, max_tokens: int | None = None) -> dict:
        return {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "options": {
                "temperature": self.temperature,
                "num_predict": max_tokens if max_tokens is not None else self.max_tokens,
                "num_ctx": self.num_ctx,
                "top_p": 0.82,
                "top_k": 20,
                "repeat_penalty": 1.04,
            },
            "keep_alive": "60m",
        }

    def warmup(self, system_prompt: str = '') -> None:
        # Retry/warmup must not overlap an answer on the same local model.
        if not self._request_lock.acquire(blocking=False):
            return
        try:
            self._warmup(system_prompt)
        finally:
            self._request_lock.release()

    def _warmup(self, system_prompt: str = '') -> None:
        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [
                        {
                            "role": "user",
                            "content": "Reply with only READY.",
                        }
                    ],
                    "stream": False,
                    "options": {
                        "temperature": 0.0,
                        "num_predict": 3,
                        "num_ctx": self.num_ctx,
                    },
                    "keep_alive": "60m",
                },
                timeout=120,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise OllamaError(
                f"Could not load Ollama model '{self.model}': {exc}"
            ) from exc

    def chat_stream(
        self,
        messages: list[dict],
        on_token: Callable[[str], None],
        *,
        on_first_token: Optional[Callable[[float], None]] = None,
        timeout: int = 120,
        should_cancel: Optional[Callable[[], bool]] = None,
        max_tokens: int | None = None,
    ) -> tuple[str, dict[str, float]]:
        queued_at = time.perf_counter()
        with self._request_lock:
            queue_seconds = time.perf_counter() - queued_at
            answer, metrics = self._chat_stream(messages, on_token, on_first_token=on_first_token,
                                                timeout=timeout, should_cancel=should_cancel,
                                                max_tokens=max_tokens)
            metrics['model_queue_seconds'] = queue_seconds
            return answer, metrics

    def _chat_stream(
        self, messages, on_token, *, on_first_token=None, timeout=120,
        should_cancel=None, max_tokens=None,
    ):
        started = time.perf_counter()
        first_token_at: Optional[float] = None
        if should_cancel and should_cancel():
            return "", {"first_token_seconds": 0.0, "generation_seconds": 0.0}

        try:
            with requests.post(
                f"{self.base_url}/api/chat",
                json=self._payload(messages, stream=True, max_tokens=max_tokens),
                stream=True,
                timeout=(5, timeout),
            ) as response:
                response.raise_for_status()
                collected: list[str] = []
                completion = None

                for raw in response.iter_lines(chunk_size=1):
                    if should_cancel and should_cancel():
                        return "", {"first_token_seconds": 0.0, "generation_seconds": 0.0}
                    if not raw:
                        continue

                    try:
                        item = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    if item.get("error"):
                        raise OllamaError(str(item["error"]))
                    message = item.get("message") or {}
                    token = message.get("content", "")

                    if token:
                        if first_token_at is None:
                            first_token_at = time.perf_counter()
                            if on_first_token is not None:
                                on_first_token(first_token_at - started)

                        collected.append(token)
                        on_token(token)

                    if item.get("done"):
                        completion = item
                        break

                finished = time.perf_counter()
                if should_cancel and should_cancel():
                    return "", {"first_token_seconds": 0.0, "generation_seconds": 0.0}
                if not collected:
                    raise OllamaError("Ollama returned an empty response.")
                if completion is None:
                    raise OllamaError('The answer stream stopped early. Please retry the question.')

                return (
                    "".join(collected).strip(),
                    {
                        "first_token_seconds": (
                            first_token_at - started
                            if first_token_at is not None
                            else finished - started
                        ),
                        "generation_seconds": finished - started,
                        "load_seconds": completion.get('load_duration', 0) / 1e9,
                        "prompt_seconds": completion.get('prompt_eval_duration', 0) / 1e9,
                        "decode_seconds": completion.get('eval_duration', 0) / 1e9,
                        "limited": completion.get('done_reason') == 'length',
                    },
                )

        except OllamaError:
            raise
        except requests.RequestException as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc
        except Exception as exc:
            raise OllamaError(f"Ollama response error: {exc}") from exc
