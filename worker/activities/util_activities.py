from temporalio import activity
from langserve import RemoteRunnable
from langchain_core.prompts import ChatPromptTemplate
from worker.config import config
import psycopg2

import json
import redis.asyncio as redis

class UtilActivities:
    def __init__(self):
        self.llm = RemoteRunnable(config.LLM_GATEWAY_URL)
        self.conn_url = config.POSTGRES_URL
        self.redis_client = redis.from_url(config.REDIS_URL)

    @activity.defn
    async def generate_conversation_title(self, messages: list, conversation_id: str) -> str:
        # 1. Generate Title
        prompt = ChatPromptTemplate.from_template("""
            Analyze the following conversation start:
            {history}
            
            Generate a short, concise title (max 5 words) for this conversation.
            Return ONLY the title.
        """)
        
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages[:5]]) # Use first few messages
        
        chain = prompt | self.llm
        response = await chain.ainvoke({"history": history_text})
        # RemoteRunnable returns the string content directly because the Gateway uses StrOutputParser
        title = response.strip().replace('"', '')
        
        # 2. Update DB
        conn = psycopg2.connect(self.conn_url)
        try:
            cur = conn.cursor()
            cur.execute("UPDATE conversations SET title = %s WHERE id = %s", (title, conversation_id))
            conn.commit()
        finally:
            conn.close()
            
        # 3. Publish update
        await self.redis_client.publish(
            f"conversation_{conversation_id}",
            json.dumps({
                "type": "title_update",
                "payload": {
                    "title": title
                }
            })
        )
            
        return title
