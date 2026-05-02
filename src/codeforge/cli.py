"""
CodeForge CLI Entry Point
Main command-line interface for the AI coding sandbox engine.
"""

import sys
import argparse
import os

# Add src to path for development
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from codeforge.__init__ import __version__
from codeforge.engine import CodeForgeEngine
from codeforge.config import ConfigManager
from codeforge.sandbox import SandboxExecutor
from codeforge.tracker import TokenTracker
from codeforge.llm import LLMBackendFactory


def create_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="codeforge",
        description="🔨 CodeForge - Lightweight AI Coding Sandbox Engine",
        epilog="Examples:\n"
               "  codeforge init                    # Initialize config\n"
               "  codeforge ask \"Write a hello world\" # Ask AI to generate code\n"
               "  codeforge run script.py           # Run code in sandbox\n"
               "  codeforge review src/             # AI code review\n"
               "  codeforge edit script.py \"fix bug\" # AI-assisted editing\n"
               "  codeforge cost                    # Show token usage stats\n"
               "  codeforge batch tasks.yaml        # Run batch tasks from YAML",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-v", "--version", action="version", version=f"CodeForge v{__version__}")
    parser.add_argument("--config", type=str, default=None, help="Path to custom config file")
    parser.add_argument("--backend", type=str, default=None, choices=["openai", "anthropic", "ollama"],
                        help="LLM backend to use (overrides config)")
    parser.add_argument("--model", type=str, default=None, help="Model name (overrides config)")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize CodeForge configuration")
    init_parser.add_argument("--force", action="store_true", help="Overwrite existing config")

    # ask command
    ask_parser = subparsers.add_parser("ask", help="Ask AI to generate code")
    ask_parser.add_argument("prompt", type=str, help="Natural language prompt for code generation")
    ask_parser.add_argument("--lang", type=str, default="python", help="Target programming language")
    ask_parser.add_argument("--output", "-o", type=str, default=None, help="Output file path")
    ask_parser.add_argument("--execute", "-x", action="store_true", help="Execute generated code in sandbox")
    ask_parser.add_argument("--context", "-c", type=str, default=None, help="Additional context file")

    # run command
    run_parser = subparsers.add_parser("run", help="Execute code in sandbox")
    run_parser.add_argument("file", type=str, help="File to execute")
    run_parser.add_argument("--timeout", "-t", type=int, default=30, help="Execution timeout in seconds")
    run_parser.add_argument("--args", type=str, default="", help="Command-line arguments for the script")

    # review command
    review_parser = subparsers.add_parser("review", help="AI-powered code review")
    review_parser.add_argument("path", type=str, help="File or directory to review")
    review_parser.add_argument("--severity", type=str, default="all",
                               choices=["all", "critical", "warning", "info"],
                               help="Minimum severity level")
    review_parser.add_argument("--format", type=str, default="text",
                               choices=["text", "json", "markdown"],
                               help="Output format")

    # edit command
    edit_parser = subparsers.add_parser("edit", help="AI-assisted code editing")
    edit_parser.add_argument("file", type=str, help="File to edit")
    edit_parser.add_argument("instruction", type=str, help="Editing instruction")
    edit_parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    edit_parser.add_argument("--backup", action="store_true", default=True, help="Create backup before editing")

    # cost command
    cost_parser = subparsers.add_parser("cost", help="Show token usage statistics")
    cost_parser.add_argument("--reset", action="store_true", help="Reset usage statistics")
    cost_parser.add_argument("--period", type=str, default="all",
                             choices=["today", "week", "month", "all"],
                             help="Time period for statistics")

    # batch command
    batch_parser = subparsers.add_parser("batch", help="Run batch tasks from YAML file")
    batch_parser.add_argument("file", type=str, help="YAML task file path")
    batch_parser.add_argument("--parallel", "-p", type=int, default=1, help="Max parallel tasks")
    batch_parser.add_argument("--dry-run", action="store_true", help="Preview tasks without executing")

    # config command
    config_parser = subparsers.add_parser("config", help="Manage configuration")
    config_parser.add_argument("action", type=str, nargs="?", default="show",
                               choices=["show", "set", "list-backends"],
                               help="Configuration action")
    config_parser.add_argument("key", type=str, nargs="?", default=None, help="Config key to set")
    config_parser.add_argument("value", type=str, nargs="?", default=None, help="Config value")

    return parser


