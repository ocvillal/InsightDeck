from langchain_ollama.chat_models import ChatOllama
from Utilities.PromptUtils import PromptUtils

class PlannerAgent:
    def __init__(self):
        self.llm = ChatOllama(model="gemma3:4b")

    def run(self, slide_name):
        prompt_util = PromptUtils(slide_name)
        prompt = prompt_util.get_planner_prompt()
        response = self.llm.invoke(prompt)
        return response.content
