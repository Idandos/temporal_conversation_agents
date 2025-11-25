from typing import Any, Dict, List, Union

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langchain_core.messages import BaseMessage
from langchain_core.language_models import BaseChatModel

def _get_model(config: RunnableConfig) -> BaseChatModel:
    """Get the model based on configuration."""
    configuration = config.get("configurable", {})
    model_name = configuration.get("model", "gpt-3.5-turbo")
    provider = configuration.get("provider", None)

    # Infer provider from model name if not specified
    if not provider:
        if model_name.startswith("gemini"):
            provider = "google"
        else:
            provider = "openai"

    if provider == "google":
        return ChatGoogleGenerativeAI(model=model_name)
    else:
        return ChatOpenAI(model=model_name)

from typing import Any, Dict, List, Union, AsyncIterator

# ... imports ...

async def _get_chain(input_dict: Dict[str, Any], config: RunnableConfig) -> AsyncIterator[str]:
    """
    Create a chain dynamically based on input.
    Supports both 'topic' (simple prompt) and 'messages' (chat history).
    """
    model = _get_model(config)
    
    if "messages" in input_dict:
        # Chat mode
        prompt = ChatPromptTemplate.from_messages([
            MessagesPlaceholder(variable_name="messages")
        ])
    else:
        # Simple prompt mode (legacy support)
        prompt = ChatPromptTemplate.from_template("{topic}")
    
    chain = prompt | model | StrOutputParser()
    async for chunk in chain.astream(input_dict, config):
        yield chunk

# Expose as a RunnableLambda to allow runtime configuration
chain = RunnableLambda(_get_chain)
