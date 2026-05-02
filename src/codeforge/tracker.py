"""
Token Usage Tracker
Tracks LLM API token consumption and estimates costs.
"""

import json
import os
import time
from datetime import datetime, timedelta


# Approximate pricing per 1K tokens (USD) - update as needed
PRICING = {
    "OpenAIBackend": {
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
        "gpt-4o": {"input": 0.005, "output": 0.015},
        "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        "default": {"input": 0.01, "output": 0.03},
    },
    "AnthropicBackend": {
        "claude-opus-4-20250514": {"input": 0.015, "output": 0.075},
        "claude-sonnet-4-20250514": {"input": 0.003, "output": 0.015},
        "claude-3-5-sonnet-20241022": {"input": 0.003, "output": 0.015},
        "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
        "default": {"input": 0.003, "output": 0.015},
    },
    "OllamaBackend": {
        "default": {"input": 0.0, "output": 0.0},  # Free for local models
    },
}


class TokenTracker:
    """Tracks token usage across LLM API calls."""

    def __init__(self, data_dir: str = None):
        if data_dir:
            self._data_dir = data_dir
        else:
            self._data_dir = os.path.join(os.path.expanduser("~"), ".codeforge")
        self._history_file = os.path.join(self._data_dir, "usage_history.json")
        self._history = self._load_history()

    def record(self, backend: str, model: str,
               input_tokens: int, output_tokens: int) -> None:
        """Record a single API usage event."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "backend": backend,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost_usd": self._estimate_cost(backend, model, input_tokens, output_tokens),
        }
        self._history.append(entry)
        self._save_history()

    def get_stats(self, period: str = "all") -> dict:
        """Get aggregated usage statistics for a time period."""
        filtered = self._filter_by_period(self._history, period)

        if not filtered:
            return {
                "period": period,
                "total_requests": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "estimated_cost": 0.0,
                "avg_tokens_per_request": 0,
            }

        total_input = sum(e["input_tokens"] for e in filtered)
        total_output = sum(e["output_tokens"] for e in filtered)
        total_cost = sum(e["estimated_cost_usd"] for e in filtered)

        return {
            "period": period,
            "total_requests": len(filtered),
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "estimated_cost": total_cost,
            "avg_tokens_per_request": (total_input + total_output) / len(filtered),
        }

    def get_model_breakdown(self, period: str = "all") -> dict:
        """Get usage breakdown by model."""
        filtered = self._filter_by_period(self._history, period)
        breakdown = {}
        for entry in filtered:
            model = entry["model"]
            if model not in breakdown:
                breakdown[model] = {
                    "requests": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost": 0.0,
                }
            breakdown[model]["requests"] += 1
            breakdown[model]["input_tokens"] += entry["input_tokens"]
            breakdown[model]["output_tokens"] += entry["output_tokens"]
            breakdown[model]["cost"] += entry["estimated_cost_usd"]
        return breakdown

    def check_budget(self, daily_budget_usd: float) -> dict:
        """Check if daily budget is within limits."""
        today_stats = self.get_stats("today")
        return {
            "spent_today": today_stats["estimated_cost"],
            "budget": daily_budget_usd,
            "remaining": max(0, daily_budget_usd - today_stats["estimated_cost"]),
            "percentage_used": min(100, (today_stats["estimated_cost"] / daily_budget_usd * 100)
                                   if daily_budget_usd > 0 else 0),
            "over_budget": today_stats["estimated_cost"] > daily_budget_usd,
        }

    def reset(self) -> None:
        """Reset all usage history."""
        self._history = []
        self._save_history()

    def _estimate_cost(self, backend: str, model: str,
                       input_tokens: int, output_tokens: int) -> float:
        """Estimate API cost based on backend and model."""
        backend_pricing = PRICING.get(backend, {})
        model_pricing = backend_pricing.get(model, backend_pricing.get("default", {"input": 0, "output": 0}))
        input_cost = (input_tokens / 1000) * model_pricing["input"]
        output_cost = (output_tokens / 1000) * model_pricing["output"]
        return input_cost + output_cost

    def _filter_by_period(self, history: list, period: str) -> list:
        """Filter history entries by time period."""
        if period == "all":
            return history

        now = datetime.now()
        if period == "today":
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "week":
            start = now - timedelta(days=7)
        elif period == "month":
            start = now - timedelta(days=30)
        else:
            return history

        filtered = []
        for entry in history:
            try:
                entry_time = datetime.fromisoformat(entry["timestamp"])
                if entry_time >= start:
                    filtered.append(entry)
            except (ValueError, KeyError):
                continue
        return filtered

    def _load_history(self) -> list:
        """Load usage history from file."""
        if not os.path.exists(self._history_file):
            return []
        try:
            with open(self._history_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []

    def _save_history(self) -> None:
        """Save usage history to file."""
        os.makedirs(self._data_dir, exist_ok=True)
        with open(self._history_file, "w", encoding="utf-8") as f:
            json.dump(self._history, f, indent=2, ensure_ascii=False)
