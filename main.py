import os
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from azure.identity import DefaultAzureCredential
from azure.ai.agents import AgentsClient
from azure.ai.agents.models import FunctionTool, ToolSet, MessageRole

from user_functions import user_functions

# Load environment variables
load_dotenv()
project_endpoint = os.getenv("PROJECT_ENDPOINT")
model_deployment = os.getenv("MODEL_DEPLOYMENT_NAME")

# Global variables to store the client and agent
agent_client: Optional[AgentsClient] = None
agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent_client, agent
    print("\n[LOG] [STARTUP] Initializing AgentsClient...")
    try:
        if not project_endpoint or not model_deployment:
            raise ValueError("PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME must be set in .env")
        # Connect to the Agent client
        agent_client = AgentsClient(
            endpoint=project_endpoint,
            credential=DefaultAzureCredential()
        )
        
        # Register functions toolset
        print("[LOG] [STARTUP] Registering Web Search tool...")
        functions = FunctionTool(user_functions)
        toolset = ToolSet()
        toolset.add(functions)
        agent_client.enable_auto_function_calls(tools=toolset)
        
        # Create the search agent
        print("[LOG] [STARTUP] Creating Search Agent...")
        agent = agent_client.create_agent(
            model=model_deployment,
            name="search-agent",
            instructions="""You are a web search assistant.
                            Your job is to help users find information online.
                            For simple questions, answer them by yourself using your own knowledge.
                            Only use the web_search tool if the question requires looking up current events, facts that you do not know, or when explicitly asked to search the web.
                        """,
            toolset=toolset
        )
        print(f"[LOG] [STARTUP] Agent '{agent.name}' (ID: {agent.id}) successfully initialized and ready.\n")
    except Exception as startup_error:
        print(f"[LOG] [STARTUP ERROR] Failed to initialize Azure Agent: {startup_error}")
        print("[LOG] [STARTUP WARNING] Running in fallback mode without Azure Agent initialized.")
    yield
    # Clean up agent on shutdown
    if agent_client and agent:
        print("\n[LOG] [SHUTDOWN] Deleting agent...")
        try:
            agent_client.delete_agent(agent.id)
            print("[LOG] [SHUTDOWN] Agent successfully deleted.")
        except Exception as delete_error:
            print(f"[LOG] [SHUTDOWN WARNING] Failed to delete agent on shutdown: {delete_error}")

app = FastAPI(title="AI Search Agent API", lifespan=lifespan)

# Add CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@app.get("/health")
def health_check():
    return {"status": "healthy", "model": model_deployment}

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    if not agent_client or not agent:
        raise HTTPException(status_code=500, detail="Agent is not initialized")
    
    thread_id = None
    print(f"\n[LOG] [CHAT] Received query: '{request.message}'")
    try:
        # Create a fresh thread for this request
        thread = agent_client.threads.create()
        thread_id = thread.id
        print(f"[LOG] [THREAD] Created thread ID: {thread_id}")
        
        # Create user message in thread
        agent_client.messages.create(
            thread_id=thread_id,
            role="user",
            content=request.message
        )
        
        # Run and process
        print(f"[LOG] [RUN] Creating and processing run for Agent: {agent.id}")
        run = agent_client.runs.create_and_process(
            thread_id=thread_id,
            agent_id=agent.id
        )
        
        print(f"[LOG] [RUN] Run finished with status: {run.status}")
        if run.status == "failed":
            print(f"[LOG] [RUN ERROR] Run failed: {run.last_error}")
            raise HTTPException(status_code=500, detail=f"Run failed: {run.last_error}")
            
        # Get the latest message response
        last_msg = agent_client.messages.get_last_message_text_by_role(
            thread_id=thread_id,
            role=MessageRole.AGENT,
        )
        
        response_text = last_msg.text.value if last_msg else "No response generated."
        print(f"[LOG] [RESPONSE] Agent response: '{response_text}'")
        
        return ChatResponse(response=response_text)
        
    except Exception as e:
        print(f"[LOG] [CHAT ERROR] Exception occurred: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Clean up the thread
        if agent_client and thread_id:
            try:
                print(f"[LOG] [THREAD] Deleting thread ID: {thread_id}")
                agent_client.threads.delete(thread_id=thread_id)
                print(f"[LOG] [THREAD] Thread {thread_id} deleted successfully.")
            except Exception as delete_error:
                print(f"[LOG] [THREAD WARNING] Failed to delete thread {thread_id}: {delete_error}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
