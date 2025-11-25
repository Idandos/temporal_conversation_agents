from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from langserve import add_routes
from llm_gateway.modules.model import chain as llm_chain


app = FastAPI(
    title="LLM Gateway",
    version="1.0",
    description="A simple API server using Langchain's Runnable interfaces",
)

add_routes(
    app,
    llm_chain,
    path="/llm",
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="localhost", port=8001)
