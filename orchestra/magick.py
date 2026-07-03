import os, sys, logging, json, time
from datetime import datetime
from collections import Counter

# Adjust sys.path to enable module imports
sys.path.append(os.getcwd())

"""Configure logging for the entire workflow."""
logging.basicConfig(
    level=logging.WARN,  # Set minimum level to WARN. No log messages other than those with level warn or higher will show in insightdeck.log
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler("insightdeck.log", encoding='utf-8'),
        #logging.StreamHandler()  # to print to console if we want
    ]
)

# Initialize logging
logger = logging.getLogger(__name__)

from langchain_ollama.chat_models import ChatOllama
from langchain.tools import tool
from langchain_openai import ChatOpenAI

from Utilities.VectorDBManager import VectorDBManager

# Agent imports
from .orchestra import Orchestra
from slide_gen import gen
from Agents.Search_agent import SearchAgent
from Parser.Agents import Parser_agent


def clear_print(item):
    """Prints an item surrounded by separator lines for better visibility in logs.
    
    Args:
        item: The item to be printed.
    """
    print("&&&&&&&&&&&&&&&")
    print(item)
    print("&&&&&&&&&&&&&&&")


class Magick():
    def __init__(self, company_name, num_slides, local, criteria_prompt, intent_prompt, min_slide_score, search_agent_run_method, eval_dir="orchestra/evals"):
        """Initializes the Magick class for presentation generation orchestration.
        
        Args:
            company_name (str): Name of the company for the presentation.
            num_slides (int): Number of slides to generate.
            local (bool): Whether to use local LLM models.
            criteria_prompt (str): Path to the criteria prompt file.
            intent_prompt (str): Path to the intent prompt file.
            min_slide_score (float): Minimum acceptable score for slides.
            search_agent_run_method: Method to run the search agent.
            eval_dir (str, optional): Directory for evaluation files. Defaults to "orchestra/evals".
        """
        self.pres_json_path = f"{company_name}_slide_info.json"
        self.current_critiques = dict()
        self.complete = False
        self.eval_dir = eval_dir

        self.company_name = company_name
        self.min_slide_score = min_slide_score
        self.num_slides = num_slides
        self.search_agent = search_agent_run_method

        if local:
            self.initialize_checker_local()
        else:
            self.initialize_checker_gpt()

        with open(criteria_prompt, "r", encoding="utf-8") as f:
            self.criteria = f.read()
        with open(intent_prompt, "r", encoding="utf-8") as f:
            self.intent = f.read()

        # Initialize local LLM and bind tools
        self.llm = ChatOllama(model="llama3.2:1b")

    def set_tools(self, functions):
        """Sets the available tools for the LLM to use.
        
        Args:
            functions (list): List of tool functions to be bound to the LLM.
        """
        self.tools = functions
        self.llm = self.llm.bind_tools(self.tools)

    def status_check(self):
        """Creates a tool for analyzing the current state of the presentation generation process.
        
        Returns:
            function: A tool that analyzes the current state and determines next steps.
        """
        @tool(description="Internally analyzes critique based on the current json and determines whether the presentation creation process is complete.")
        def think_about_status(current_state):
            # Load and format thinking prompt
            with open("orchestra/ponder.txt", "r", encoding="utf-8") as f:
                prompt = f.read()
            critique_step = current_state["last_critique"]
            last_critique_step = critique_step[0]
            last_critique = critique_step[1]
            formatted_prompt = prompt.format(
                steps=current_state["steps"],
                tool_call_history=current_state["tool_call_history"],
                lc=last_critique,
                lc_step=last_critique_step,
                percent_complete=current_state["percent_complete"]
            )
            
            # Get analysis from gemma 3
            messages = [
                {"role": "system", "content": "You are an AI system analyzing the state of a presentation generation process. Provide a brief, focused analysis and clear next step."},
                {"role": "user", "content": formatted_prompt}
            ]
            
            response = self.checker.invoke(messages)
            return response.content
        
        return think_about_status
    
    def verify_slides(self, slide_titles):
        """Interactive function to verify and edit slide titles before generation.
        
        Args:
            slide_titles (list): List of proposed slide titles.
            
        Returns:
            list: Final list of verified slide titles.
        """
        user_input = "1"
        while user_input[0] != "done":
            os.system("cls")
            print("Hello! Welcome to the InsightDeck creation process. Before we create your presentation, please review these pre-generated slide topics")
            for i in range(len(slide_titles)):
                print(f"{i+1}: {slide_titles[i]}")
            user_input = input("If these look good to you, please enter done. Otherwise, type in one of these two commands:\nAdd: add {slide number} {new slide name}\nDelete: delete {slide number}\nExample: add 7 Gross Revenue FY 2024\nExample: delete 3\n> ")
            user_input = user_input.split()
            try:
                if user_input[0] == "done":
                    print("Starting process...")
                    time.sleep(0.5)
                elif user_input[0] == "delete":
                    slide_number = int(user_input[1])
                    delete = slide_titles.pop(slide_number-1)
                    print(f"Deleting slide: {delete}...")
                elif user_input[0] == "add":
                    if int(user_input[1]) < 1:
                        raise ValueError
                    slide_name = " ".join(user_input[2:])
                    slide_number = int(user_input[1])
                    slide_titles.insert(slide_number-1, slide_name)
                    if slide_number > len(slide_titles):
                        print(f"Adding slide: {slide_name} to end of the list...")
                    else:
                        print(f"Adding slide: {slide_name} to position {slide_number}...")
                else:
                    print("Invalid input")
            except ValueError:
                print("Invalid value for the slide number")
            except IndexError:
                print("Invalid index to delete from slide titles")
            time.sleep(1)
        return slide_titles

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

    def process_to_tool(self, messages):
        """Outputs a tool call from the bound tools based on the state of the system.
        
        Args:
            messages (list): A list containing a system message and a human message.
            
        Returns:
            object: LLM response for langchain tool calls
        """
        return self.llm.invoke(messages)
    
    # returns responses based on queries from parser
    def process_queries(self, queries):
        """Processes search queries and returns gathered information.
        
        Args:
            queries (dict): A dictionary keyed by slide titles where the values are list of the queries requested for that slide title.
            
        Returns:
            info (dict): A dictionary keyed by slide titles where the values are lists of the outputs to the queries requested.
        """
        info = {}
        # For each slide title in queries, in our new dictionary create a similar entry with the same slide title. Then for each corresponding query, append a qu
        for title in queries.keys():
            info[title] = dict()
            for query in queries[title][:2]:
                # This code may look strange, so let me explain.
                # response = self.search_agent.invoke({"prompt": query}): this line will make SearchAgent invoke one of its tools (functions). However, not all of
                # SearchAgents tools return a string output. Some just collect information and store it in a file. If there was no string output, then this invokes
                # search agent again, but forces the query_tool tool call which should guarantee a string output.
                response = self.search_agent.invoke({"prompt": query})
                if not response.strip():
                    response = self.search_agent.invoke({"prompt": query, "force_query": True})
                if response.strip(): # else is purposely not used here. If there is a response from the 1-2 search agent calls, then we write it into the dictionary.
                    info[title][query] = response
        return info
    
    def orchestrator_eval(self, steps, tool_call_history, last_critique, percent_complete, system_thoughts):
        data = {
            "steps": steps,
            "tool_call_history": tool_call_history,
            "last_critique": last_critique,
            "percent_complete": percent_complete,
            "current_system_thoughts": system_thoughts
        }
        current_status_path = os.path.join(self.eval_dir, "current_status.json")
        
        if steps == 2:
            data["percent_complete_change_using_critique"] = []
            data["stats"] = {}
            with open(current_status_path, "w") as f:
                json.dump(data, f, indent=4, sort_keys=True)
        else:
            step_status_path = os.path.join(self.eval_dir, f"status_step_{steps}.json")
            with open(step_status_path, "w") as f:
                json.dump(data, f, indent=4, sort_keys=True)
            
            try:
                with open(current_status_path, "r") as f:
                    old_data = json.load(f)
            except FileNotFoundError:
                logger.warning(f"Current status file not found at {current_status_path}, creating new one")
                old_data = data
            
            if steps == last_critique[0]:
                old_data["percent_complete_change_using_critique"].append(data["percent_complete"] - old_data["percent_complete"])
            
            new_stats = dict(Counter(tool_call_history))
            data["stats"] = new_stats
            old_data.update(data)
            
            with open(current_status_path, "w") as f:
                json.dump(old_data, f, indent=4, sort_keys=True)


