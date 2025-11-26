from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.modules.endpoints import router as api_router
from api.modules.websocket import websocket_endpoint

from api.modules.db import init_db

app = FastAPI(title="Temporal Conversation Agent API")

@app.on_event("startup")
def on_startup():
    init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.add_api_websocket_route("/ws/{conversation_id}", websocket_endpoint)
