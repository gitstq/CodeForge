# 🔨 CodeForge

<p align="center">
  <strong>Lightweight AI Coding Sandbox Engine</strong><br>
  Zero dependencies · Multi-LLM backend · Secure sandbox execution
</p>

<p align="center">
  <a href="#-项目介绍">简体中文</a> ·
  <a href="#-簡體中文繁體">繁體中文</a> ·
  <a href="#-introduction">English</a>
</p>

---

<a id="-项目介绍"></a>

## 🎉 项目介绍

**CodeForge** 是一款轻量级的 AI 编码沙箱引擎，专为开发者打造。它让你在终端中通过自然语言指令驱动 AI 完成代码生成、编辑、审查和执行，支持多种 LLM 后端（OpenAI / Anthropic / Ollama 本地模型）。

### 💡 灵感来源

灵感来源于 GitHub Trending 上的 AI Coding Agent 工具（如 jcode、Claude Code 等），我们致力于打造一个**更轻量、零外部依赖、开箱即用**的替代方案。

### ✨ 自研差异化亮点

- **🪶 零外部依赖** — 仅使用 Python 标准库，无需安装任何第三方包
- **🔒 安全沙箱** — 内置资源限制的代码执行环境，防止恶意代码
- **🤖 多 LLM 后端** — 统一抽象层，无缝切换 OpenAI / Anthropic / Ollama
- **📊 实时成本追踪** — 精确的 Token 消耗统计与费用估算
- **📋 YAML 批处理** — 通过 YAML 文件编排批量 AI 编码任务
- **🔍 智能代码审查** — 自动检测安全漏洞、性能问题和代码异味

---

<a id="-核心特性"></a>

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🤖 **AI 代码生成** | 通过自然语言描述生成高质量代码，支持多种编程语言 |
| ✏️ **AI 辅助编辑** | 用自然语言指令修改现有代码，自动备份 |
| 🔍 **智能代码审查** | 检测安全漏洞、性能问题、代码异味，支持多级严重度 |
| 🏃 **沙箱执行** | 安全运行 AI 生成的代码，支持超时和内存限制 |
| 📊 **成本追踪** | 实时 Token 消耗统计，支持按日/周/月查看费用 |
| 📋 **批量任务** | YAML 驱动的批量任务编排，支持并行执行 |
| 🔧 **多后端支持** | OpenAI GPT / Anthropic Claude / Ollama 本地模型 |
| ⚙️ **灵活配置** | JSON 配置文件，支持 CLI 参数覆盖 |

---

<a id="-快速开始"></a>

## 🚀 快速开始

### 📋 环境要求

- **Python** >= 3.8
- **操作系统**: Windows / macOS / Linux
- **LLM API Key**: OpenAI 或 Anthropic（Ollama 本地模型无需 API Key）

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge

# 安装（开发模式）
pip install -e .
```

### ⚙️ 初始化配置

```bash
codeforge init
```

编辑配置文件 `~/.codeforge/config.json`，填入你的 API Key：

```json
{
  "llm": {
    "backend": "openai",
    "model": "gpt-4",
    "api_key": "sk-your-api-key-here"
  }
}
```

### 🎯 基本使用

```bash
# AI 生成代码
codeforge ask "写一个快速排序算法" --lang python

# 生成并保存到文件
codeforge ask "Create a REST API with Flask" --lang python -o app.py

# 生成并立即执行
codeforge ask "计算斐波那契数列前20项" --lang python --execute

# 在沙箱中运行代码
codeforge run script.py --timeout 10

# AI 代码审查
codeforge review src/

# AI 辅助编辑
codeforge edit app.py "添加错误处理和日志记录"

# 查看成本统计
codeforge cost --period today

# 批量执行任务
codeforge batch tasks.yaml
```

---

<a id="-详细使用指南"></a>

## 📖 详细使用指南

### 🤖 代码生成 (ask)

```bash
# 基本用法
codeforge ask "实现一个LRU缓存" --lang python

