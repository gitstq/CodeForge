"""
Configuration Manager
Handles loading, saving, and validating CodeForge configuration.
"""

import json
import os
import copy


DEFAULT_CONFIG = {
    "llm": {
        "backend": "openai",
        "model": "gpt-4",
        "api_key": "",
        "base_url": None,
        "temperature": 0.7,
        "max_tokens": 4096,
        "timeout": 60,
    },
    "sandbox": {
        "enabled": True,
        "timeout": 30,
        "max_memory_mb": 512,
        "allowed_languages": ["python", "javascript", "ruby", "shell"],
        "network_access": False,
    },
    "review": {
        "severity": "all",
        "max_file_size_kb": 500,
        "ignore_patterns": ["*.min.js", "*.min.css", "node_modules/*", ".git/*", "__pycache__/*"],
    },
    "output": {
        "theme": "auto",
        "verbose": False,
        "log_file": None,
    },
    "cost": {
        "budget_daily_usd": 10.0,
        "alert_threshold": 0.8,
    },
}


class ConfigManager:
    """Manages CodeForge configuration with validation and defaults."""

    def __init__(self, config_path: str = None):
        """Initialize with optional custom config path."""
        if config_path:
            self.config_path = config_path
        else:
            self.config_path = os.path.join(os.path.expanduser("~"), ".codeforge", "config.json")
        self._config_dir = os.path.dirname(self.config_path)
        self._config = None

    def load(self) -> dict:
        """Load configuration, merging with defaults for missing keys."""
        if self._config is not None:
            return self._config

        if not os.path.exists(self.config_path):
            return copy.deepcopy(DEFAULT_CONFIG)

        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                user_config = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"⚠️  Warning: Could not load config file: {e}. Using defaults.")
            return copy.deepcopy(DEFAULT_CONFIG)

        # Deep merge with defaults
        self._config = self._deep_merge(copy.deepcopy(DEFAULT_CONFIG), user_config)
        return self._config

    def save(self, config: dict = None) -> None:
        """Save configuration to file."""
        config = config or self._config or self.load()
        os.makedirs(self._config_dir, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

    def create_default(self) -> None:
        """Create default configuration file."""
        os.makedirs(self._config_dir, exist_ok=True)
        self.save(copy.deepcopy(DEFAULT_CONFIG))

    def config_exists(self) -> bool:
        """Check if configuration file exists."""
        return os.path.exists(self.config_path)

    def get(self, key_path: str, default=None):
        """Get a config value by dot-separated key path."""
        config = self.load()
        keys = key_path.split(".")
        value = config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value) -> None:
        """Set a config value by dot-separated key path."""
        config = self.load()
        keys = key_path.split(".")
        target = config
        for key in keys[:-1]:
            if key not in target:
                target[key] = {}
            target = target[key]
        target[keys[-1]] = value
        self._config = config
        self.save(config)

    def validate(self) -> list:
        """Validate configuration and return list of warnings."""
        warnings = []
        config = self.load()

        # Check API key
        backend = config.get("llm", {}).get("backend", "")
        api_key = config.get("llm", {}).get("api_key", "")
        if backend != "ollama" and not api_key:
            warnings.append(f"No API key configured for backend '{backend}'. Set llm.api_key.")

        # Check timeout values
        sandbox_timeout = config.get("sandbox", {}).get("timeout", 30)
        if sandbox_timeout > 300:
            warnings.append(f"Sandbox timeout ({sandbox_timeout}s) is very high. Consider reducing it.")

        # Check budget
        budget = config.get("cost", {}).get("budget_daily_usd", 10.0)
        if budget <= 0:
            warnings.append("Daily budget must be positive.")

        return warnings

    @staticmethod
    def _deep_merge(base: dict, override: dict) -> dict:
        """Deep merge two dictionaries. Override values take precedence."""
        result = copy.deepcopy(base)
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = ConfigManager._deep_merge(result[key], value)
            else:
                result[key] = copy.deepcopy(value)
        return result
