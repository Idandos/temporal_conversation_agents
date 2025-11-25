import pytest
from worker.activities.tool_activities import ToolCallActivity
from worker.activities.planning_activities import PlanningActivity

@pytest.mark.asyncio
async def test_tool_activity():
    activity = ToolCallActivity()
    result = await activity.tool_call_activity("postgres_query", {})
    assert "Mock Postgres Result" in result

@pytest.mark.asyncio
async def test_planning_activity():
    activity = PlanningActivity()
    result = await activity.planning_activity([])
    assert result == {"action": "call_llm"}
