# Multi-Modal AI Project Assistant

A production-grade, asynchronous AI backend built to manage complex, multi-modal project contexts. It combines Anthropic's Claude API (optimized for low-latency/low-cost execution using the latest Haiku model) with Google Gemini 1.5 Flash for rapid image analysis, all persisted flawlessly to a Supabase Postgres database.

## Architecture Highlights
- **Framework**: `FastAPI` + `Uvicorn` for high-performance async routing.
- **Database Layer**: `Supabase` (PostgreSQL) integrated natively with strict `Pydantic V2` models.
- **Agentic Engine**: A recursive **ReAct** tool-calling loop that handles parallel tool execution and maintains context windows.
- **Multimodal**: Uses `google-genai` SDK to ingest raw image bytes and inject structured visual analysis dynamically back into the conversational loop.
- **Background Workers**: Implements FastAPI's `BackgroundTasks` to decouple heavy, long-running agent tasks (like project memory summarization) from immediate HTTP response cycles.

---

## The Agent System (ReAct Loop)

The core mechanism of this backend is the ReAct loop (`services/claude_agent.py`). Instead of a simple Q&A workflow, Claude is given absolute agency over a set of database-aware tools:

1. **Tool Invocation**: If Claude determines a user request requires generating an image, reading past memories, or analyzing a document, it emits a `tool_use` JSON block.
2. **Execution**: The FastAPI server cleanly intercepts these blocks, concurrently executes the mapped Python functions (e.g., fetching from Supabase or hitting the Gemini Vision API), and transforms the responses into exact `tool_result` structures.
3. **Recursion**: These results are fed back to Claude instantly. The model processes the new information and decides if it needs to use *another* tool or ultimately generate a human-readable final response.

**Tool Registry:**
- `read_memory`: Fetches key-value context from `project_memories`.
- `write_memory`: Upserts structured JSON extraction into project state.
- `generate_image`: Leverages Pollinations AI to generate mockups and logs them cleanly to the `images` table.
- `analyze_image`: Downloads mockups asynchronously via `httpx` and feeds the raw bytes into Gemini for detailed visual breakdown.

### Polishing & Error Boundaries
If external APIs (like Pollinations) experience downtime, the backend implements rigid fallback loops. If an image mockup fails to generate, the system defaults to a reliable `placehold.co` mock string, ensuring Gemini always receives analyzable bytes—preventing any 500 crashes from cascading to the frontend.

---

## Schema Design Decisions (Supabase JSONB Strategy)

The database schema (`schema.sql` and `models/schemas.py`) avoids brittle, highly nested SQL tables in favor of strategic `JSONB` flexibility combined with relational constraints.

- **`conversations` & `messages`**: The core relationship. A project maps one-to-many to `conversations`, which maps one-to-many to `messages`. 
- **Tool Memory Serialization**: Anthropic’s API demands a highly specific JSON structure for `blocks` (mixing text, image_url, tool_use, and tool_result). By utilizing Postgres `JSONB` for the `content` field in the `messages` table, we can easily serialize and deserialize Claude's exact schema into memory without writing messy ORM normalization layers.
- **Project Memories (Key-Value Vector State)**: Rather than trying to cram all knowledge into one giant context window, the `project_memories` table uses a simple `(project_id, key)` schema. The AI tools utilize this by UPSERTING (`on_conflict`) data here, essentially building a persistent state machine for the project.

---

## Async Background Summarization Worker

The background worker (`services/sub_agent.py`) handles heavy-lifting tasks without blocking the main event loop.

- **Trigger**: `POST /projects/{id}/agents` creates a "brief_organiser" job and immediately returns `202 Accepted` to the frontend with an initial "pending" status.
- **Tool-Enforced JSON**: The background task queries Claude, utilizing explicit tool definitions to force Claude to return a strict `SummaryResult` Pydantic payload, stripping out Markdown artifacts.
- **State Machine**: The worker updates the `agent_runs` table from `pending` -> `running` -> `completed` (or `failed`). The frontend simply polls `/jobs/{job_id}` until completion, at which point the JSON output is natively inserted into `project_memories`.

---

## API Endpoints

### 1. Projects & Conversations
- `POST /projects` - Initialize a new project and scaffold the default conversation.
- `GET  /projects/{id}` - Retrieve project state.
- `GET  /projects/{id}/images` - Retrieve all generated visual assets.

### 2. The Core Agent Loop
- `POST /projects/{id}/chat` 
  - **Body**: `{ "conversation_id": "UUID", "message": "Can you design a blue logo and tell me its hex code?" }`
  - **Action**: Triggers the recursive ReAct loop. It will write the prompt, trigger `generate_image`, analyze the result via `analyze_image`, and return the parsed text.

### 3. Asynchronous Agents
- `POST /projects/{id}/agents` - Spin up a background "brief_organiser" summarization thread.
- `GET  /jobs/{job_id}` - Poll the real-time status of the asynchronous worker.

---

## Local Setup & Testing

**1. Environment Variables (`.env`)**
Create a `.env` file containing:
```ini
SUPABASE_URL="your_supabase_url"
SUPABASE_KEY="your_supabase_jwt_key"
ANTHROPIC_API_KEY="your_anthropic_key"
GEMINI_API_KEY="your_gemini_key"
```

**2. Database Initialization**
Run `schema.sql` in your Supabase SQL Editor to create the core tables, Enums, and JSONB schemas. Afterward, execute the provided `rls_policies.sql` script to configure Row-Level Security (RLS). This satisfies database security linters while delegating authentication routing directly to the FastAPI backend.

**3. Run the Server**
Install dependencies and boot Uvicorn:
```bash
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

