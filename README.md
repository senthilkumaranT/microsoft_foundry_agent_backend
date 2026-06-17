# AI Search Agent Backend

A FastAPI backend service wrapping an Azure AI Agent configured with a Firecrawl Web Search tool. The agent dynamically decides whether to answer simple queries directly using its internal knowledge or invoke the web search tool for real-time online information.

## Features

- **FastAPI Wrapper**: Simple, lightweight REST API for communicating with the agent.
- **Stateless Chat Endpoint**: Creates a new thread per request and automatically deletes the thread after execution to prevent resource bloat.
- **Azure AI Agent SDK Integration**: Automatically generates function calling schemas and manages execution flow using the `azure-ai-agents` SDK.
- **Firecrawl Search Tool**: Custom search integration powered by Firecrawl to scrape and fetch online search results.
- **Detailed Server Logs**: Prints clear lifecycle log messages to the console for startup events, chat requests, thread creations, tool execution, and cleanup.
- **Robust Lifespan**: Starts the server in a fallback mode if Azure credentials are missing (perfect for offline testing and CI/CD runs).
- **CI/CD Pipeline**: Pre-configured GitHub Actions workflow to automatically build and test the project on push and pull requests.
- **Unit Testing**: Tests configured using `pytest` and FastAPI `TestClient`.

---

## Directory Structure

```
├── .github/workflows/
│   └── ci-cd.yml          # GitHub Actions workflow
├── .gitignore             # Standard git ignore definitions
├── agent.py               # Original CLI-based agent client script
├── main.py                # FastAPI server and lifespan event handlers
├── requirements.txt       # Project dependencies
├── test_main.py           # Unit tests
└── user_functions.py      # Custom tools (Firecrawl web search)
```

---

## Getting Started

### Prerequisites

- Python 3.12+
- Azure AI Project resource configured with a model deployment
- Firecrawl API key

### Local Setup

1. **Clone the repository**:
   ```bash
   git clone git@github.com:senthilkumaranT/microsoft_foundry_agent_backend.git
   cd microsoft_foundry_agent_backend
   ```

2. **Set up a Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configuration**:
   Create a `.env` file in the root directory with the following variables:
   ```env
   PROJECT_ENDPOINT=https://your-resource-name.services.ai.azure.com/api/projects/your-project-id
   MODEL_DEPLOYMENT_NAME=your-model-deployment-name
   fire_crawl=your-firecrawl-api-key
   ```

5. **Authenticate with Azure**:
   Make sure you are logged into Azure CLI locally so `DefaultAzureCredential` can fetch credentials:
   ```bash
   az login
   ```

---

## Running the Server

Start the FastAPI application locally:
```bash
python main.py
```
Or run directly via Uvicorn:
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The server will start at `http://localhost:8000`.

---

## API Endpoints

### 1. Health Check
Checks the server status.

- **URL**: `/health`
- **Method**: `GET`
- **Response**:
  ```json
  {
    "status": "healthy",
    "model": "o4-mini"
  }
  ```

### 2. Chat Request
Sends a message to the AI Search Agent. The agent dynamically decides whether to invoke the web search tool.

- **URL**: `/chat`
- **Method**: `POST`
- **Headers**: `Content-Type: application/json`
- **Request Body**:
  ```json
  {
    "message": "Search the web for: who won the 2026 super bowl?"
  }
  ```
- **Response**:
  ```json
  {
    "response": "The Seattle Seahawks won Super Bowl LX (February 8, 2026)..."
  }
  ```

---

## Running Tests

Execute the test suite locally using pytest:
```bash
pytest test_main.py
```

---

## CI/CD Pipeline

The GitHub Actions pipeline is defined in `.github/workflows/ci-cd.yml`. On every push or pull request to the `main` or `master` branches, it:
1. Provisions a clean Ubuntu environment.
2. Installs Python 3.12.
3. Installs dependencies listed in `requirements.txt`.
4. Runs unit tests.
