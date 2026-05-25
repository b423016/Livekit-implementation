# Voice AI Resume Coach - Architecture Walkthrough

We have built a sophisticated, real-time Voice AI career coach using the LiveKit Agents framework. The system implements a robust "Buy-Time" architecture, a dual-agent collaboration model, and a persistent RAG pipeline to create a seamless, futuristic coaching experience.

## System Architecture

### 1. The FastAPI Backend (`app/main.py`, `app/routes.py`, `app/analysis.py`)
- **Modular Routing:** Scalable FastAPI application structured with `APIRouter` for clean separation of concerns.
- **Session Management:** Endpoints to handle resume uploads (both raw text and file extraction), initialize SQLite sessions, and generate secure LiveKit `AccessToken`s with `room_join` grants.
- **File Extraction Pipeline:** Native processing of PDF (`PyMuPDF`) and DOCX (`python-docx`) files for robust text extraction.
- **Background Analysis:** An asynchronous task that feeds the resume to `gpt-4o`, extracts critical flaws, cleans the markdown JSON natively, and signals readiness via the database.
- **Agent Orchestration:** Uses the `LiveKitAPI` REST client to explicitly dispatch the `resume-coach` agent (and subsequently the `latex-writer` agent) directly into the user's room.

### 2. Dual-Agent Collaboration (`app/agent.py` & `app/latex_agent.py`)
The platform leverages a multi-agent system built on LiveKit Agents 1.0:
- **The Voice Coach (`resume-coach`):** 
  - **The Fast Path:** Joins the room instantly with a conversational filler while background analysis runs.
  - **The Bridge:** A lightweight async polling loop monitors the database for the `READY` signal, securely injecting analysis results into the agent's active LLM context (`chat_ctx.add_message`) to force a conversation pivot.
  - **Tool Calling:** Equipped with functions to trigger RAG searches or summon the LaTeX agent on demand.
- **The Code Generator (`latex-writer`):**
  - **Silent Worker:** A specialized, non-audio agent dispatched dynamically by the Voice Coach when the user requests a resume rewrite.
  - **Data Streaming:** Generates LaTeX code via OpenAI and streams it token-by-token directly to the React frontend using LiveKit WebRTC Data Channels (`publish_data`).

### 3. Shared Memory & RAG (`app/rag.py`)
- **Semantic Retrieval:** Implements ChromaDB for vector-based semantic search.
- **Shared Context:** Both the Voice Coach and LaTeX Writer share access to the same session ID in SQLite and ChromaDB, ensuring the code generator has access to the exact same resume context and analysis as the conversational coach.

### 4. The React Frontend (`frontend/src/`)
- **Cockpit UI Layout:** A futuristic, 3-panel workspace interface built with Vite, React, and glassmorphism design principles.
  - **Left Panel:** Embedded PDF Viewer using `pdfjs-dist` to render uploaded documents locally.
  - **Center Panel:** An animated 3D "Voice Orb" built with `@livekit/components-react` that visualizes speaking states and manages the WebRTC connection.
  - **Right Panel:** A real-time Monaco-based LaTeX editor that locks automatically when the agent is writing, receiving token chunks via `useDataChannel` and compiling to PDF via an external LaTeX service.

## Future Upgrades ("Pro Max" Level)
When you are ready to refine this into a production-grade application, we can tackle:
- **Local LaTeX Compilation:** Replace the external `latex.online` API with a lightweight WASM-based LaTeX compiler (like `texlive.js` or `SwiftLaTeX`) or a dedicated backend microservice for faster, offline rendering.
- **Latency Optimizations:** Switch to a cloud TTS provider (like Cartesia or ElevenLabs) for sub-second, ultra-realistic voice synthesis.
- **Dynamic Interruption Handling:** Tune the VAD (Voice Activity Detection) parameters and `AgentSession` turn-handling to make the agent hyper-responsive to user interruptions.
- **Session Persistence:** Store conversation transcripts and historical coaching sessions in the database for users to review later.
- **Native Structural RAG:** While we currently chunk by semantic headers (using heuristics), the next step is extracting native font-size/style tags directly from PyMuPDF and `python-docx`. This allows us to tag ChromaDB chunks with precise metadata like `{"section": "Experience", "company": "PrepAiro"}` for hyper-accurate retrieval.
