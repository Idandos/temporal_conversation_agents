import pytest
from temporalio.testing import WorkflowEnvironment
from temporalio import activity
from temporalio.worker import Worker
from worker.workflows.conversation_workflow import ConversationWorkflow
from worker.activities.llm_activities import LLMCallActivity
from worker.activities.tool_activities import ToolCallActivity
from worker.activities.planning_activities import PlanningActivity

@pytest.mark.asyncio
async def test_conversation_workflow():
    @activity.defn(name="llm_call_activity")
    async def mock_llm_activity(messages: list, conversation_id: str) -> str:
        return "Mock AI Response"

    @activity.defn(name="planning_activity")
    async def mock_planning_activity(history: list) -> dict:
        return {"action": "call_llm"}

    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="conversation-task-queue",
            workflows=[ConversationWorkflow],
            activities=[
                mock_llm_activity,
                mock_planning_activity
            ]
        ) as worker:

            handle = await env.client.start_workflow(
                ConversationWorkflow.run,
                args=["test-user", "Hello"],
                id="test-conversation-id",
                task_queue="conversation-task-queue",
            )

            await handle.signal("NewMessage", {"role": "user", "content": "Hello"})
            
            # Wait a bit for processing (in time skipping mode this advances time)
            await env.sleep(1)
            
            history = await handle.query("GetHistory")
            assert len(history) >= 2 # User message + AI response
            assert history[0]["content"] == "Hello"
            
            await handle.signal(ConversationWorkflow.exit)
