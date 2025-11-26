```mermaid
graph TD
    User[User] --> Client[Browser / Debug Client]
    
    subgraph "API Layer"
        FastAPI[FastAPI Server]
        WS[WebSocket Endpoint]
        REST[REST Endpoint]
    end
    
    Client -- "1. Send Message (REST/WS)" --> REST
    Client <-- "9. Stream Tokens (WS)" --> WS
    
    subgraph "Infrastructure"
        Redis[(Redis Pub/Sub)]
        Temporal[Temporal Server]
        Postgres[(Postgres DB)]
    end
    
    REST -- "2. Signal Workflow" --> Temporal
    WS -- "Subscribe" --> Redis
    
    subgraph "Worker Layer"
        Worker[Temporal Worker]
        Workflow[Conversation Workflow]
        PlanAct[Planning Activity]
        LLMAct[LLM Call Activity]
        ToolAct[Tool Activity]
    end
    
    Temporal -- "3. Schedule Task" --> Worker
    Worker --> Workflow
    Workflow --> PlanAct
    Workflow --> LLMAct
    Workflow --> ToolAct
    
    subgraph "Internal Services"
        Gateway[LLM Gateway - LangServe]
    end
    
    PlanAct -- "4. Reason" --> Gateway
    PlanAct -- "Reasoning Stream" --> Redis
    LLMAct -- "5. Generate" --> Gateway
    LLMAct -- "7. Publish Tokens" --> Redis
    ToolAct -- "Execute" --> Postgres
    ToolAct -- "Reasoning Stream" --> Redis
    
    subgraph "External / Monitoring"
        OpenAI[External LLM e.g. GPT-4]
        LangFuse[LangFuse]
    end
    
    Gateway -- "6. Call LLM" --> OpenAI
    Gateway -- "Trace" --> LangFuse
```