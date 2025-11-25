import logging
import json
import redis.asyncio as redis
from temporalio import activity
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langserve import RemoteRunnable
from worker.config import config

class LLMCallActivity:
    def __init__(self):
        self.redis_client = redis.from_url(config.REDIS_URL)

    @activity.defn
    async def llm_call_activity(self, messages: list, conversation_id: str) -> str:
        logging.info(f"Starting LLM call for conversation {conversation_id}")
        
        # Convert dict messages back to LangChain message objects if needed
        # Or assume the Gateway handles dicts (LangServe usually does)
        
        llm = RemoteRunnable(config.LLM_GATEWAY_URL)
        full_response = ""
        
        try:
            async for chunk in llm.astream({"messages": messages}):
                if isinstance(chunk, str):
                    content = chunk
                else:
                    content = chunk.content
                full_response += content
                
                # Publish to Redis for WebSocket streaming
                await self.redis_client.publish(
                    f"conversation_{conversation_id}", 
                    json.dumps({"type": "token", "content": content})
                )
        except Exception as e:
            logging.error(f"Error during LLM stream: {e}")
            raise e

        logging.info(f"LLM call completed for {conversation_id}")
        return full_response
