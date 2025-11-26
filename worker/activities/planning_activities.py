from temporalio import activity
from crewai import Agent, Task, Crew, Process, LLM
import os
import json
from worker.config import config
import redis.asyncio as redis

class PlanningActivity:
    def __init__(self):
        # Initialize LLM for CrewAI
        # Using CrewAI's native LLM class
        self.llm = LLM(
            model="gpt-4",
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url="https://api.openai.com/v1"
        )
        self.redis_client = redis.from_url(config.REDIS_URL)

    @activity.defn
    async def planning_activity(self, messages: list, conversation_id: str) -> dict:
        """
        Analyzes the conversation history and decides the next step.
        Returns a dict: {"action": "tool_call" | "respond", "tool_name": str, "tool_args": dict, "reasoning": str}
        """
        activity.logger.info("Starting Planning Activity")
        
        # Publish "Thinking" state
        await self.redis_client.publish(
            f"conversation_{conversation_id}",
            json.dumps({
                "type": "reasoning",
                "payload": {
                    "step": "Planning",
                    "details": "Analyzing conversation history..."
                }
            })
        )
        
        # 1. Format history for the agent
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
        
        # 2. Define the Planner Agent
        planner = Agent(
            role='Conversation Planner',
            goal='Determine the best next step for the conversation.',
            backstory='You are an expert orchestrator. You decide if we need to query a database or just reply to the user.',
            verbose=True,
            allow_delegation=False,
            llm=self.llm
        )

        # 3. Define the Task
        # We want a structured output. 
        # Since CrewAI doesn't strictly enforce JSON output easily without tools, 
        # we will prompt it to return a specific JSON format.
        task_description = f"""
        Analyze the following conversation history:
        {history_text}

        Available Tools:
        - PostgresQuery: Use this to answer questions about data (users, jobs, etc).
        
        Decide the next step.
        If the user asks a question that requires data, choose 'tool_call' with 'PostgresQuery'.
        If the user just says hello or asks a general question, choose 'respond'.
        
        You MUST return a valid JSON object with the following structure:
        {{
            "action": "tool_call" or "respond",
            "tool_name": "PostgresQuery" (only if action is tool_call),
            "tool_args": {{ "query": "..." }} (if action is tool_call, provide a natural language description of what to query),
            "reasoning": "Your reasoning here"
        }}
        """

        planning_task = Task(
            description=task_description,
            agent=planner,
            expected_output="A JSON object describing the next action."
        )

        # 4. Run the Crew
        crew = Crew(
            agents=[planner],
            tasks=[planning_task],
            verbose=True,
            process=Process.sequential
        )

        result = crew.kickoff()
        activity.logger.info(f"Raw Plan Result: {result}")
        
        # 5. Parse Result
        try:
            # Clean up potential markdown code blocks
            cleaned_result = str(result).replace("```json", "").replace("```", "").strip()
            plan = json.loads(cleaned_result)
        except Exception as e:
            activity.logger.error(f"Failed to parse plan: {result}. Error: {e}")
            # Fallback to respond
            plan = {
                "action": "respond",
                "reasoning": "Failed to parse plan, defaulting to response."
            }

        # Publish reasoning result
        # Publish reasoning result
        details = f"Decided to {plan.get('action')} ({plan.get('reasoning')})"
        if plan.get("action") == "tool_call":
            details += f" using {plan.get('tool_name')} with args {plan.get('tool_args')}"

        await self.redis_client.publish(
            f"conversation_{conversation_id}",
            json.dumps({
                "type": "reasoning",
                "payload": {
                    "step": "Decision",
                    "details": details
                }
            })
        )

        return plan