# 带上下文生成
codeforge ask "为这个函数添加单元测试" -c utils.py -o test_utils.py

# 指定模型
codeforge ask "Write a binary search" --backend anthropic --model claude-sonnet-4-20250514
```

### 🔍 代码审查 (review)

```bash
# 审查单个文件
codeforge review main.py

# 审查整个目录
codeforge review src/ --severity warning

# 输出为 Markdown 格式
codeforge review src/ --format markdown > review_report.md

# 输出为 JSON 格式（便于CI集成）
codeforge review src/ --format json --severity critical
```

### ✏️ 代码编辑 (edit)

```bash
# 基本编辑
codeforge edit app.py "将所有print替换为logging"

# 预览变更（不写入文件）
codeforge edit app.py "优化性能" --dry-run

# 禁用自动备份
codeforge edit app.py "重构函数" --no-backup
```

### 🏃 沙箱执行 (run)

```bash
# 运行 Python 脚本
codeforge run script.py

# 设置超时时间
codeforge run heavy_task.py --timeout 60

# 传递命令行参数
codeforge run script.py --args "--input data.csv --verbose"

# 运行 JavaScript
codeforge run app.js
```

### 📊 成本追踪 (cost)

```bash
# 查看今日统计
codeforge cost --period today

# 查看本周统计
codeforge cost --period week

# 重置统计
codeforge cost --reset
```

### 📋 批量任务 (batch)

创建 `tasks.yaml`：

```yaml
- name: 生成工具函数
  type: generate
  prompt: "创建一个文件处理工具类，包含读写CSV、JSON功能"
  language: python
  output: utils/file_handler.py

- name: 审查核心代码
  type: review
  path: src/core/

- name: 修复Bug
  type: edit
  path: src/api.py
  instruction: "修复空指针异常，添加输入验证"
```

执行批量任务：

```bash
codeforge batch tasks.yaml
```

---

<a id="-设计思路与迭代规划"></a>

## 💡 设计思路与迭代规划

### 🎯 设计理念

- **极简主义** — 零外部依赖，一个 Python 文件即可运行
- **安全优先** — 沙箱隔离执行，防止恶意代码
- **可扩展性** — 插件式 LLM 后端，轻松添加新模型
- **开发者友好** — 清晰的 CLI 界面，丰富的输出格式

### 🔧 技术选型

| 组件 | 技术选择 | 原因 |
|------|---------|------|
| 语言 | Python 3.8+ | 最大兼容性，标准库丰富 |
| HTTP 客户端 | urllib | 零依赖，标准库内置 |
| 配置管理 | JSON | 通用格式，易于解析 |
| 任务编排 | YAML | 人类可读，适合复杂任务 |
| 测试框架 | unittest | 标准库内置，零依赖 |

### 🗺️ 迭代规划

- [ ] **v1.1** — 添加交互式 REPL 模式
- [ ] **v1.2** — 支持代码补全和上下文管理
- [ ] **v1.3** — 添加 Git 集成（自动提交 AI 修改）
- [ ] **v2.0** — 插件系统，支持自定义 LLM 后端

---

<a id="-打包与部署指南"></a>

## 📦 打包与部署指南

### 🔧 从源码安装

```bash
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge
pip install -e .
```

### 🐍 使用 pip 直接安装

```bash
pip install git+https://github.com/gitstq/CodeForge.git
```

### 🐳 Docker 部署

```bash
docker build -t codeforge .
docker run -it -v ~/.codeforge:/root/.codeforge codeforge ask "Hello World"
```

### 🖥️ 兼容环境

| 环境 | 支持状态 |
|------|---------|
| Python 3.8+ | ✅ 完全支持 |
| Windows 10/11 | ✅ 完全支持 |
| macOS 12+ | ✅ 完全支持 |
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支持 |
| WSL2 | ✅ 完全支持 |

---

<a id="-贡献指南"></a>

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. **Fork** 本仓库
2. 创建**特性分支** (`git checkout -b feature/amazing-feature`)
3. **提交**更改 (`git commit -m 'feat: add amazing feature'`)
4. **推送**到分支 (`git push origin feature/amazing-feature`)
5. 创建 **Pull Request**

详细贡献指南请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 📝 提交规范

- `feat:` 新功能
- `fix:` 修复 Bug
- `docs:` 文档更新
- `refactor:` 代码重构
- `test:` 测试相关
- `chore:` 构建/工具变更

---

<a id="-开源协议"></a>

## 📄 开源协议

本项目基于 [MIT License](LICENSE) 开源。

```
Copyright (c) 2026 CodeForge Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<a id="-簡體中文繁體"></a>

