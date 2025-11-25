import asyncio
import logging
from temporalio.client import Client
from temporalio.worker import Worker
from worker.config import config
from worker.workflows.conversation_workflow import ConversationWorkflow
from worker.activities.llm_activities import LLMCallActivity
from worker.activities.tool_activities import ToolCallActivity
from worker.activities.planning_activities import PlanningActivity

logging.basicConfig(level=logging.INFO)

async def main():
    logging.info("Starting Temporal Worker...")
    client = await Client.connect(config.TEMPORAL_ADDRESS)

    # Initialize Activities
    llm_activity = LLMCallActivity()
    tool_activity = ToolCallActivity()
    planning_activity = PlanningActivity()

    worker = Worker(
        client,
        task_queue=config.TASK_QUEUE,
        workflows=[ConversationWorkflow],
        activities=[
            llm_activity.llm_call_activity,
            tool_activity.tool_call_activity,
            planning_activity.planning_activity
        ],
    )

    logging.info(f"Worker listening on {config.TASK_QUEUE}")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())
