"""
CodeForge Engine
Core orchestration engine that coordinates LLM, sandbox, and tracker components.
"""

import os
import json
import yaml
from typing import Optional


class CodeForgeEngine:
    """Main engine that orchestrates all CodeForge components."""

    def __init__(self, config: dict, llm_factory, sandbox, tracker):
        self.config = config
        self.llm_factory = llm_factory
        self.sandbox = sandbox
        self.tracker = tracker

    def generate_code(self, prompt: str, language: str = "python",
                      context: str = None) -> dict:
        """Generate code using AI based on a natural language prompt."""
        backend = self.llm_factory.get_backend()

        system_prompt = self._build_system_prompt("generate", language)
        messages = [{"role": "system", "content": system_prompt}]

        user_content = f"Generate {language} code for the following:\n\n{prompt}"
        if context:
            user_content += f"\n\nAdditional context:\n```\n{context}\n```"
        messages.append({"role": "user", "content": user_content})

        response = backend.chat(messages)
        code = backend._extract_code(response.content)

        return {
            "code": code,
            "language": language,
            "model": response.model,
            "tokens_used": response.total_tokens,
            "latency_ms": response.latency_ms,
        }

    def review_code(self, code: str, filename: str = "",
                    severity: str = "all") -> dict:
        """Review code using AI and return structured feedback."""
        backend = self.llm_factory.get_backend()

        system_prompt = self._build_system_prompt("review", severity=severity)
        messages = [{"role": "system", "content": system_prompt}]

        user_content = f"Review the following code"
        if filename:
            user_content += f" from file '{filename}'"
        user_content += f":\n\n```\n{code}\n```"

        messages.append({"role": "user", "content": user_content})

        response = backend.chat(messages)

        # Parse structured review from response
        issues = self._parse_review_response(response.content)

        # Also run sandbox validation
        ext = os.path.splitext(filename)[1].lstrip(".") if filename else ""
        lang_map = {"py": "python", "js": "javascript", "ts": "typescript", "rb": "ruby", "sh": "shell"}
        language = lang_map.get(ext, "python")
        sandbox_warnings = self.sandbox.validate_code(code, language)

        for warning in sandbox_warnings:
            issues.append({
                "severity": "warning",
                "title": "Sandbox Validation Warning",
                "description": warning,
                "location": filename or "unknown",
                "suggestion": None,
            })

        # Filter by severity
        if severity != "all":
            severity_levels = {"critical": 3, "warning": 2, "info": 1}
            min_level = severity_levels.get(severity, 0)
            filtered = []
            for issue in issues:
                issue_level = severity_levels.get(issue.get("severity", "info"), 0)
                if issue_level >= min_level:
                    filtered.append(issue)
            issues = filtered

        # Calculate score
        critical_count = sum(1 for i in issues if i["severity"] == "critical")
        warning_count = sum(1 for i in issues if i["severity"] == "warning")
        score = max(0, 100 - (critical_count * 20) - (warning_count * 5))

        return {
            "issues": issues,
            "score": score,
            "model": response.model,
            "tokens_used": response.total_tokens,
        }

    def review_directory(self, path: str, severity: str = "all") -> dict:
        """Review all code files in a directory."""
        all_issues = []
        file_count = 0

        ignore_patterns = self.config.get("review", {}).get(
            "ignore_patterns",
            ["*.min.js", "*.min.css", "node_modules/*", ".git/*", "__pycache__/*"]
        )

        for root, dirs, files in os.walk(path):
            # Skip ignored directories
            dirs[:] = [d for d in dirs if not any(
                self._match_pattern(d, p) for p in ignore_patterns
            )]

            for filename in files:
                filepath = os.path.join(root, filename)
                # Skip ignored files
                if any(self._match_pattern(filename, p) for p in ignore_patterns):
                    continue

                # Only review text files
                if not self._is_text_file(filepath):
                    continue

                try:
                    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                        code = f.read()

                    # Skip empty or very small files
                    if len(code.strip()) < 10:
                        continue

                    result = self.review_code(code, filename=filepath, severity=severity)
                    all_issues.extend(result["issues"])
                    file_count += 1
                except (IOError, OSError):
                    continue

        critical_count = sum(1 for i in all_issues if i["severity"] == "critical")
        warning_count = sum(1 for i in all_issues if i["severity"] == "warning")
        score = max(0, 100 - (critical_count * 20) - (warning_count * 5)) if all_issues else 100

        return {
            "issues": all_issues,
            "score": score,
            "files_reviewed": file_count,
        }

    def edit_code(self, code: str, instruction: str, filename: str = "",
                  dry_run: bool = False) -> dict:
        """Edit code using AI based on natural language instruction."""
        backend = self.llm_factory.get_backend()

        system_prompt = self._build_system_prompt("edit")
        messages = [{"role": "system", "content": system_prompt}]

        user_content = f"File: {filename}\n\nOriginal code:\n```\n{code}\n```\n\n"
        user_content += f"Instruction: {instruction}"

        if dry_run:
            user_content += "\n\nProvide a diff-style preview of the changes."

        messages.append({"role": "user", "content": user_content})

        response = backend.chat(messages)
        modified_code = backend._extract_code(response.content)

        # Generate a simple summary
        summary = self._generate_edit_summary(code, modified_code)

        return {
            "modified_code": modified_code,
            "summary": summary,
            "model": response.model,
            "tokens_used": response.total_tokens,
            "dry_run": dry_run,
        }

    def execute_code(self, code: str, language: str = "python",
                     timeout: int = 30) -> dict:
        """Execute code in the sandbox."""
        result = self.sandbox.execute(code, language=language, timeout=timeout)
        return result.to_dict()

    def run_batch(self, tasks: list, max_parallel: int = 1) -> dict:
        """Run a batch of tasks from YAML configuration."""
        succeeded = 0
        failed = 0
        results = []

        for task in tasks:
            task_type = task.get("type", "generate")
            try:
                if task_type == "generate":
                    result = self.generate_code(
                        prompt=task["prompt"],
                        language=task.get("language", "python"),
                    )
                    output_file = task.get("output")
                    if output_file:
                        os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
                        with open(output_file, "w", encoding="utf-8") as f:
                            f.write(result["code"])
                    succeeded += 1

                elif task_type == "review":
                    with open(task["path"], "r", encoding="utf-8") as f:
                        code = f.read()
                    result = self.review_code(code, filename=task["path"])
                    succeeded += 1

                elif task_type == "edit":
                    with open(task["path"], "r", encoding="utf-8") as f:
                        code = f.read()
                    result = self.edit_code(
                        code=code,
                        instruction=task["instruction"],
                        filename=task["path"],
                    )
                    if not task.get("dry_run", False):
                        with open(task["path"], "w", encoding="utf-8") as f:
                            f.write(result["modified_code"])
                    succeeded += 1

                elif task_type == "execute":
                    with open(task["path"], "r", encoding="utf-8") as f:
                        code = f.read()
                    result = self.execute_code(
                        code,
                        language=task.get("language", "python"),
                        timeout=task.get("timeout", 30),
                    )
                    if result["exit_code"] != 0:
                        failed += 1
                        continue
                    succeeded += 1

                results.append({"task": task.get("name", "Unnamed"), "status": "success"})

            except Exception as e:
                failed += 1
                results.append({"task": task.get("name", "Unnamed"), "status": "failed", "error": str(e)})

        return {"total": len(tasks), "succeeded": succeeded, "failed": failed, "results": results}

    def _build_system_prompt(self, mode: str, **kwargs) -> str:
        """Build system prompt for different modes."""
        prompts = {
            "generate": (
                "You are an expert programmer. Generate clean, well-documented, production-ready code. "
                "Follow best practices for the specified language. Include error handling and comments. "
                "Output ONLY the code without explanations, wrapped in a markdown code block."
            ),
            "review": (
                "You are a senior code reviewer. Analyze the code for bugs, security vulnerabilities, "
                "performance issues, and style problems. Respond in JSON format with this structure:\n"
                "[\n"
                "  {\"severity\": \"critical|warning|info\", \"title\": \"Issue title\", "
                "\"description\": \"Detailed description\", \"location\": \"file:line\", "
                "\"suggestion\": \"How to fix\"}\n"
                "]\n"
                "Focus on actionable, specific feedback. Severity levels:\n"
                "- critical: Security vulnerabilities, data loss risks, crashes\n"
                "- warning: Performance issues, bad practices, potential bugs\n"
                "- info: Style suggestions, minor improvements"
            ),
            "edit": (
                "You are an expert programmer performing code edits. Apply the requested changes "
                "precisely while maintaining the existing code style and structure. Output the "
                "complete modified code in a markdown code block. Do not add unnecessary changes."
            ),
        }
        base = prompts.get(mode, prompts["generate"])

        if mode == "generate" and "language" in kwargs:
            base += f"\n\nTarget language: {kwargs['language']}"
        if mode == "review" and "severity" in kwargs:
            base += f"\n\nMinimum severity to report: {kwargs['severity']}"

        return base

    def _parse_review_response(self, content: str) -> list:
        """Parse AI review response into structured issues."""
        issues = []

        # Try to parse as JSON first
        try:
            # Extract JSON from markdown code blocks or raw content
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, dict):
                            issues.append({
                                "severity": item.get("severity", "info"),
                                "title": item.get("title", "Unknown issue"),
                                "description": item.get("description", ""),
                                "location": item.get("location", "N/A"),
                                "suggestion": item.get("suggestion"),
                            })
                    return issues
        except (json.JSONDecodeError, AttributeError):
            pass

        # Fallback: parse as plain text
        lines = content.strip().split("\n")
        current_issue = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            matched = False
            # Detect severity markers
            for severity in ["critical", "warning", "info"]:
                if line.lower().startswith(f"[{severity}]") or line.lower().startswith(f"- **{severity}"):
                    if current_issue:
                        issues.append(current_issue)
                    title = line.split("]", 1)[-1].strip().lstrip("*").strip()
                    current_issue = {
                        "severity": severity,
                        "title": title,
                        "description": "",
                        "location": "N/A",
                        "suggestion": None,
                    }
                    matched = True
                    break
            if not matched and current_issue:
                if "suggestion:" in line.lower() or "fix:" in line.lower():
                    current_issue["suggestion"] = line.split(":", 1)[-1].strip()
                else:
                    current_issue["description"] += line + "\n"

        if current_issue:
            issues.append(current_issue)

        return issues

    def _generate_edit_summary(self, original: str, modified: str) -> str:
        """Generate a brief summary of code changes."""
        orig_lines = set(original.splitlines())
        mod_lines = set(modified.splitlines())
        added = len(mod_lines - orig_lines)
        removed = len(orig_lines - mod_lines)
        return f"+{added} lines added, -{removed} lines removed"

    @staticmethod
    def _match_pattern(name: str, pattern: str) -> bool:
        """Simple glob-style pattern matching."""
        import fnmatch
        return fnmatch.fnmatch(name, pattern)

    @staticmethod
    def _is_text_file(filepath: str) -> bool:
        """Check if a file is likely a text file."""
        text_extensions = {
            ".py", ".js", ".ts", ".jsx", ".tsx", ".rb", ".go", ".rs", ".java",
            ".c", ".cpp", ".h", ".hpp", ".cs", ".php", ".swift", ".kt", ".scala",
            ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
            ".html", ".htm", ".css", ".scss", ".less", ".sass",
            ".json", ".yaml", ".yml", ".toml", ".xml", ".ini", ".cfg", ".conf",
            ".md", ".txt", ".rst", ".tex",
            ".sql", ".graphql",
            ".dockerfile", ".makefile",
        }
        ext = os.path.splitext(filepath)[1].lower()
        return ext in text_extensions