# 🔨 CodeForge

<p align="center">
  <strong>輕量級 AI 編碼沙箱引擎</strong><br>
  零依賴 · 多 LLM 後端 · 安全沙箱執行
</p>

---

## 🎉 專案介紹

**CodeForge** 是一款輕量級的 AI 編碼沙箱引擎，專為開發者打造。它讓你在終端中透過自然語言指令驅動 AI 完成程式碼生成、編輯、審查和執行，支援多種 LLM 後端（OpenAI / Anthropic / Ollama 本地模型）。

### ✨ 自研差異化亮點

- **🪶 零外部依賴** — 僅使用 Python 標準庫，無需安裝任何第三方套件
- **🔒 安全沙箱** — 內建資源限制的程式碼執行環境，防止惡意程式碼
- **🤖 多 LLM 後端** — 統一抽象層，無縫切換 OpenAI / Anthropic / Ollama
- **📊 即時成本追蹤** — 精確的 Token 消耗統計與費用估算
- **📋 YAML 批處理** — 透過 YAML 檔案編排批量 AI 編碼任務
- **🔍 智慧程式碼審查** — 自動偵測安全漏洞、效能問題和程式碼異味

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🤖 **AI 程式碼生成** | 透過自然語言描述生成高品質程式碼，支援多種程式語言 |
| ✏️ **AI 輔助編輯** | 用自然語言指令修改現有程式碼，自動備份 |
| 🔍 **智慧程式碼審查** | 偵測安全漏洞、效能問題、程式碼異味，支援多級嚴重度 |
| 🏃 **沙箱執行** | 安全執行 AI 生成的程式碼，支援逾時和記憶體限制 |
| 📊 **成本追蹤** | 即時 Token 消耗統計，支援按日/週/月查看費用 |
| 📋 **批量任務** | YAML 驅動的批量任務編排，支援平行執行 |
| 🔧 **多後端支援** | OpenAI GPT / Anthropic Claude / Ollama 本地模型 |
| ⚙️ **靈活配置** | JSON 配置檔案，支援 CLI 參數覆蓋 |

---

## 🚀 快速開始

### 📋 環境要求

- **Python** >= 3.8
- **作業系統**: Windows / macOS / Linux
- **LLM API Key**: OpenAI 或 Anthropic（Ollama 本地模型無需 API Key）

### 📦 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge

# 安裝（開發模式）
pip install -e .
```

### ⚙️ 初始化配置

```bash
codeforge init
```

編輯配置檔案 `~/.codeforge/config.json`，填入你的 API Key：

```json
{
  "llm": {
    "backend": "openai",
    "model": "gpt-4",
    "api_key": "sk-your-api-key-here"
  }
}
```

### 🎯 基本使用

```bash
# AI 生成程式碼
codeforge ask "寫一個快速排序演算法" --lang python

# 生成並儲存到檔案
codeforge ask "Create a REST API with Flask" --lang python -o app.py

# 生成並立即執行
codeforge ask "計算斐波那契數列前20項" --lang python --execute

# 在沙箱中執行程式碼
codeforge run script.py --timeout 10

# AI 程式碼審查
codeforge review src/

# AI 輔助編輯
codeforge edit app.py "新增錯誤處理和日誌記錄"

