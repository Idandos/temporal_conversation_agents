from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.modules.endpoints import router as api_router
from api.modules.websocket import websocket_endpoint

app = FastAPI(title="Temporal Conversation Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.add_api_websocket_route("/ws/{conversation_id}", websocket_endpoint)
