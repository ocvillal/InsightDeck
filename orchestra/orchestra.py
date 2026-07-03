import os, sys, json, re
from multiprocessing import Process, Pipe

# Add the parent directory to Python path to import all other folders
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)  # Insert at start of path

import os, sys, logging
from dotenv import load_dotenv
from langchain_ollama.chat_models import ChatOllama
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage

logger = logging.getLogger(__name__)

class Orchestra():
    def __init__(self, company_name, search_agent_method, num_slides=40, local=True, criteria_prompt="orchestra/criteria.txt", intent_prompt="orchestra/analyze_intent.txt", min_slide_score=8.0):
        """Initializes the Orchestra class for managing the presentation generation workflow.
        
        Args:
            company_name (str): Name of the company for the presentation.
            search_agent_method: Method to run the search agent.
            num_slides (int, optional): Number of slides to generate. Defaults to 40.
            local (bool, optional): Whether to use local LLM models. Defaults to True.
            criteria_prompt (str, optional): Path to the criteria prompt file. Defaults to "orchestra/criteria.txt".
            intent_prompt (str, optional): Path to the intent prompt file. Defaults to "orchestra/analyze_intent.txt".
            min_slide_score (float, optional): Minimum acceptable score for slides. Defaults to 8.0.
        """
        load_dotenv()
        self.company_name = company_name
        self.search = search_agent_method
        self.min_slide_score = min_slide_score
        self.api_key = os.getenv("OPENAI_API_KEY")
        #self.client = OpenAI(api_key=self.api_key)
        self.num_slides = num_slides
        if local:
            self.initialize_checker_local()
        else:
            self.initialize_checker_gpt()

        with open(criteria_prompt, "r", encoding="utf-8") as f:
            self.criteria = f.read()
        with open(intent_prompt, "r", encoding="utf-8") as f:
            self.intent = f.read()


    # TODO: For future use when Orchestrator uses api-like calls and talks to each agent as a whole class
    def create_agent(self, program):
        """
        Unused currently.
        """
        parent_conn, child_conn = Pipe()
        agent = Process(target=program, args=(child_conn,))
        agent.start()
        return (agent, parent_conn) 
    
    
    def initialize_checker_local(self, m="gemma3:4b"):
        """Initializes a local LLM model for checking and validation.
        
        Args:
            m (str, optional): Model name to use. Defaults to "gemma3:4b".
        """
        self.checker = ChatOllama(model=m)
    
    def initialize_checker_gpt(self, m="gpt-4o-mini"):
        """Initializes a GPT model for checking and validation.
        
        Args:
            m (str, optional): Model name to use. Defaults to "gpt-4o-mini".
        """
        self.checker = ChatOpenAI(model=m)
        
    def grounding_prompt(self, slide):
        """Based on a slide that's given, first guesses what query was given to SearchAgent to produce the slide, then queries the SearchAgent with this
        deduced query. The SearchAgent response to the deduced query is then used to critique the slide.
        
        Args:
            slide (dict): The slide data to analyze.
            
        Returns:
            str: Contextual information for the slide analysis.
        """
        prompt = [
            SystemMessage(content=self.intent), 
            HumanMessage(content=str(slide))]
        query = self.checker.invoke(prompt).content
        context = self.search.invoke({"prompt": query, "force_query": True})
        return context
        
    # Wrapper to make complete_critique invokeable
    def complete_critique_wrapper(self):
        """Creates a tool for critiquing the entire presentation json.
        
        Returns:
            function: A tool that critiques the presentation and returns scores and feedback.
        """
        @tool(description="Given an entire json of the format {company_name}_slide_info.json, returns a complete critique on each slide provided in that json file.")
        def complete_critique(json_path):
            total_score = 0
            critiques = dict() # Initialize dictionary of critiques. Keyed by slide title, output is a list of metrics + score
            with open(json_path, "r") as f:
                js = json.load(f)
            for slide in js['slides']:
                retry = True
                while retry: # While loop just in case llm output processing fails. Errors typically occur because the llm formatted its output incorrectly.
                    # Get context to critique slide with
                    context = self.grounding_prompt(slide)
                    result = self.critique_slide(slide, context)
                    result = result.split("\n")
                    try:
                        result = [item[item.index(":")+1:].strip() for item in result if item.strip() != ""]
                        
                        logger.warning(f"Critiqued {slide}")
                        
                        if len(result) < 5:
                            logger.warning(f"Error parsing critique.")
                            logger.warning(f"Raw critique output: {result}")
                            logger.warning(f"Invalid critique format: expected 5 items, got {len(result)}")
                            logger.warning(f"Retrying critique generation for slide {slide['title']}...")
                            continue
                        
                        # Process the llm output into a structured dictionary format for the Parser agent to work with
                        score = re.findall("[0-9][.]*[0-9]*/10", result[4]) # retrieve score. It's supposed to be in the 5th line of the llm output
                        score = score[0].split("/") # get num
                        score = float(score[0])
                        total_score += score # This variable keeps track of the average score that all the slides are receiving. Is used in the orchestration process.
                        if score < self.min_slide_score: # Not hardcode this so much later
                            critiques[slide['title']] = dict()
                            critiques[slide['title']]['Accuracy'] = result[0]
                            critiques[slide['title']]['Hallucinations'] = result[1]
                            critiques[slide['title']]['Substance'] = result[2]
                            critiques[slide['title']]['Wordiness'] = result[3]
                            critiques[slide['title']]['Score'] = result[4]
                        retry = False
                    except (ValueError, IndexError) as e:
                        print(str(e))
            
            return total_score/len(js['slides']), critiques
        
        return complete_critique


    def critique_slide(self, slide_json, context):
        """Critiques a single slide using the criteria prompt and context.
        
        Args:
            slide_json (dict): The slide data to critique.
            context (str): Contextual information about the slide.
            
        Returns:
            str: Critique of the slide including scores and feedback.
        """
        prompt = [
            SystemMessage(content=self.criteria.format(slide_json['title'], self.company_name, context)), 
            HumanMessage(content=str(slide_json))]
        return self.checker.invoke(prompt).content
    
    
    def prompt_testing(self, sys_message, prompt_message):
        """
        Testing tool to make sure llm is working.
        """
        prompt = [SystemMessage(content=sys_message), HumanMessage(content=prompt_message)]
        return self.checker.invoke(prompt)
    

    def ask_for_slide_titles(self):
        """Generates a list of slide titles for the presentation.
        
        Returns:
            list: List of slide titles, with the first title being the company name.
        """
        full_prompt = (
            f"You are an finance and data analyst. You were given the task to create an initial public offering (IPO) presentation for {self.company_name}."
            f"Create a list of {self.num_slides} slide titles that should be included in the presentation. Only include the titles, no other text."
            f"The presentation should be well structured from beginning to end."
            f"Each title should be written on its own line. It should be based on real public IPO presentations that have already been created."
            f"The first slide should just be the company name. Do not say 'IPO Presentation' or anything similar."
            f"The output should a numbered list of the slide titles. There should always be a number, a period, and a space per item in the list."
            f"Assume that this presentation will not be edited so do not include slides that require information that a human would have to manually"
            f"put in like contact information, presenters, or personal information."
        )
        prompt = [SystemMessage(content=""), HumanMessage(content=full_prompt)]
        response = self.checker.invoke(prompt).content

        raw_titles = response.split("\n")
        clean_titles = [title[title.find('.')+2:].strip() for title in raw_titles if title.strip()] # Remove number, period, and space in beginning
        # self.slide_titles = [slide_title.strip() for slide_title in raw_titles if slide_title.strip()]
        self.slide_titles = clean_titles
        self.slide_titles[0] = self.company_name
        return self.slide_titles
   
    
    def validate_reasoning_logic(self, slide_title, log_path=""):
        """
        Not in use. Will likely use this later for holistic critique.
        """
        with open(log_path, "r") as f:
            contents = f.read()
            
            slide_steps = contents.split("&&&&&&&&&&&&&&&&&&&&&&&&&&&&&")
            # Pulls content from logs related to one specific slide
            slide_steps = [step for step in slide_steps if "{" + slide_title + "}" in re.findall("{.*}", step)]
            
            print(slide_steps)
    
    
def test():
    orch = Orchestra("Tesla", num_slides=10, local=False)
    # r = orch.prompt_testing("Make sure that in your response every other word is 'pbbblt'", "Create a haiku about Dave and Busters")
    print(orch.complete_critique("last_outputs/ex.json"))

if __name__ == "__main__":
    test()