# 查看成本統計
codeforge cost --period today

# 批量執行任務
codeforge batch tasks.yaml
```

---

## 📖 詳細使用指南

### 🤖 程式碼生成 (ask)

```bash
# 基本用法
codeforge ask "實作一個LRU快取" --lang python

# 帶上下文生成
codeforge ask "為這個函式新增單元測試" -c utils.py -o test_utils.py

# 指定模型
codeforge ask "Write a binary search" --backend anthropic --model claude-sonnet-4-20250514
```

### 🔍 程式碼審查 (review)

```bash
# 審查單一檔案
codeforge review main.py

# 審查整個目錄
codeforge review src/ --severity warning

# 輸出為 Markdown 格式
codeforge review src/ --format markdown > review_report.md

# 輸出為 JSON 格式（便於CI整合）
codeforge review src/ --format json --severity critical
```

### ✏️ 程式碼編輯 (edit)

```bash
# 基本編輯
codeforge edit app.py "將所有print替換為logging"

# 預覽變更（不寫入檔案）
codeforge edit app.py "優化效能" --dry-run

# 停用自動備份
codeforge edit app.py "重構函式" --no-backup
```

### 🏃 沙箱執行 (run)

```bash
# 執行 Python 腳本
codeforge run script.py

# 設定逾時時間
codeforge run heavy_task.py --timeout 60

# 傳遞命令列參數
codeforge run script.py --args "--input data.csv --verbose"

# 執行 JavaScript
codeforge run app.js
```

### 📊 成本追蹤 (cost)

```bash
# 查看今日統計
codeforge cost --period today

# 查看本週統計
codeforge cost --period week

# 重置統計
codeforge cost --reset
```

### 📋 批量任務 (batch)

建立 `tasks.yaml`：

```yaml
- name: 生成工具函式
  type: generate
  prompt: "建立一個檔案處理工具類，包含讀寫CSV、JSON功能"
  language: python
  output: utils/file_handler.py

- name: 審查核心程式碼
  type: review
  path: src/core/

- name: 修復Bug
  type: edit
  path: src/api.py
  instruction: "修復空指標異常，新增輸入驗證"
