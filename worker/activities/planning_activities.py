import logging
from temporalio import activity

class PlanningActivity:
    @activity.defn
    async def planning_activity(self, history: list) -> dict:
        logging.info("Executing planning activity")
        
        # Placeholder logic: Always decide to call LLM
        # In the future, this will use CrewAI to decide next steps
        return {"action": "call_llm"}
