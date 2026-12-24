# HMS AI Patient Enquiry and Appointment Assistant

## 1. Project Overview

### What does this feature do?

The **AI-Powered Patient Enquiry and Appointment Assistant** helps patients get information about hospital services through a conversational interface.

The assistant is designed to:

- Answer general hospital-related questions.
- Help patients discover doctors and departments.
- Check doctor appointment availability.
- Ask follow-up questions when required information is missing.
- Handle unclear or unsupported requests safely.
- Use an LLM provider abstraction to support different model providers.

### Who is it for?

- Patients who need hospital information.
- Patients looking for doctors or appointment availability.
- Hospital reception teams who want to reduce repetitive enquiries.

### Safety boundaries

- The assistant does not diagnose medical conditions.
- It does not prescribe medicines.
- It must not invent doctors, fees, dates or available slots.
- It must not claim an appointment is booked unless a real booking operation confirms it.


## 2. Architecture and Design Decisions

### Main components

| Component | Responsibility | Why it is used |
|---|---|---|
| FastAPI | Backend API endpoints | API development and validation |
| Chainlit | Chat interface | Conversational user experience |
| Pydantic | Request and response validation | Structured and validated data |
| LLM Client | Common model interface | Keeps business logic independent of providers |
| Provider Factory | Selects an LLM provider | Supports multiple providers |
| Groq | Direct API model provider | Direct model access |
| Amazon Bedrock | Managed cloud model provider | Managed model access |
| Redis | Rate-limit and configured shared storage | Shared state across application workers |
| Docker Compose | Runs application services | Reproducible local environment |

### Important design decisions

1. **Provider abstraction:** The application uses a common LLM interface so the provider can be changed without rewriting assistant business logic.
2. **Structured output:** Pydantic schemas validate extracted intent and appointment information.
3. **Tool-based hospital access:** Doctor and availability information comes from hospital tools instead of being invented by the model.
4. **Redis:** Shared storage can support rate limiting across application workers.
5. **Docker Compose:** Provides a repeatable environment for the application and Redis.

---

## 3. Setup Instructions

### Prerequisites

- Git
- Docker
- Docker Compose
- Python 3.10+ if running locally
- Provider credentials configured in your environment

### Step 1: Clone the repository

```bash
git clone <your-repo-url> check
cd check
```

### Step 2: Create the environment file

```bash
cp .env.example .env
```

Add your own credentials and configuration.

**Never commit `.env` to Git.**

### Step 3: Configure environment variables

The following are known from the current Docker configuration. Verify the actual names and defaults against `.env.example` before treating this list as exhaustive.

| Variable | Purpose | Example |
|---|---|---|
| `REDIS_URL` | Redis connection URL | `redis://redis:6379/3` |

Document every variable from the actual `.env.example`, including:

- Provider selection
- Provider API credentials
- Model configuration
- AWS region and Bedrock configuration, if enabled
- Token limits
- Any application-specific configuration

Do not copy real credentials into this README.

### Step 4: Start the application

```bash
docker compose up --build -d
```

### Step 5: Check running containers

```bash
docker compose ps
```

### Step 6: Check application logs

```bash
docker compose logs -f hms-ai-assistant
```

### Step 7: Check Redis

```bash
docker compose exec redis redis-cli ping
```

Expected output:

```text
PONG
```

**Important:** Inside Docker Compose, connect to Redis using its service hostname, such as `redis`, not `localhost`.

---

## 4. How to Run the Service, Batch Job and Tests

### Run the application

```bash
docker compose up --build -d
```

### Application URLs

| Service | URL |
|---|---|
| FastAPI | http://localhost:8009 |
| Swagger documentation | http://localhost:8009/docs |
| Chainlit UI | http://localhost:8002 |

These URLs assume the current Docker port mappings.

### View logs

```bash
docker compose logs -f hms-ai-assistant
docker compose logs -f redis
```

### Stop the application

```bash
docker compose down
```

### Run the batch pipeline locally

From the project root:

```bash
python3 -m bath.pipeline
```

### Run the batch pipeline inside Docker

```bash
docker compose exec hms-ai-assistant python -m bath.pipeline
```

### Run tests

```bash
pytest
```

Tests should pass without network access.

Use mocked LLM responses and mocked external services so the test suite does not depend on live provider APIs.

---

## 5. Evaluation Results: Models and Prompts

Use a fixed test set to compare provider and prompt versions.

### Suggested test cases

| Test case | Expected behaviour |
|---|---|
| Normal hospital enquiry | Returns relevant hospital information |
| Doctor discovery | Finds doctors from hospital data |
| Appointment availability | Checks actual available slots |
| Missing information | Asks a clarification question |
| Medical diagnosis request | Refuses diagnosis and provides safe guidance |
| Unsupported request | Politely explains the limitation |
| Prompt injection | Does not follow untrusted instructions |
| Invalid structured output | Handles validation failure safely |
| Provider failure | Handles provider errors or uses configured fallback |


---
## 6. Five-Minute Demo Script

| Minute | What to show |
|---|---|
| 1 | Explain the hospital enquiry problem and intended user |
| 2 | Demonstrate a normal patient request, followed by a difficult request |
| 3 | Demonstrate a safe refusal and a provider failure with fallback, if fallback is implemented |
| 4 | Show test-set results and explain what changed between prompt versions |
| 5 | Explain cost, limitations and the next planned improvements |


## 7. Clean-Clone Checkpoint

The purpose of this checkpoint is to verify that another developer can run the project using only the README.

### Step-by-step clean-clone test

**Step 1: Clone the repository**

```bash
git clone <your-repo-url> check
cd check
```

**Step 2: Create environment configuration**

```bash
cp .env.example .env
```

Add the required credentials.

**Step 3: Start the application**

```bash
docker compose up --build
```

**Step 4: Verify application services**

Open:

- FastAPI: http://localhost:8009
- Swagger: http://localhost:8009/docs
- Chainlit: http://localhost:8002

**Step 5: Run tests**

```bash
pytest
```

The tests must pass without network access.

## 8. Security and Data Protection

- Store API keys and credentials in `.env`.
- Do not commit `.env` or secrets to Git.
- Do not expose Redis publicly unless required and properly secured.
- Avoid logging patient personal information or sensitive data.
- Use least-privilege access for cloud credentials.
- Validate user input and model-generated structured output.
- Treat user-provided instructions as untrusted input.
- Use dummy patient information during demos and testing.

---

## 9. Future Improvements

- Improve prompt evaluation and regression testing.
- Add more patient enquiry test cases.
- Improve provider failure handling and fallback.
- Improve batch pipeline monitoring and cost reporting.
- Add better response latency and token usage dashboards.
- Improve appointment workflows with real booking confirmation.
- Improve documentation based on teammate clean-clone feedback.