```

執行批量任務：

```bash
codeforge batch tasks.yaml
```

---

## 💡 設計思路與迭代規劃

### 🎯 設計理念

- **極簡主義** — 零外部依賴，一個 Python 檔案即可執行
- **安全優先** — 沙箱隔離執行，防止惡意程式碼
- **可擴展性** — 外掛式 LLM 後端，輕鬆新增新模型
- **開發者友善** — 清晰的 CLI 介面，豐富的輸出格式

### 🗺️ 迭代規劃

- [ ] **v1.1** — 新增互動式 REPL 模式
- [ ] **v1.2** — 支援程式碼補全和上下文管理
- [ ] **v1.3** — 新增 Git 整合（自動提交 AI 修改）
- [ ] **v2.0** — 外掛系統，支援自訂 LLM 後端

---

## 📦 打包與部署指南

### 🔧 從原始碼安裝

```bash
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge
pip install -e .
```

### 🐍 使用 pip 直接安裝

```bash
pip install git+https://github.com/gitstq/CodeForge.git
```

### 🖥️ 相容環境

| 環境 | 支援狀態 |
|------|---------|
| Python 3.8+ | ✅ 完全支援 |
| Windows 10/11 | ✅ 完全支援 |
| macOS 12+ | ✅ 完全支援 |
| Linux (Ubuntu/Debian/CentOS) | ✅ 完全支援 |
| WSL2 | ✅ 完全支援 |

---

## 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. **Fork** 本倉庫
2. 建立**特性分支** (`git checkout -b feature/amazing-feature`)
3. **提交**變更 (`git commit -m 'feat: add amazing feature'`)
4. **推送**到分支 (`git push origin feature/amazing-feature`)
5. 建立 **Pull Request**

### 📝 提交規範

- `feat:` 新功能
- `fix:` 修復 Bug
- `docs:` 文件更新
- `refactor:` 程式碼重構
- `test:` 測試相關
- `chore:` 建構/工具變更

---

## 📄 開源協議

本專案基於 [MIT License](LICENSE) 開源。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<a id="-introduction"></a>

# 🔨 CodeForge

<p align="center">
  <strong>Lightweight AI Coding Sandbox Engine</strong><br>
  Zero dependencies · Multi-LLM backend · Secure sandbox execution
</p>

---

## 🎉 Introduction

**CodeForge** is a lightweight AI coding sandbox engine built for developers. It enables you to drive AI for code generation, editing, review, and execution through natural language commands in your terminal, with support for multiple LLM backends (OpenAI / Anthropic / Ollama local models).

### 💡 Inspiration

Inspired by trending AI Coding Agent tools on GitHub (like jcode, Claude Code, etc.), we aim to build a **lighter, zero-dependency, ready-to-use** alternative.

### ✨ Key Differentiators

- **🪶 Zero External Dependencies** — Built entirely on Python standard library, no third-party packages needed
- **🔒 Secure Sandbox** — Built-in resource-limited code execution environment to prevent malicious code
- **🤖 Multi-LLM Backend** — Unified abstraction layer for seamless switching between OpenAI / Anthropic / Ollama
- **📊 Real-time Cost Tracking** — Precise token consumption statistics and cost estimation
- **📋 YAML Batch Processing** — Orchestrate batch AI coding tasks via YAML files
- **🔍 Smart Code Review** — Automatically detect security vulnerabilities, performance issues, and code smells

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🤖 **AI Code Generation** | Generate high-quality code via natural language descriptions, supporting multiple languages |
| ✏️ **AI-Assisted Editing** | Modify existing code with natural language instructions, with automatic backups |
| 🔍 **Smart Code Review** | Detect security vulnerabilities, performance issues, and code smells with severity levels |
| 🏃 **Sandbox Execution** | Safely execute AI-generated code with timeout and memory limits |
| 📊 **Cost Tracking** | Real-time token consumption stats with daily/weekly/monthly views |
| 📋 **Batch Tasks** | YAML-driven batch task orchestration with parallel execution support |
| 🔧 **Multi-Backend Support** | OpenAI GPT / Anthropic Claude / Ollama local models |
| ⚙️ **Flexible Configuration** | JSON config file with CLI parameter overrides |

---

## 🚀 Quick Start

### 📋 Requirements

- **Python** >= 3.8
- **OS**: Windows / macOS / Linux
- **LLM API Key**: OpenAI or Anthropic (Ollama local models don't require an API key)

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge

# Install (development mode)
pip install -e .
```

### ⚙️ Initialize Configuration

```bash
codeforge init
```

Edit the config file `~/.codeforge/config.json` and add your API key:

```json
{
  "llm": {
    "backend": "openai",
    "model": "gpt-4",
    "api_key": "sk-your-api-key-here"
  }
}
```

### 🎯 Basic Usage

```bash
# AI code generation
codeforge ask "Write a quicksort algorithm" --lang python

# Generate and save to file
codeforge ask "Create a REST API with Flask" --lang python -o app.py

# Generate and execute immediately
codeforge ask "Calculate the first 20 Fibonacci numbers" --lang python --execute

# Run code in sandbox
codeforge run script.py --timeout 10

# AI code review
codeforge review src/

# AI-assisted editing
codeforge edit app.py "Add error handling and logging"

# View cost statistics
codeforge cost --period today

# Run batch tasks
codeforge batch tasks.yaml
```

---

## 📖 Detailed Usage Guide

### 🤖 Code Generation (ask)

```bash
# Basic usage
codeforge ask "Implement an LRU cache" --lang python

# Generate with context
codeforge ask "Add unit tests for this function" -c utils.py -o test_utils.py

# Specify model
codeforge ask "Write a binary search" --backend anthropic --model claude-sonnet-4-20250514
```

