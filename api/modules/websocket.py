import os
import json
import asyncio
from fastapi import WebSocket, WebSocketDisconnect
import redis.asyncio as redis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    await websocket.accept()
    r = redis.from_url(REDIS_URL)
    pubsub = r.pubsub()
    await pubsub.subscribe(f"conversation_{conversation_id}")

    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True)
            if message:
                # Assuming message['data'] is bytes, decode it
                data = message['data'].decode('utf-8')
                # Construct the JSON message structure expected by the client
                # For Phase 2, we assume raw text is being published for now, 
                # or we can wrap it here.
                # Let's wrap it in the 'token' format from the spec.
                # Parse the inner JSON content from Redis
                try:
                    inner_data = json.loads(data)
                    # We expect inner_data to be {"type": "token", "content": "..."}
                    if isinstance(inner_data, dict) and "type" in inner_data:
                        # If the message already has a type (e.g. reasoning, tool, error), pass it through
                        payload = inner_data
                    elif isinstance(inner_data, dict) and "content" in inner_data:
                        content = inner_data["content"]
                        payload = {
                            "type": "token",
                            "payload": {
                                "content": content,
                                "index": 0
                            }
                        }
                    else:
                        # If it's not the expected JSON structure, treat raw data as content
                        # This handles cases where we might publish raw strings
                        payload = {
                            "type": "token",
                            "payload": {
                                "content": data,
                                "index": 0
                            }
                        }
                except json.JSONDecodeError:
                    # It was a raw string
                    payload = {
                        "type": "token",
                        "payload": {
                            "content": data,
                            "index": 0
                        }
                    }
                
                await websocket.send_json(payload)
            await asyncio.sleep(0.01)
    except WebSocketDisconnect:
        print(f"Client disconnected from conversation {conversation_id}")
    finally:
        await pubsub.unsubscribe(f"conversation_{conversation_id}")
        await r.close()
