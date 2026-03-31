from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import projects, chat, agents

app = FastAPI(
    title="Multi-Modal AI Project Assistant",
    description="Agentic RAG backend managing project knowledge and multimodal tasks.",
    version="1.0.0"
)

# Loose CORS for debugging
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(projects.router, prefix="/projects", tags=["Projects"])
app.include_router(chat.router, prefix="/projects", tags=["Chat"])
app.include_router(agents.router, prefix="/projects", tags=["Agents (Trigger)"])
app.include_router(agents.jobs_router, prefix="/jobs", tags=["Jobs (Polling)"])

