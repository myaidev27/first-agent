from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv
from ddgs import DDGS
from pydantic_ai import Agent, ModelSettings, RunContext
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

# 2. Cloud fallbacks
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
        "You are a helpful developer assistant. Use your tools to read local files "
        "in the workspace or search the web for up-to-date information when needed."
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

if __name__ == "__main__":
    deps = AgentDeps(workspace_dir=Path.home() / "ai-workspace")

    result = agent.run_sync(
        "Read 'first-agent/pyproject.toml', then search the web for PydanticAI "
        "and summarize what you find in 5 clear bullet points.",
        deps=deps,
    )

    print(f"Answered by: {result.response.model_name}")
    print("-" * 40)
    print(result.output)
