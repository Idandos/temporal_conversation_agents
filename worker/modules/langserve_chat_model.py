from typing import Any, List, Optional
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.outputs import ChatResult, ChatGeneration
from langserve import RemoteRunnable

class LangServeChatModel(BaseChatModel):
    url: str
    runnable: Any = None
    model_name: str = "langserve-model"
    temperature: float = 0.7

    def __init__(self, url: str, **kwargs):
        super().__init__(url=url, **kwargs)
        self.runnable = RemoteRunnable(url)
        self.model_name = kwargs.get("model_name", "langserve-model")
        self.temperature = kwargs.get("temperature", 0.7)

    @property
    def _llm_type(self) -> str:
        return "langserve-chat"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        input_dict = {"messages": messages}
        
        # Pass stop sequences via config if supported by the remote chain
        config = {}
        if stop:
            config["configurable"] = {"stop": stop}
        
        # We can also pass other kwargs to configurable if needed
        if kwargs:
            if "configurable" not in config:
                config["configurable"] = {}
            config["configurable"].update(kwargs)

        try:
            response = self.runnable.invoke(input_dict, config=config)
        except Exception as e:
            # Fallback or re-raise
            raise e

        if isinstance(response, str):
            content = response
        elif hasattr(response, "content"):
            content = response.content
        else:
            content = str(response)
            
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])