def main() -> int:
    """Main entry point for CodeForge CLI."""
    parser = create_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    try:
        # Initialize config
        config_mgr = ConfigManager(config_path=args.config)
        config = config_mgr.load()

        # Apply CLI overrides
        if args.backend:
            config["llm"]["backend"] = args.backend
        if args.model:
            config["llm"]["model"] = args.model

        # Initialize components
        tracker = TokenTracker()
        llm_factory = LLMBackendFactory(config, tracker)
        sandbox = SandboxExecutor(config)
        engine = CodeForgeEngine(config, llm_factory, sandbox, tracker)

        # Route commands
        if args.command == "init":
            return cmd_init(config_mgr, args)
        elif args.command == "ask":
            return cmd_ask(engine, args)
        elif args.command == "run":
            return cmd_run(sandbox, args)
        elif args.command == "review":
            return cmd_review(engine, args)
        elif args.command == "edit":
            return cmd_edit(engine, args)
        elif args.command == "cost":
            return cmd_cost(tracker, args)
        elif args.command == "batch":
            return cmd_batch(engine, args)
        elif args.command == "config":
            return cmd_config(config_mgr, args)

    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user.")
        return 130
    except FileNotFoundError as e:
        print(f"❌ File not found: {e}")
        return 1
    except PermissionError:
        print("❌ Permission denied. Check file/directory permissions.")
        return 1
    except ValueError as e:
        print(f"❌ Invalid input: {e}")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return 1

    return 0


def cmd_init(config_mgr: ConfigManager, args) -> int:
    """Initialize CodeForge configuration."""
    if config_mgr.config_exists() and not args.force:
        print("⚠️  Configuration already exists. Use --force to overwrite.")
        return 1
    config_mgr.create_default()
    print("✅ CodeForge configuration initialized successfully!")
    print(f"📄 Config file: {config_mgr.config_path}")
    print("\n🚀 Next steps:")
    print("  1. Edit the config file to add your API key")
    print("  2. Run: codeforge ask \"Write a hello world\"")
    return 0


def cmd_ask(engine: CodeForgeEngine, args) -> int:
    """Handle the 'ask' command - AI code generation."""
    context = None
    if args.context:
        with open(args.context, "r", encoding="utf-8") as f:
            context = f.read()

    result = engine.generate_code(
        prompt=args.prompt,
        language=args.lang,
        context=context,
    )

    print(result["code"])

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(result["code"])
        print(f"\n💾 Code saved to: {args.output}")

    if args.execute:
        print("\n🏃 Executing in sandbox...")
        exec_result = engine.execute_code(result["code"], language=args.lang, timeout=30)
        print(exec_result["stdout"])
        if exec_result["stderr"]:
            print(f"⚠️  Stderr: {exec_result['stderr']}")
        print(f"📊 Exit code: {exec_result['exit_code']}")

    return 0


def cmd_run(sandbox: SandboxExecutor, args) -> int:
    """Handle the 'run' command - sandbox execution."""
    with open(args.file, "r", encoding="utf-8") as f:
        code = f.read()

    ext = os.path.splitext(args.file)[1].lstrip(".")
    lang_map = {"py": "python", "js": "javascript", "ts": "typescript", "rb": "ruby", "sh": "shell"}
    language = lang_map.get(ext, ext)

    result = sandbox.execute(code, language=language, timeout=args.timeout, args=args.args)
    print(result["stdout"])
    if result["stderr"]:
        print(f"⚠️  Stderr: {result['stderr']}")
    print(f"📊 Exit code: {result['exit_code']}")
    print(f"⏱️  Execution time: {result['execution_time']:.2f}s")
    return result["exit_code"]


def cmd_review(engine: CodeForgeEngine, args) -> int:
    """Handle the 'review' command - AI code review."""
    path = args.path
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            code = f.read()
        result = engine.review_code(code, filename=os.path.basename(path), severity=args.severity)
    elif os.path.isdir(path):
        result = engine.review_directory(path, severity=args.severity)
    else:
        print(f"❌ Path not found: {path}")
        return 1

    if args.format == "json":
        import json
        print(json.dumps(result, indent=2, ensure_ascii=False))
    elif args.format == "markdown":
        _print_review_markdown(result)
    else:
        _print_review_text(result)
    return 0


def cmd_edit(engine: CodeForgeEngine, args) -> int:
    """Handle the 'edit' command - AI-assisted editing."""
    with open(args.file, "r", encoding="utf-8") as f:
        original_code = f.read()

    result = engine.edit_code(
        code=original_code,
        instruction=args.instruction,
        filename=os.path.basename(args.file),
        dry_run=args.dry_run,
    )

    if args.dry_run:
        print("🔍 Dry run - changes preview:")
        print(result.get("diff", result.get("modified_code", "")))
    else:
        if args.backup:
            backup_path = args.file + ".bak"
            with open(backup_path, "w", encoding="utf-8") as f:
                f.write(original_code)
            print(f"💾 Backup created: {backup_path}")

        with open(args.file, "w", encoding="utf-8") as f:
            f.write(result["modified_code"])
        print(f"✅ File updated: {args.file}")
        print(f"📝 Changes: {result.get('summary', 'N/A')}")
    return 0


