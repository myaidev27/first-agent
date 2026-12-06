from dotenv import load_dotenv
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.providers.ollama import OllamaProvider

load_dotenv()

class ProjectIdea(BaseModel):
    title: str
    tech_stack: list[str]
    estimated_hours: int

local_model = OllamaModel(
    model_name="qwen3:8b",
    provider=OllamaProvider(base_url="http://localhost:11434/v1"),
)

# Swap any of these three options into Agent(model=...) below:
# 1. Local Ollama:  local_model
# 2. Google Gemini: "google:gemini-3.5-flash-lite"
# 3. Groq Cloud:    "google:gemini-3.5-flash-lite"

agent = Agent(
    model="google:gemini-3.5-flash-lite",
    output_type=ProjectIdea,
    instructions="Suggest a practical weekend AI agent project for a solo developer.",
)

result = agent.run_sync("Give me one idea using Python.")
print(result.output.model_dump_json(indent=2))
