import subprocess
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv
from ddgs import DDGS
from pydantic_ai import Agent, ModelSettings, RunContext
from pydantic_ai.messages import ModelMessage
from pydantic_ai.models.fallback import FallbackModel
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider

load_dotenv()

@dataclass
class AgentDeps:
    workspace_dir: Path

# 1. Local Ollama with a strict 5-second total request deadline
ollama_local = OllamaModel(
    model_name="qwen3:8b",
    provider=OllamaProvider(base_url="http://localhost:11434/v1"),
    settings=ModelSettings(request_timeout=5.0),
)

# 2. Cloud fallbacks (free tier)
groq_fast = "groq:openai/gpt-oss-120b"
gemini_flash = "google:gemini-3.5-flash-lite"

# 3. Chain: Ollama (5s max) -> Groq -> Gemini
router_model = FallbackModel(
    ollama_local,
    groq_fast,
    gemini_flash,
)

agent = Agent(
    model=router_model,
    deps_type=AgentDeps,
    instructions=(
        "You are a helpful developer assistant running inside the user's ai-workspace. "
        "Use your tools to read/write files, search the web, or run shell commands "
        "when requested. Keep responses concise and practical."
    ),
)

@agent.tool_plain
def search_web(query: str, max_results: int = 3) -> str:
    """Search the web using DuckDuckGo for current information, docs, or news."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
    except Exception as e:
        return f"Web search returned no results or encountered an error: {e}"

    if not results:
        return "No search results found."
    return "\n\n".join(
        f"Title: {r['title']}\nURL: {r['href']}\nSummary: {r['body']}"
        for r in results
    )

@agent.tool
def read_workspace_file(ctx: RunContext[AgentDeps], relative_path: str) -> str:
    """Read a text or code file inside the user's ai-workspace directory."""
    base = ctx.deps.workspace_dir.resolve()
    target = (base / relative_path).resolve()

    if not target.is_relative_to(base):
        return "Error: Access denied. You can only read files inside ai-workspace."
    if not target.is_file():
        return f"Error: File '{relative_path}' not found."

    return target.read_text(encoding="utf-8")[:8000]

@agent.tool
def write_workspace_file(ctx: RunContext[AgentDeps], relative_path: str, content: str) -> str:
    """Create or overwrite a file inside ai-workspace after user approval."""
    base = ctx.deps.workspace_dir.resolve()
    target = (base / relative_path).resolve()

    if not target.is_relative_to(base):
        return "Error: Access denied. You can only write files inside ai-workspace."

    preview = content if len(content) <= 500 else content[:500] + "\n... [truncated]"
    print(f"\n[Approval Required] Write file: {relative_path}")
    print("-" * 40)
    print(preview)
    print("-" * 40)

    choice = input("Approve file write? [y/N]: ").strip().lower()
    if choice not in {"y", "yes"}:
        return "Action cancelled by user. Do not retry unless asked."

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"Successfully wrote {len(content)} characters to '{relative_path}'."

@agent.tool
def run_workspace_command(ctx: RunContext[AgentDeps], command: str) -> str:
    """Run a shell command inside ai-workspace after explicit user approval."""
    base = ctx.deps.workspace_dir.resolve()

    print(f"\n[Approval Required] Run shell command in {base}:")
    print(f"  $ {command}")
    choice = input("Approve command execution? [y/N]: ").strip().lower()
    if choice not in {"y", "yes"}:
        return "Command execution cancelled by user. Do not retry unless asked."

    try:
        completed = subprocess.run(
            command,
            shell=True,
            cwd=base,
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = (completed.stdout + completed.stderr).strip()
        return f"Exit code: {completed.returncode}\nOutput:\n{output[:4000]}"
    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds."
    except Exception as e:
        return f"Error running command: {e}"

def main() -> None:
    deps = AgentDeps(workspace_dir=Path.home() / "ai-workspace")
    history: list[ModelMessage] = []

    print("AI-Dev Assistant ready (Ollama 5s -> Groq -> Gemini)")
    print("Tools: search_web, read_workspace_file, write_workspace_file [y/N], run_workspace_command [y/N]")
    print("Commands: '/clear' to reset memory, 'exit' or 'quit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if user_input.lower() == "/clear":
            history.clear()
            print("[Memory cleared]\n")
            continue

        recent_history = history[-20:]

        try:
            result = agent.run_sync(
                user_input,
                deps=deps,
                message_history=recent_history,
            )
            history = result.all_messages()

            print(f"\nAssistant ({result.response.model_name}):\n{result.output}\n")
        except Exception as e:
            print(f"\n[Error] All providers failed: {e}\n")

if __name__ == "__main__":
    main()
