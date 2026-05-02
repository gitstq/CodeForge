"""
LLM Backend Abstraction Layer
Unified interface for multiple LLM providers (OpenAI, Anthropic, Ollama).
Uses only Python standard library - urllib for HTTP requests.
"""

import json
import urllib.request
import urllib.error
import os
import time
import hashlib
import threading


class LLMResponse:
    """Represents a response from an LLM backend."""

    def __init__(self, content: str, model: str, input_tokens: int, output_tokens: int,
                 latency_ms: float, raw: dict = None):
        self.content = content
        self.model = model
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.latency_ms = latency_ms
        self.raw = raw or {}

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def __repr__(self) -> str:
        return (f"LLMResponse(model={self.model!r}, tokens={self.total_tokens}, "
                f"latency={self.latency_ms:.0f}ms)")


class BaseLLMBackend:
    """Abstract base class for LLM backends."""

    def __init__(self, config: dict, tracker=None):
        self.config = config
        self.tracker = tracker
        self._request_lock = threading.Lock()

    def chat(self, messages: list, **kwargs) -> LLMResponse:
        """Send a chat completion request. Override in subclasses."""
        raise NotImplementedError

    def _make_request(self, url: str, data: dict, headers: dict, timeout: int = 60) -> dict:
        """Make an HTTP POST request using urllib."""
        payload = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        start_time = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                latency = (time.time() - start_time) * 1000
                return {"data": body, "latency_ms": latency, "error": None}
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            try:
                error_detail = json.loads(body)
            except json.JSONDecodeError:
                error_detail = {"message": body}
            return {"data": None, "latency_ms": 0, "error": f"HTTP {e.code}: {error_detail}"}
        except urllib.error.URLError as e:
            return {"data": None, "latency_ms": 0, "error": f"Connection error: {e.reason}"}
        except Exception as e:
            return {"data": None, "latency_ms": 0, "error": str(e)}

    def _track_usage(self, response: LLMResponse) -> None:
        """Track token usage if tracker is available."""
        if self.tracker:
            self.tracker.record(
                backend=self.__class__.__name__,
                model=response.model,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
            )

    def _extract_code(self, content: str) -> str:
        """Extract code blocks from LLM response."""
        # Try to extract from markdown code blocks
        import re
        patterns = [
            r"```[\w]*\n(.*?)```",  # ```lang\ncode\n```
            r"```\s*(.*?)\s*```",   # ``` code ```
        ]
        for pattern in patterns:
            matches = re.findall(pattern, content, re.DOTALL)
            if matches:
                # Return the longest code block
                return max(matches, key=len).strip()
        return content.strip()


class OpenAIBackend(BaseLLMBackend):
    """OpenAI GPT API backend."""

    API_URL = "https://api.openai.com/v1/chat/completions"

    def chat(self, messages: list, **kwargs) -> LLMResponse:
        model = kwargs.get("model", self.config.get("model", "gpt-4"))
        temperature = kwargs.get("temperature", self.config.get("temperature", 0.7))
        max_tokens = kwargs.get("max_tokens", self.config.get("max_tokens", 4096))

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.get('api_key', '')}",
        }

        data = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        result = self._make_request(self.API_URL, data, headers, self.config.get("timeout", 60))

        if result["error"]:
            raise RuntimeError(f"OpenAI API error: {result['error']}")

        body = result["data"]
        choice = body["choices"][0]
        usage = body.get("usage", {})

        response = LLMResponse(
            content=choice["message"]["content"],
            model=body.get("model", model),
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            latency_ms=result["latency_ms"],
            raw=body,
        )
        self._track_usage(response)
        return response


class AnthropicBackend(BaseLLMBackend):
    """Anthropic Claude API backend."""

    API_URL = "https://api.anthropic.com/v1/messages"

    def chat(self, messages: list, **kwargs) -> LLMResponse:
        model = kwargs.get("model", self.config.get("model", "claude-sonnet-4-20250514"))
        temperature = kwargs.get("temperature", self.config.get("temperature", 0.7))
        max_tokens = kwargs.get("max_tokens", self.config.get("max_tokens", 4096))

        api_key = self.config.get("api_key", "")
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "anthropic-dangerous-direct-browser-access": "true",
        }

        # Anthropic uses a different message format
        system_msg = ""
        anthropic_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                anthropic_messages.append(msg)

        data = {
            "model": model,
            "messages": anthropic_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if system_msg:
            data["system"] = system_msg

        result = self._make_request(self.API_URL, data, headers, self.config.get("timeout", 60))

        if result["error"]:
            raise RuntimeError(f"Anthropic API error: {result['error']}")

        body = result["data"]
        usage = body.get("usage", {})

        # Extract text from content blocks
        content_text = ""
        for block in body.get("content", []):
            if block.get("type") == "text":
                content_text += block.get("text", "")

        response = LLMResponse(
            content=content_text,
            model=body.get("model", model),
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            latency_ms=result["latency_ms"],
            raw=body,
        )
        self._track_usage(response)
        return response


class OllamaBackend(BaseLLMBackend):
    """Ollama local model backend."""

    API_URL = "http://localhost:11434/api/chat"

    def chat(self, messages: list, **kwargs) -> LLMResponse:
        model = kwargs.get("model", self.config.get("model", "llama3"))
        base_url = self.config.get("base_url", self.API_URL)

        headers = {"Content-Type": "application/json"}

        data = {
            "model": model,
            "messages": messages,
            "stream": False,
        }

        result = self._make_request(base_url, data, headers, self.config.get("timeout", 120))

        if result["error"]:
            raise RuntimeError(f"Ollama API error: {result['error']}")

        body = result["data"]

        response = LLMResponse(
            content=body.get("message", {}).get("content", ""),
            model=body.get("model", model),
            input_tokens=body.get("prompt_eval_count", 0),
            output_tokens=body.get("eval_count", 0),
            latency_ms=result["latency_ms"],
            raw=body,
        )
        self._track_usage(response)
        return response


class LLMBackendFactory:
    """Factory for creating LLM backend instances."""

    BACKENDS = {
        "openai": OpenAIBackend,
        "anthropic": AnthropicBackend,
        "ollama": OllamaBackend,
    }

    def __init__(self, config: dict, tracker=None):
        self.config = config
        self.tracker = tracker
        self._instances = {}

    def get_backend(self, name: str = None) -> BaseLLMBackend:
        """Get or create a backend instance."""
        name = name or self.config.get("llm", {}).get("backend", "openai")
        if name not in self.BACKENDS:
            available = ", ".join(self.BACKENDS.keys())
            raise ValueError(f"Unknown backend '{name}'. Available: {available}")

        if name not in self._instances:
            backend_config = self.config.get("llm", {})
            self._instances[name] = self.BACKENDS[name](backend_config, self.tracker)

        return self._instances[name]

    def list_backends(self) -> list:
        """List all available backend names."""
        return list(self.BACKENDS.keys())
