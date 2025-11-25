import logging
import json
from temporalio import activity
from langserve import RemoteRunnable
from worker.config import config
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

class PlanningActivity:
    @activity.defn
    async def planning_activity(self, history: list) -> dict:
        logging.info("Executing planning activity")
        
        llm = RemoteRunnable(config.LLM_GATEWAY_URL)
        
        # Construct prompt for planning
        system_prompt = """You are a helpful AI assistant with access to tools.
Your goal is to decide the next best action based on the conversation history.
Available tools:
- postgres_query: Execute a read-only SQL query on the database.

Output a JSON object with the following structure:
{
    "action": "call_tool" | "call_llm",
    "tool_name": "postgres_query" (if action is call_tool),
    "tool_args": { ... } (if action is call_tool),
    "thought": "Reasoning for the decision"
}
If the user asks a question that requires database access, choose "call_tool".
If the user just wants to chat, choose "call_llm".
"""
        
        messages = [SystemMessage(content=system_prompt)]
        for msg in history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "ai":
                messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "tool":
                messages.append(SystemMessage(content=f"Tool output: {msg['content']}"))

        try:
            response = await llm.ainvoke({"messages": messages})
            content = response.content if hasattr(response, 'content') else str(response)
            
            # Clean up potential markdown code blocks
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            plan = json.loads(content)
            logging.info(f"Plan generated: {plan}")
            return plan
        except Exception as e:
            logging.error(f"Planning failed: {e}")
            # Fallback to simple chat
            return {"action": "call_llm"}
