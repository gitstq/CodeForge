"""Unit tests for CodeForge."""

import unittest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from codeforge.config import ConfigManager, DEFAULT_CONFIG
from codeforge.tracker import TokenTracker, PRICING
from codeforge.sandbox import SandboxExecutor, SandboxResult
from codeforge.llm import LLMResponse, LLMBackendFactory


class TestConfigManager(unittest.TestCase):
    """Test configuration management."""

    def test_default_config_structure(self):
        """Verify default config has all required sections."""
        self.assertIn("llm", DEFAULT_CONFIG)
        self.assertIn("sandbox", DEFAULT_CONFIG)
        self.assertIn("review", DEFAULT_CONFIG)
        self.assertIn("output", DEFAULT_CONFIG)
        self.assertIn("cost", DEFAULT_CONFIG)

    def test_deep_merge(self):
        """Test deep merge of configurations."""
        base = {"a": 1, "b": {"c": 2, "d": 3}}
        override = {"b": {"c": 99, "e": 4}, "f": 5}
        result = ConfigManager._deep_merge(base, override)
        self.assertEqual(result["a"], 1)
        self.assertEqual(result["b"]["c"], 99)
        self.assertEqual(result["b"]["d"], 3)
        self.assertEqual(result["b"]["e"], 4)
        self.assertEqual(result["f"], 5)

    def test_get_nested_key(self):
        """Test getting nested config values."""
        mgr = ConfigManager()
        config = mgr.load()
        backend = mgr.get("llm.backend")
        self.assertEqual(backend, "openai")

    def test_get_missing_key_returns_default(self):
        """Test that missing keys return default value."""
        mgr = ConfigManager()
        value = mgr.get("nonexistent.key.path", default="fallback")
        self.assertEqual(value, "fallback")

    def test_validate_no_api_key(self):
        """Test validation warns about missing API key."""
        mgr = ConfigManager()
        warnings = mgr.validate()
        self.assertTrue(any("API key" in w for w in warnings))


class TestTokenTracker(unittest.TestCase):
    """Test token usage tracking."""

    def setUp(self):
        import tempfile
        self.temp_dir = tempfile.mkdtemp()
        self.tracker = TokenTracker(data_dir=self.temp_dir)

    def test_record_and_retrieve(self):
        """Test recording and retrieving usage."""
        self.tracker.record("OpenAIBackend", "gpt-4", 100, 50)
        stats = self.tracker.get_stats("all")
        self.assertEqual(stats["total_requests"], 1)
        self.assertEqual(stats["input_tokens"], 100)
        self.assertEqual(stats["output_tokens"], 50)

    def test_cost_estimation(self):
        """Test cost estimation accuracy."""
        self.tracker.record("OpenAIBackend", "gpt-4", 1000, 500)
        stats = self.tracker.get_stats("all")
        # gpt-4: $0.03/1K input, $0.06/1K output
        expected = (1000/1000 * 0.03) + (500/1000 * 0.06)
        self.assertAlmostEqual(stats["estimated_cost"], expected, places=4)

    def test_ollama_free(self):
        """Test that Ollama (local) has zero cost."""
        self.tracker.record("OllamaBackend", "llama3", 1000, 500)
        stats = self.tracker.get_stats("all")
        self.assertEqual(stats["estimated_cost"], 0.0)

    def test_reset(self):
        """Test resetting usage history."""
        self.tracker.record("OpenAIBackend", "gpt-4", 100, 50)
        self.tracker.reset()
        stats = self.tracker.get_stats("all")
        self.assertEqual(stats["total_requests"], 0)

    def test_budget_check(self):
        """Test budget checking."""
        self.tracker.record("OpenAIBackend", "gpt-4", 100000, 50000)
        budget = self.tracker.check_budget(0.01)
        self.assertTrue(budget["over_budget"])

    def test_model_breakdown(self):
        """Test per-model cost breakdown."""
        self.tracker.record("OpenAIBackend", "gpt-4", 100, 50)
        self.tracker.record("OpenAIBackend", "gpt-3.5-turbo", 200, 100)
        breakdown = self.tracker.get_model_breakdown()
        self.assertEqual(len(breakdown), 2)


class TestSandboxExecutor(unittest.TestCase):
    """Test sandbox execution."""

    def setUp(self):
        self.executor = SandboxExecutor({"sandbox": {"enabled": True, "timeout": 10}})

    def test_python_execution(self):
        """Test basic Python code execution."""
        result = self.executor.execute("print('hello')", language="python")
        self.assertTrue(result.success)
        self.assertIn("hello", result.stdout)

    def test_python_syntax_error(self):
        """Test Python syntax error handling."""
        result = self.executor.execute("print('unclosed", language="python")
        self.assertFalse(result.success)
        self.assertNotEqual(result.exit_code, 0)

    def test_timeout_handling(self):
        """Test execution timeout."""
        result = self.executor.execute(
            "import time; time.sleep(100)",
            language="python",
            timeout=1
        )
        self.assertEqual(result.exit_code, 124)

    def test_unsupported_language(self):
        """Test unsupported language error."""
        result = self.executor.execute("code", language="brainfuck")
        self.assertFalse(result.success)

    def test_validate_code_warnings(self):
        """Test code validation detects dangerous patterns."""
        warnings = self.executor.validate_code("eval(input())", "python")
        self.assertTrue(any("eval" in w for w in warnings))

    def test_result_to_dict(self):
        """Test SandboxResult serialization."""
        result = SandboxResult("out", "err", 0, 1.5, 10.0)
        d = result.to_dict()
        self.assertEqual(d["stdout"], "out")
        self.assertEqual(d["exit_code"], 0)
        self.assertAlmostEqual(d["execution_time"], 1.5)


class TestLLMResponse(unittest.TestCase):
    """Test LLM response object."""

    def test_total_tokens(self):
        """Test total token calculation."""
        resp = LLMResponse("content", "gpt-4", 100, 50, 1000.0)
        self.assertEqual(resp.total_tokens, 150)

    def test_repr(self):
        """Test string representation."""
        resp = LLMResponse("content", "gpt-4", 100, 50, 1000.0)
        self.assertIn("gpt-4", repr(resp))
        self.assertIn("150", repr(resp))


class TestLLMBackendFactory(unittest.TestCase):
    """Test LLM backend factory."""

    def test_list_backends(self):
        """Test listing available backends."""
        factory = LLMBackendFactory({"llm": {"backend": "openai"}})
        backends = factory.list_backends()
        self.assertIn("openai", backends)
        self.assertIn("anthropic", backends)
        self.assertIn("ollama", backends)

    def test_get_default_backend(self):
        """Test getting default backend."""
        factory = LLMBackendFactory({"llm": {"backend": "openai"}})
        backend = factory.get_backend()
        self.assertEqual(backend.__class__.__name__, "OpenAIBackend")

    def test_unknown_backend_raises(self):
        """Test that unknown backend raises ValueError."""
        factory = LLMBackendFactory({"llm": {"backend": "openai"}})
        with self.assertRaises(ValueError):
            factory.get_backend("nonexistent")


if __name__ == "__main__":
    unittest.main()
