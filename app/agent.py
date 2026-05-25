import asyncio
import logging
import os
from dotenv import load_dotenv

from livekit.agents import AgentSession, Agent, AgentServer, JobContext, AutoSubscribe, cli, llm
from livekit.plugins import deepgram, openai, silero

from sqlalchemy import select
from app.database import get_db
from app.models import Session as DBSession
from app.models import SessionStatus
from app.models import Resume as DBResume
from app.rag import search_resume

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("resume-agent")

# In Agents 1.0, everything runs through an AgentServer
server = AgentServer(port=8091)


class ResumeCoachAgent(Agent):
    def __init__(self, tools=None):
        super().__init__(
            instructions=(
                "You are a live AI career coach. Keep your first greeting very brief (one short sentence) "
                "and ask a quick question about their career goals to buy time while the system reviews their resume. "
                "Use your search tool to find details about the user's resume when needed. "
                "If the user asks to write or generate a LaTeX version of their resume, use the request_latex_rewrite tool — "
                "it will stream the LaTeX code directly into the editor they can see on screen."
            ),
            tools=tools,
        )

async def _poll_for_analysis(session_id: str, agent: Agent, session: AgentSession):
    """The Bridge: Polls SQLite for the READY status and injects the analysis."""
    
    while True:
        try:
            async with get_db() as db:
                # 1. Query the database for this session
                session_record = await db.get(DBSession, session_id)
                
                # 2. Check if analysis is ready
                if session_record and session_record.status == SessionStatus.READY:
                    logger.info(f"Analysis READY for session {session_id}. Injecting context...")
                    
                    # 3. Get the analysis result from the associated Resume record
                    stmt = select(DBResume).where(DBResume.session_id == session_id)
                    result = await db.execute(stmt)
                    resume = result.scalar_one_or_none()
                    
                    if resume and resume.analysis_result:
                        analysis_text = resume.analysis_result 
                        
                        # 4. Inject into the LLM's active memory via Explicit Context Update (Agents 1.0)
                        chat_ctx = agent.chat_ctx.copy()
                        chat_ctx.add_message(
                            role="system", 
                            content=f"SYSTEM NOTIFICATION: You have finished reviewing the user's resume. Here are the critical flaws found:\n\n{analysis_text}\n\nInstructions: Acknowledge that you have finished looking over the resume, and transition smoothly to discussing these specific points with the user."
                        )
                        await agent.update_chat_ctx(chat_ctx)
                        
                        # 5. Trigger the agent to pivot the conversation
                        await session.generate_reply(
                            instructions="Alright, I've just finished reviewing your file. Please transition the conversation to discuss the flaws you found."
                        )
                        
                        return # Exit the polling task completely
                elif session_record and session_record.status in (SessionStatus.COMPLETED, SessionStatus.ERROR):
                    return # Exit loop if session failed or completed
                
        except Exception as e:
            logger.error(f"Database polling error: {e}")
            
        # 6. Sleep at the bottom so the first check happens instantly upon connection
        poll_interval = float(os.getenv("AGENT_POLL_INTERVAL", "2.0"))
        await asyncio.sleep(poll_interval)


@server.rtc_session(agent_name="resume-coach")
async def entrypoint(ctx: JobContext):
    """The Fast Path: Handles the WebRTC connection and initial greeting."""
    
    # 1. Connect to the room
    logger.info(f"Agent connecting to room/session: {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    session_id = ctx.room.name

    @llm.function_tool(description="Search the user's resume for specific details, past jobs, education, or skills. Use this when the user asks a specific question about what is on their resume. Provide concise keywords like 'Google experience' or 'University education' rather than full sentences.")
    async def search_user_resume(query: str):
        logger.info(f"RAG Tool Called: Searching resume for '{query}' in session {session_id}")
        result = await asyncio.to_thread(search_resume, session_id, query)
        return result

    @llm.function_tool(description="Generate or rewrite the user's resume in LaTeX format. Call this when the user asks to 'write my resume in LaTeX', 'generate a LaTeX version', or 'rewrite my resume'. The LaTeX code will stream directly into the editor in real-time.")
    async def request_latex_rewrite():
        logger.info(f"LaTeX rewrite requested for session {session_id}")
        from livekit.api import LiveKitAPI, CreateAgentDispatchRequest
        from app.config import LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET
        lkapi = LiveKitAPI(LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        try:
            await lkapi.agent_dispatch.create_dispatch(
                CreateAgentDispatchRequest(agent_name="latex-writer", room=session_id)
            )
            logger.info(f"LaTeX writer agent dispatched to room {session_id}")
            return "I'm generating your LaTeX resume now. You can watch it appear in the editor on the right!"
        except Exception as e:
            logger.error(f"Failed to dispatch LaTeX agent: {e}")
            return "Sorry, I had trouble starting the LaTeX writer. Please try again."
        finally:
            await lkapi.aclose()

    @llm.function_tool(description="Scroll the UI to a specific section of the resume. Always pass the exact section name, like 'PROJECTS' or 'EXPERIENCE'. Do not include words like 'section'.")
    async def sync_ui_state(target_section: str):
        logger.info(f"Syncing UI to section: {target_section}")
        import json
        payload = json.dumps({"type": "ui_sync", "target": target_section}).encode("utf-8")
        await ctx.room.local_participant.publish_data(payload, topic="ui", reliable=True)
        return f"UI successfully scrolled to {target_section}."

    # 2. Initialize the unified AgentSession (Agents 1.0 API)
    session = AgentSession(
        vad=silero.VAD.load(),
        stt=deepgram.STT(model="nova-2-general"),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(),  # OpenAI TTS — Piper requires a separate HTTP server
    )

    # 3. Instantiate the agent logic and start the session
    # Tools live on the Agent only — passing them to AgentSession too causes double-dispatch
    agent = ResumeCoachAgent(tools=[search_user_resume, request_latex_rewrite, sync_ui_state])
    await session.start(room=ctx.room, agent=agent)
    
    # 4. Fire the initial filler greeting
    await asyncio.sleep(0.5) # Brief pause for connection stability
    
    import random
    quotes = [
        "Opportunities don't happen, you create them.",
        "Choose a job you love, and you will never have to work a day in your life.",
        "The only way to do great work is to love what you do.",
        "Success is not final, failure is not fatal: it is the courage to continue that counts.",
        "Believe you can and you're halfway there.",
        "Your work is going to fill a large part of your life, and the only way to be truly satisfied is to do what you believe is great work.",
        "Don't watch the clock; do what it does. Keep going.",
        "The future depends on what you do today.",
        "It's not what you achieve, it's what you overcome. That's what defines your career.",
        "The expert in anything was once a beginner.",
        "Find out what you like doing best, and get someone to pay you for doing it.",
        "Start where you are. Use what you have. Do what you can.",
        "I find that the harder I work, the more luck I seem to have.",
        "The best way to predict the future is to create it.",
        "Success is walking from failure to failure with no loss of enthusiasm."
    ]
    selected_quote = random.choice(quotes)

    await session.generate_reply(instructions=f"Greet the user warmly as their AI career coach. Tell them you are scanning the deep details of their document now. While waiting, share this exact inspiring quote with them: '{selected_quote}'. Keep it very brief and encouraging.")

    # 5. Launch the Bridge task in the background
    asyncio.create_task(_poll_for_analysis(session_id, agent, session))

if __name__ == "__main__":
    cli.run_app(server)