def cmd_cost(tracker: TokenTracker, args) -> int:
    """Handle the 'cost' command - token usage statistics."""
    if args.reset:
        tracker.reset()
        print("✅ Usage statistics reset.")
        return 0

    stats = tracker.get_stats(period=args.period)
    print("📊 CodeForge Token Usage Statistics")
    print("=" * 45)
    print(f"  Period:        {stats['period']}")
    print(f"  Total Requests: {stats['total_requests']}")
    print(f"  Input Tokens:   {stats['input_tokens']:,}")
    print(f"  Output Tokens:  {stats['output_tokens']:,}")
    print(f"  Total Tokens:   {stats['total_tokens']:,}")
    print(f"  Est. Cost:      ${stats['estimated_cost']:.4f}")
    print(f"  Avg Tokens/Req: {stats['avg_tokens_per_request']:,.0f}")
    return 0


def cmd_batch(engine: CodeForgeEngine, args) -> int:
    """Handle the 'batch' command - YAML batch task execution."""
    import yaml
    with open(args.file, "r", encoding="utf-8") as f:
        tasks = yaml.safe_load(f)

    if not isinstance(tasks, list):
        tasks = [tasks]

    print(f"📋 Loaded {len(tasks)} task(s) from {args.file}")
    if args.dry_run:
        for i, task in enumerate(tasks, 1):
            print(f"  [{i}] {task.get('name', 'Unnamed')}: {task.get('prompt', 'N/A')[:60]}...")
        return 0

    results = engine.run_batch(tasks, max_parallel=args.parallel)
    print(f"\n✅ Batch completed: {results['succeeded']}/{results['total']} succeeded")
    if results['failed'] > 0:
        print(f"⚠️  {results['failed']} task(s) failed")
    return 0 if results['failed'] == 0 else 1


def cmd_config(config_mgr: ConfigManager, args) -> int:
    """Handle the 'config' command - configuration management."""
    if args.action == "show":
        config = config_mgr.load()
        import json
        # Mask sensitive values
        safe_config = _mask_sensitive(config)
        print(json.dumps(safe_config, indent=2, ensure_ascii=False))
    elif args.action == "set":
        if not args.key or not args.value:
            print("❌ Usage: codeforge config set <key> <value>")
            return 1
        config_mgr.set(args.key, args.value)
        print(f"✅ Set {args.key} successfully.")
    elif args.action == "list-backends":
        print("🤖 Available LLM Backends:")
        print("  • openai    - OpenAI GPT models (gpt-4, gpt-3.5-turbo, etc.)")
        print("  • anthropic - Anthropic Claude models (claude-3, etc.)")
        print("  • ollama    - Local Ollama models (llama3, codellama, etc.)")
    return 0


def _mask_sensitive(config: dict) -> dict:
    """Mask sensitive values in config for display."""
    import copy
    safe = copy.deepcopy(config)
    if "llm" in safe:
        for key in ("api_key", "token"):
            if key in safe["llm"] and safe["llm"][key]:
                val = safe["llm"][key]
                safe["llm"][key] = val[:6] + "..." + val[-4:] if len(val) > 10 else "***"
    return safe


def _print_review_text(result: dict) -> None:
    """Print review results in text format."""
    print("🔍 Code Review Results")
    print("=" * 45)
    for issue in result.get("issues", []):
        severity_icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(issue["severity"], "⚪")
        print(f"\n{severity_icon} [{issue['severity'].upper()}] {issue['title']}")
        print(f"   Location: {issue.get('location', 'N/A')}")
        print(f"   {issue['description']}")
        if issue.get("suggestion"):
            print(f"   💡 Suggestion: {issue['suggestion']}")
    score = result.get("score", "N/A")
    print(f"\n📊 Overall Score: {score}/100")


def _print_review_markdown(result: dict) -> None:
    """Print review results in markdown format."""
    print("# 🔍 Code Review Report\n")
    print(f"**Overall Score:** {result.get('score', 'N/A')}/100\n")
    print("## Issues\n")
    for issue in result.get("issues", []):
        print(f"### {issue['severity'].upper()}: {issue['title']}")
        print(f"- **Location:** `{issue.get('location', 'N/A')}`")
        print(f"- **Description:** {issue['description']}")
        if issue.get("suggestion"):
            print(f"- **Suggestion:** {issue['suggestion']}")
        print()


if __name__ == "__main__":
    sys.exit(main())
