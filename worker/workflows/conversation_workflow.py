import asyncio
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

# Import activity definitions (for type hints/names, though we use string names in calls)
# In a real app, we might use shared definitions.

@workflow.defn
class ConversationWorkflow:
    def __init__(self):
        self.messages = []
        self.queue = asyncio.Queue()
        self._exit = False

    @workflow.run
    async def run(self, user_id: str, initial_message: str) -> list:
        workflow.logger.info(f"Workflow started for user {user_id}")
        
        # Initialize with the first message
        self.messages = [
            {
                "role": "user", 
                "content": initial_message, 
                "timestamp": workflow.now().isoformat()
            }
        ]
        
        # Trigger initial processing
        await self.process_queue()
        
        while not self._exit:
            await workflow.wait_condition(lambda: not self.queue.empty() or self._exit)
            
            if self._exit and self.queue.empty():
                break
            
            # Process new messages from the queue
            while not self.queue.empty():
                message = await self.queue.get()
                # Ensure timestamp is present
                if "timestamp" not in message:
                    message["timestamp"] = workflow.now().isoformat()
                self.messages.append(message)
                
            await self.process_queue()

        return self.messages

    async def process_queue(self):
        while True:
            # Check if we have unprocessed messages in the queue
            if not self.queue.empty():
                new_message = self.queue.get_nowait()
                self.messages.append(new_message)
            
            # Check if the last message is from the user or a tool, if so, we need to respond
            if self.messages and self.messages[-1]["role"] in ["user", "tool"]:
                # 1. Planning (Placeholder)
                plan = await workflow.execute_activity(
                    "planning_activity",
                    self.messages,
                    start_to_close_timeout=timedelta(seconds=10),
                    retry_policy=RetryPolicy(maximum_attempts=3)
                )
                
                # 2. Execution based on plan
                if plan.get("action") == "call_llm":
                    # We use the workflow ID as conversation_id
                    conversation_id = workflow.info().workflow_id
                    response_content = await workflow.execute_activity(
                        "llm_call_activity",
                        args=[self.messages, conversation_id],
                        start_to_close_timeout=timedelta(minutes=2),
                        retry_policy=RetryPolicy(maximum_attempts=3)
                    )
                    # Add AI response to history
                    self.messages.append({
                        "role": "ai", 
                        "content": response_content,
                        "timestamp": workflow.now().isoformat()
                    })
                
                elif plan.get("action") == "call_tool":
                    tool_name = plan.get("tool_name")
                    tool_args = plan.get("tool_args", {})
                    
                    tool_output = await workflow.execute_activity(
                        "tool_call_activity",
                        args=[tool_name, tool_args],
                        start_to_close_timeout=timedelta(seconds=30),
                        retry_policy=RetryPolicy(maximum_attempts=3)
                    )
                    
                    # Add tool output to history
                    self.messages.append({
                        "role": "tool",
                        "content": tool_output,
                        "timestamp": workflow.now().isoformat()
                    })
                    
                    # Loop back to process_queue to let the planner/LLM see the tool output
                    # The while True loop will continue, and we'll check the queue (empty) 
                    # and then hit the "last message is user OR tool" check logic.
                    # Wait, we need to ensure we re-enter the planning phase.
                    # The condition `if self.messages and self.messages[-1]["role"] == "user":` needs to be broader.
                    continue

            else:
                # No more messages to process or last message was AI
                # If the last message was "tool", we SHOULD continue to planning.
                if self.messages and self.messages[-1]["role"] == "tool":
                     # Go back to planning
                     continue
                break

    @workflow.signal(name="NewMessage")
    async def add_message(self, message: dict):
        if "timestamp" not in message:
            message["timestamp"] = workflow.now().isoformat()
        self.messages.append(message)
        await self.queue.put(message)

    @workflow.query(name="GetHistory")
    def get_history(self) -> list:
        return self.messages

    @workflow.signal
    def exit(self):
        self._exit = True
