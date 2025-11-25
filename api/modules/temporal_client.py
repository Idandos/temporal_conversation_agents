import os
from temporalio.client import Client

async def get_temporal_client() -> Client:
    temporal_address = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")
    return await Client.connect(temporal_address)
