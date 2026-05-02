"""
Sandbox Executor
Secure code execution environment with resource limits and isolation.
"""

import subprocess
import tempfile
import os
import sys
import time
import platform
import shlex
from typing import Optional


class SandboxResult:
    """Result of a sandbox execution."""

    def __init__(self, stdout: str, stderr: str, exit_code: int,
                 execution_time: float, memory_usage_mb: float = 0):
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code
        self.execution_time = execution_time
        self.memory_usage_mb = memory_usage_mb

    @property
    def success(self) -> bool:
        return self.exit_code == 0

    def to_dict(self) -> dict:
        return {
            "stdout": self.stdout,
            "stderr": self.stderr,
            "exit_code": self.exit_code,
            "execution_time": self.execution_time,
            "memory_usage_mb": self.memory_usage_mb,
        }


class SandboxExecutor:
    """Execute code in an isolated sandbox environment."""

    LANGUAGE_CONFIG = {
        "python": {
            "extensions": [".py"],
            "command": [sys.executable, "-"],
            "check_cmd": [sys.executable, "--version"],
        },
        "javascript": {
            "extensions": [".js"],
            "command": ["node", "-"],
            "check_cmd": ["node", "--version"],
        },
        "ruby": {
            "extensions": [".rb"],
            "command": ["ruby", "-"],
            "check_cmd": ["ruby", "--version"],
        },
        "shell": {
            "extensions": [".sh"],
            "command": ["bash", "-s"],
            "check_cmd": ["bash", "--version"],
        },
    }

    def __init__(self, config: dict):
        self.config = config.get("sandbox", {})
        self.enabled = self.config.get("enabled", True)
        self.default_timeout = self.config.get("timeout", 30)
        self.max_memory_mb = self.config.get("max_memory_mb", 512)
        self.allowed_languages = self.config.get("allowed_languages",
                                                  ["python", "javascript", "ruby", "shell"])
        self._available_runtimes = self._detect_runtimes()

    def _detect_runtimes(self) -> dict:
        """Detect available language runtimes on the system."""
        available = {}
        for lang, cfg in self.LANGUAGE_CONFIG.items():
            try:
                result = subprocess.run(
                    cfg["check_cmd"], capture_output=True, timeout=5,
                    creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
                )
                available[lang] = result.returncode == 0
            except (FileNotFoundError, subprocess.TimeoutExpired):
                available[lang] = False
        return available

    def get_available_languages(self) -> list:
        """Get list of available language runtimes."""
        return [lang for lang, available in self._available_runtimes.items() if available]

    def execute(self, code: str, language: str = "python",
                timeout: int = None, args: str = "") -> SandboxResult:
        """Execute code in the sandbox."""
        if not self.enabled:
            return SandboxResult("", "Sandbox is disabled.", 1, 0)

        if language not in self.LANGUAGE_CONFIG:
            available = ", ".join(self.LANGUAGE_CONFIG.keys())
            return SandboxResult("", f"Unsupported language: {language}. Available: {available}", 1, 0)

        if not self._available_runtimes.get(language, False):
            return SandboxResult("", f"Runtime for '{language}' is not installed.", 1, 0)

        timeout = timeout or self.default_timeout
        lang_config = self.LANGUAGE_CONFIG[language]
        cmd = lang_config["command"][:]

        # Add script arguments if provided
        if args:
            cmd.extend(shlex.split(args))

        start_time = time.time()
        try:
            # Use subprocess with resource limits
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                # Resource limits
                preexec_fn=self._set_resource_limits if platform.system() != "Windows" else None,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0,
            )

            try:
                stdout, stderr = process.communicate(input=code, timeout=timeout)
                execution_time = time.time() - start_time
                return SandboxResult(
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=process.returncode,
                    execution_time=execution_time,
                )
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                execution_time = time.time() - start_time
                return SandboxResult(
                    stdout="",
                    stderr=f"Execution timed out after {timeout} seconds.",
                    exit_code=124,
                    execution_time=execution_time,
                )

        except Exception as e:
            execution_time = time.time() - start_time
            return SandboxResult(
                stdout="",
                stderr=f"Sandbox execution error: {e}",
                exit_code=1,
                execution_time=execution_time,
            )

    def execute_file(self, filepath: str, language: str = None,
                     timeout: int = None, args: str = "") -> SandboxResult:
        """Execute a file in the sandbox."""
        if not os.path.exists(filepath):
            return SandboxResult("", f"File not found: {filepath}", 1, 0)

        # Detect language from extension if not specified
        if not language:
            ext = os.path.splitext(filepath)[1].lower()
            for lang, cfg in self.LANGUAGE_CONFIG.items():
                if ext in cfg["extensions"]:
                    language = lang
                    break
            if not language:
                return SandboxResult("", f"Cannot determine language for file: {filepath}", 1, 0)

        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            code = f.read()

        return self.execute(code, language=language, timeout=timeout, args=args)

    def validate_code(self, code: str, language: str) -> list:
        """Basic code validation before execution. Returns list of warnings."""
        warnings = []

        # Check for potentially dangerous patterns
        dangerous_patterns = {
            "python": [
                ("os.system", "Use of os.system() - consider safer alternatives"),
                ("subprocess.call", "Direct subprocess.call() - consider sandbox restrictions"),
                ("eval(", "Use of eval() - potential security risk"),
                ("exec(", "Use of exec() - potential security risk"),
                ("__import__('os')", "Dynamic os import - potential security risk"),
            ],
            "javascript": [
                ("require('child_process')", "Child process access - potential security risk"),
                ("process.exit(", "Force exit - may bypass sandbox"),
            ],
        }

        for pattern, warning in dangerous_patterns.get(language, []):
            if pattern in code:
                warnings.append(warning)

        # Check code size
        if len(code) > 100000:
            warnings.append(f"Code is very large ({len(code)} chars). Consider splitting into smaller files.")

        return warnings

    def _set_resource_limits(self) -> None:
        """Set resource limits for the child process (Unix only)."""
        try:
            import resource
            # Limit memory
            max_memory = self.max_memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (max_memory, max_memory))
            # Limit CPU time
            resource.setrlimit(resource.RLIMIT_CPU, (self.default_timeout, self.default_timeout + 5))
        except (ImportError, ValueError):
            pass  # Resource limits not available on this system