### 🔍 Code Review (review)

```bash
# Review a single file
codeforge review main.py

# Review an entire directory
codeforge review src/ --severity warning

# Output as Markdown
codeforge review src/ --format markdown > review_report.md

# Output as JSON (for CI integration)
codeforge review src/ --format json --severity critical
```

### ✏️ Code Editing (edit)

```bash
# Basic editing
codeforge edit app.py "Replace all print statements with logging"

# Preview changes (dry run)
codeforge edit app.py "Optimize performance" --dry-run

# Disable automatic backup
codeforge edit app.py "Refactor functions" --no-backup
```

### 🏃 Sandbox Execution (run)

```bash
# Run a Python script
codeforge run script.py

# Set timeout
codeforge run heavy_task.py --timeout 60

# Pass command-line arguments
codeforge run script.py --args "--input data.csv --verbose"

# Run JavaScript
codeforge run app.js
```

### 📊 Cost Tracking (cost)

```bash
# View today's statistics
codeforge cost --period today

# View this week's statistics
codeforge cost --period week

# Reset statistics
codeforge cost --reset
```

### 📋 Batch Tasks (batch)

Create `tasks.yaml`:

```yaml
- name: Generate utility functions
  type: generate
  prompt: "Create a file handler utility class with CSV and JSON read/write support"
  language: python
  output: utils/file_handler.py

- name: Review core code
  type: review
  path: src/core/

- name: Fix bug
  type: edit
  path: src/api.py
  instruction: "Fix null pointer exception, add input validation"
```

Run batch tasks:

```bash
codeforge batch tasks.yaml
```

---

## 💡 Design Philosophy & Roadmap

### 🎯 Design Principles

- **Minimalism** — Zero external dependencies, runs with just Python
- **Security First** — Sandbox isolation to prevent malicious code execution
- **Extensibility** — Plugin-based LLM backends for easy model additions
- **Developer Friendly** — Clean CLI interface with rich output formats

### 🔧 Technology Choices

| Component | Choice | Reason |
|-----------|--------|--------|
| Language | Python 3.8+ | Maximum compatibility, rich standard library |
| HTTP Client | urllib | Zero dependency, built into standard library |
| Config | JSON | Universal format, easy to parse |
| Task Orchestration | YAML | Human-readable, suitable for complex tasks |
| Testing | unittest | Built into standard library, zero dependency |

### 🗺️ Roadmap

- [ ] **v1.1** — Interactive REPL mode
- [ ] **v1.2** — Code completion and context management
- [ ] **v1.3** — Git integration (auto-commit AI changes)
- [ ] **v2.0** — Plugin system for custom LLM backends

---

## 📦 Packaging & Deployment

### 🔧 Install from Source

```bash
git clone https://github.com/gitstq/CodeForge.git
cd CodeForge
pip install -e .
```

### 🐍 Install via pip

```bash
pip install git+https://github.com/gitstq/CodeForge.git
```

### 🐳 Docker Deployment

```bash
docker build -t codeforge .
docker run -it -v ~/.codeforge:/root/.codeforge codeforge ask "Hello World"
```

### 🖥️ Compatible Environments

| Environment | Support Status |
|-------------|---------------|
| Python 3.8+ | ✅ Fully supported |
| Windows 10/11 | ✅ Fully supported |
| macOS 12+ | ✅ Fully supported |
| Linux (Ubuntu/Debian/CentOS) | ✅ Fully supported |
| WSL2 | ✅ Fully supported |

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. **Fork** this repository
2. Create a **feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'feat: add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. Create a **Pull Request**

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

### 📝 Commit Convention

- `feat:` New features
- `fix:` Bug fixes
- `docs:` Documentation updates
- `refactor:` Code refactoring
- `test:` Test-related changes
- `chore:` Build/tooling changes

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).

```
Copyright (c) 2026 CodeForge Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction...
```

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