def main(company_name, slide_titles, min_completeness=70, min_steps=10):
    """Main function to orchestrate the presentation generation process.
    
    Args:
        company_name (str): Name of the company for the presentation.
        slide_titles (list): List of slide titles to generate.
    """
    logger.warning("Starting process")
    # Create evaluation directory with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    eval_dir = f"orchestra/evals/{company_name}_{timestamp}"
    os.makedirs(eval_dir, exist_ok=True)
    
    # Setting variables for process ----------------
    company_name = slide_titles[0]
    num_slides = len(slide_titles)
    local = True
    criteria = "orchestra/criteria.txt"
    intent = "orchestra/analyze_intent.txt"
    min_slide_score = 8.0
    if os.path.exists("chroma_index/seen_files.json"):
        with open("chroma_index/seen_files.json", "w") as f:
            f.write("[]")
    
    # Agent creation -------------------------------
    vector_db = VectorDBManager()
    search_agent = SearchAgent(
        company_name=company_name,
        vector_db=vector_db
    )
    search_agent_run = search_agent.run_wrapper()
    search_agent_run.invoke({"prompt": f"Get the latest SEC filing for {company_name} -> Call 'sec_tool'"})
    magick = Magick(company_name, num_slides, local, criteria, intent, min_slide_score, search_agent_run, eval_dir)
    orch = Orchestra(company_name, search_agent_run, num_slides, local, criteria, intent, min_slide_score)
    
    parser_agent = Parser_agent.ParserAgent(
        slide_titles=slide_titles,
        company_name=company_name,
    )
    
    # Bind tools -----------------------------------
    complete_critique = orch.complete_critique_wrapper()
    parser_tool = parser_agent.parser_driver_wrapper()
    think_about_status = magick.status_check()
    functions = [
            complete_critique,
            parser_tool,
            gen.generate_presentation,
            think_about_status,
        ]
    magick.set_tools(functions)
    
    # Set up for first run --------------------------
    if os.path.exists(f"{company_name}_slide_info.json"):
        with open(f"{company_name}_slide_info.json", "r", encoding="utf-8") as src:
            with open(f"{company_name}_slide_info_old.json", "w", encoding="utf-8") as dst:
                dst.write(src.read())
        # Delete the original file
        os.remove(f"{company_name}_slide_info.json")
    
    if not os.path.exists(f"{company_name}_slide_info.json"):
        slide_queries = parser_tool.invoke({"gather": True})
        info = magick.process_queries(slide_queries)
        parser_tool.invoke({"write_to_json": True, "query_data": info})

    # Setting prompts + including information about where the orchestrator is in the current process
    system_message = """
You are an AI orchestration agent responsible for coordinating the creation of a business presentation by selecting the appropriate tools at each step of the process. You have access to the following functions:

1. **complete_critique** – Critiques the current presentation JSON to identify improvements.
2. **parser_tool** – Edits the current_presentation_json using the most recent critique.
3. **think_about_status** – Reflects on the state of the process and updates system_thoughts.
4. **generate_presentation** – Generates the final presentation if the system is ready.

You must choose which function to call based on the current state of the program. Do not generate or summarize results; simply invoke the appropriate tool.
You can't just do generate_presentation. That's not the point. Part of the process includes gathering information as well, and if current_presentation_json is empty, that especially means you need to gather data and should call parser_tool.

-----------------------
Current state of the program:
current_presentation_json = {}  
current_step = {}  
tool_call_history = {}  
last_critique: step_created = {}, critique = {}  
system_thoughts = {}
percent_complete = {}%
-----------------------

- `current_presentation_json` is the draft of the presentation so far.
- `current_step` indicates which part of the iterative process we're in.
- `tool_call_history` logs previously invoked functions; more recent calls are at the end.
- `last_critique` stores the most recent feedback and the step it was created in.
- `system_thoughts` is a string representing the system's self-assessment of progress.
- `percent_confidence` is a measure (0–100%) of how close we are to a complete presentation.

As confidence approaches 100%, and critiques are low or resolved, begin favoring the `generate_presentation` function.
"""
    prompt = """
Use the current state to decide which function to invoke next. Call one of the bound tools directly, with any required arguments.
"""
    # State -------------------------------------
    steps = 1
    tool_call_history = ["parser_tool"]
    last_critique = (steps, dict())
    used_last_critique = True # Set to True after editing json using last critique. Set to False when a new critique is made
    percent_complete = 0
    system_thoughts = "blank"
    
    # Main process starting ---------------------
    while True:
        # First step: given the current state of the process, decide which tool call to make.
        with open(f"{company_name}_slide_info.json", "r", encoding="utf-8") as f:
            current_j = json.load(f)
        sys_message = system_message.format(current_j, steps, tool_call_history, last_critique[0], last_critique[1], system_thoughts, percent_complete)
        messages = [
            {"role": "system", "content": sys_message},
            {"role": "user", "content": prompt}
        ]
        response = magick.process_to_tool(messages)
        clear_print(f"Step: {steps}")

        # Based on the tool call decided by process_to_tool:
        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            clear_print(tool_call)
            logger.warning(f"Calling: {tool_call}")

            if tool_name == "complete_critique" or steps == 1:
                if used_last_critique:
                    # Critique: stores the newest critique and measured percent completeness in the state.
                    percent_complete, critique = complete_critique.invoke({"json_path": f"{company_name}_slide_info.json"})
                    percent_complete = percent_complete*10
                    last_critique = (steps, critique)
                    used_last_critique = False
            elif tool_name == "parser_driver":
                # Parser_driver: first asks parser_driver to look over the slide_info_json to see what to remove, edit, and add based on critiques.
                # magick processes the items Parser thinks should be added to the slide_info_json, then passes it to parser_tool to add into the json.
                if not used_last_critique:
                    add_items = parser_tool.invoke({"edit": True, "critiques": last_critique[1]})
                    info = magick.process_queries(add_items)
                    parser_tool.invoke({"write_to_json": True, "query_data": info})
            elif tool_name == "think_about_status":
                # Think about status: Based on the state of the system, generates system thoughts; additional context for the system to go off of.
                dct = {
                    "steps": steps,
                    "tool_call_history": tool_call_history,
                    "last_critique": last_critique,
                    "percent_complete": percent_complete
                }
                system_thoughts = think_about_status.invoke({"current_state": dct})
            elif tool_name == "generate_presentation":
                # Generate presentation: First, assuming that the percent completeness is greater than some threshold (default 70%) or a minimum number of steps have
                # occured, first parser_driver preps the slide_info_json by splitting up slides with a large amount of information, then the data is passed into
                # gen.generate_presentation to finish the process.
                if percent_complete >= min_completeness or steps > min_steps: # Percent complete is a number out of 100
                    parser_tool.invoke({"prep_slides_to_nihal": True})
                    with open(f"{company_name}_slide_info.json", "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if data["slides"][0]["title"] != company_name:
                        title_slide = {"title": "Tesla", "description": ""}
                        data["slides"].insert(0, title_slide)
                    gen.generate_presentation(data)              
                    logger.warning("Process complete")
                    return
                else:
                    print(f"Tool called generate presentation. Refusing due to process completeness being under {min_completeness}%")
            print(f"Process estimated completeness: {percent_complete:.2f}%")
            logger.warning(f"Process estimated completeness: {percent_complete:.2f}%")
            steps += 1
            tool_call_history.append(tool_name)
            magick.orchestrator_eval(steps, tool_call_history, last_critique, percent_complete, system_thoughts)

    

if __name__ == "__main__":
    testing = ""
    if testing == "ot":
        pass
    else:
        main()
