# AI Engineering Progress Log

**Developer:** myaidev27 (`AI-Dev` macOS Account)  
**Hardware:** MacBook Air M5 (16GB Unified RAM, 512GB SSD)  
**Workspace:** `~/ai-workspace/first-agent`  
**Repository:** [myaidev27/first-agent](https://github.com/myaidev27/first-agent)  
**Last Updated:** December 5, 2026  

---

## 1. Environment & Isolation Architecture

To keep AI projects, Python virtual environments, and multi-gigabyte model weights completely separate from personal macOS files and Spotlight indexing:

- **Dedicated macOS Admin Account (`AI-Dev`):** Isolates home directory (`/Users/AI-Dev`), Keychain credentials, SSH keys, and configuration files from personal user data.
- **Dedicated Apple Account & iCloud Drive:** Configured with **Desktop & Documents Folders sync OFF** so local repositories and `.venv` folders remain strictly local on the 512GB SSD.
- **Centralized Workspace (`~/ai-workspace`):** Single root directory for all repositories, datasets, and scripts.
- **Spotlight Privacy Exclusions:** Excluded `~/ai-workspace`, `~/.ollama`, and `~/.cache` from Spotlight indexing to preserve battery life and prevent background `mds` CPU spikes.

---

## 2. Verified Tooling & Model Stack (100% Free Tier)

| Layer | Tool / Service | Model / Version | Role in Stack |
| :--- | :--- | :--- | :--- |
| **Package Manager** | Homebrew & `uv` | `brew 7.0.19` / `uv` | Fast, isolated Python dependency and `.venv` management |
| **Language Runtime** | Python | `3.12.16` | Core runtime inside `./.venv/bin/python` |
| **Agent Framework** | PydanticAI | `pydantic-ai-slim` | Type-safe agents, structured outputs, tools, and model routing |
| **Local Inference** | Ollama | `qwen3:8b` (5.2 GB) | Offline-first local inference on `localhost:11434` |
| **Cloud Fallback 1** | GroqCloud (Free Tier) | `openai/gpt-oss-120b` | Ultra-fast cloud inference when local Ollama times out |
| **Cloud Fallback 2** | Google AI Studio (Free Tier) | `gemini-3.5-flash-lite` | Secondary cloud fallback via `GEMINI_API_KEY` |
| **Web Search** | DuckDuckGo (`ddgs`) | Keyless Python SDK | Live web search tool without extra API keys |
| **Code Editor** | Visual Studio Code | `ms-python.python` | Configured with `Pylance` and `./.venv/bin/python` |
| **Version Control** | Git & GitHub | Ed25519 SSH + Keychain | Passwordless pushes to `git@github.com:myaidev27/first-agent.git` |

---

## 3. Agent Architecture (`first-agent/main.py`)

Built a conversational CLI developer assistant with multi-provider failover, conversation memory, and human-in-the-loop safety gates:

### Multi-Provider Fallback Router
- Uses PydanticAI's `FallbackModel` to chain providers in priority order:
  1. **Local Ollama (`qwen3:8b`)** configured with a strict **`ModelSettings(request_timeout=5.0)`** wall-clock deadline.
  2. **Groq (`openai/gpt-oss-120b`)** triggers automatically if Ollama is stopped, cold-starting, or takes longer than 5 seconds.
  3. **Google Gemini (`gemini-3.5-flash-lite`)** acts as a secondary free-tier cloud backup.

### Custom Python Agent Tools
- **`search_web(query, max_results=3)` (`@agent.tool_plain`):** Queries DuckDuckGo via `ddgs` with exception handling so empty or rate-limited searches return clean feedback instead of crashing.
- **`read_workspace_file(ctx, relative_path)` (`@agent.tool`):** Reads files up to 8,000 characters while enforcing `target.is_relative_to(base)` to block path traversal outside `~/ai-workspace`.
- **`write_workspace_file(ctx, relative_path, content)` (`@agent.tool`):** Prints a file preview in Terminal and requires explicit `[y/N]` user approval before creating or overwriting files inside `~/ai-workspace`.
- **`run_workspace_command(ctx, command)` (`@agent.tool`):** Displays the exact shell command, requires explicit `[y/N]` approval, and executes inside `~/ai-workspace` with a 30-second timeout.

### Interactive CLI Loop & Memory
- Maintains multi-turn context across prompts via `message_history=history[-20:]` and `result.all_messages()`, keeping token usage compact for free-tier limits.
- Supports `/clear` to reset memory and `exit` / `quit` to end sessions cleanly.

---

## 4. Key Troubleshooting Milestones Resolved

- **Environment & Path Isolation:** Configured Homebrew (`/opt/homebrew/bin`) in `~/.zprofile`, kept Ollama weights in `~/.ollama/models`, and bound VS Code to `./.venv/bin/python`.
- **Secret Hygiene:** Added `.env`, `.env.*`, and `.DS_Store` to `.gitignore` before committing so `GEMINI_API_KEY` and `GROQ_API_KEY` remain local.
- **Provider Model Updates:** Migrated Groq from retired `llama-3.3-70b-versatile` to `openai/gpt-oss-120b` and Google AI Studio from `google-cloud:` / `gemini-2.5-flash` to `google:gemini-3.5-flash-lite`.
- **Failover & Resilience Verification:** Verified 5-second cold-start failover via `ollama stop qwen3:8b` and wrapped `ddgs` calls to handle `DDGSException` gracefully.

---

## 5. Next Milestones

- [ ] **Live Token Streaming:** Upgrade `agent.run_sync` to `agent.run_stream` so responses print token-by-token in Terminal.
- [ ] **Persistent Conversation History:** Save and reload `ModelMessage` history to a local JSON or SQLite file across sessions.
- [ ] **Local Document / PDF RAG Project:** Spin up a second project in `~/ai-workspace` using local embeddings and vector search.
- [ ] **Multi-Agent Workflows:** Build specialized sub-agents (e.g., researcher, coder, reviewer) coordinated via PydanticAI.
