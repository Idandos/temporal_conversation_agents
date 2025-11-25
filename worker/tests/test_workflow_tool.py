import pytest
from temporalio.testing import WorkflowEnvironment
from temporalio import activity
from temporalio.worker import Worker
from worker.workflows.conversation_workflow import ConversationWorkflow

@pytest.mark.asyncio
async def test_conversation_workflow_with_tool():
    @activity.defn(name="llm_call_activity")
    async def mock_llm_activity(messages: list, conversation_id: str) -> str:
        return "Final Answer"

    @activity.defn(name="planning_activity")
    async def mock_planning_activity(history: list) -> dict:
        # If the last message is from user, call tool
        if history[-1]["role"] == "user":
            return {
                "action": "call_tool",
                "tool_name": "mock_tool",
                "tool_args": {"arg": "value"}
            }
        # If the last message is from tool, call LLM
        elif history[-1]["role"] == "tool":
            return {"action": "call_llm"}
        return {"action": "call_llm"}

    @activity.defn(name="tool_call_activity")
    async def mock_tool_activity(tool_name: str, tool_args: dict) -> str:
        return "Tool Result"

    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client,
            task_queue="conversation-task-queue",
            workflows=[ConversationWorkflow],
            activities=[
                mock_llm_activity,
                mock_planning_activity,
                mock_tool_activity
            ]
        ) as worker:

            handle = await env.client.start_workflow(
                ConversationWorkflow.run,
                args=["test-user", "Hello"],
                id="test-conversation-id-tool",
                task_queue="conversation-task-queue",
            )

            # The workflow starts with "Hello" from user.
            # 1. process_queue -> planning -> call_tool
            # 2. tool_call_activity -> "Tool Result"
            # 3. loop back -> planning -> call_llm
            # 4. llm_call_activity -> "Final Answer"
            
            # Wait for processing
            await env.sleep(2)
            
            history = await handle.query("GetHistory")
            
            # Expected history:
            # 0: User "Hello"
            # 1: Tool "Tool Result"
            # 2: AI "Final Answer"
            
            assert len(history) >= 3
            assert history[0]["role"] == "user"
            assert history[1]["role"] == "tool"
            assert history[1]["content"] == "Tool Result"
            assert history[2]["role"] == "ai"
            assert history[2]["content"] == "Final Answer"
            
            await handle.signal(ConversationWorkflow.exit)
