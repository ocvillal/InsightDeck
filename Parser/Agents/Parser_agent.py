import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from langchain_ollama.chat_models import ChatOllama
from langchain.tools import tool
from langchain.chains import LLMChain
from Utilities.PromptUtils import PromptUtils
from Agents.Search_agent import SearchAgent
import json
import tiktoken
import re
from langchain_openai import ChatOpenAI
from copy import deepcopy
from collections import defaultdict

#  Helper function to parse outputs from LLM
def safe_json_parse(text):
        """
        This function take in information to just fix formatting and help with LLM output parsing
        Args:
            text (str)-> Response from LLM with JSON format
        Outcome:
           Saves newly updated slides to the directory
        """
        text = text.strip()
        # Remove JSON formatting
        if text.startswith("```json") or text.startswith("```"):
            text = re.sub(r"^```(?:json)?\n?", "", text)
            text = re.sub(r"\n?```$", "", text)

        # return if we can get the text
        try:
            return json.loads(text)
        # If we cannot parse forget about it
        except json.JSONDecodeError as e:
            print(f"❌ JSON parsing failed: {e}")
            return None

# parser agent main
class ParserAgent:
    def __init__(self, slide_titles, company_name):
        self.slide_titles = slide_titles
        self.company_name = company_name
        self.model = self.initialize_checker_local()
        self.json_name = f"{self.company_name}_slide_info.json"
        self.json_split = False

    @staticmethod
    def initialize_checker_local(m="gemma3:4b"):
        return ChatOllama(model=m)

    def parser_driver_wrapper(self):
        
        @tool(description="Tool for both creating and editing jsons")
        def parser_driver(prep_slides_to_nihal = False, 
                        critiques = {}, person_critique = (str(),str()), 
                        query_data=dict(), edit=False, gather=False, 
                        write_to_json = False, person_in_the_loop = False):
            """
            This function is the parser's driver, depending on what the orchestrator would like to do it will perfom some of the task:
            - Plan information
            - Refine information
            - Take in critiques
            - Format JSON  
            - Take personal Critiques
            Args:
                prep_slides_to_nihal (bool)-> True for JSON formating for slide generation, False for nothing
                critiques (dict)-> Dictionary with critique from orchestrator for individual slide
                person_critique (str,str) -> Tuple with slide change and critique to change
                query_data (dict) -> Dictionary with slides data to refine and put into JSON
                edit (bool)-> Boolean to signify we are going to edit the JSON
                gather (bool)-> Boolean to signify we are going to plan our Slide content
                write_to_json (bool)-> Save data to JSON
                person_in_the_loop (bool)-> Change the JSON from personal critique

            Outcome:
                Will do one of the following:
                    - Plan information
                    - Refine information
                    - Take in critiques
                    - Format JSON  
                    - Take personal Critiques
                
            """
            # remove later!!!
            # Plan JSON content
            if(gather == True):
                info = self.gather_useful_info()
                return info
            # Write all information to JSON when json is empty
            elif(write_to_json == True):
                self.save_slides_to_json(self.refinment(query_data), self.json_name) 

            # Prepare slides for slide generation  
            elif(prep_slides_to_nihal == True):
                self.split_json()

            # Take critiques from orchestrator and apply them to the JSON
            elif(edit == True):
                edit_items, remove_items, add_items = self.edit_json(critiques)
                
                print(edit_items)
                print(remove_items)
                print(add_items)
                self.remove_from_json(remove_items)
                
                return add_items
            
            # Take critiques from person and apply them to the JSON
            elif(person_in_the_loop == True):    
                #whatever will go in here
                self.split_json()
                self.person_in_da_loop(person_critique)
        
        return parser_driver


    def remove_from_json(self, remove_dict):
        """
        This function take in information to remove from the json and then look for that information within the JSON to remove
        Args:
            remove_dict (dictionary)-> Slides contain all data to remove from the JSON
        Outcome:
           Saves newly updated slides to the directory
        """
        # gather the JSONs info
        filename = self.json_name
        with open(filename, "r", encoding="utf-8") as f:
            data = json.load(f)

        # For each item to remove from the JSON
        for slide_title, paths in remove_dict.items():
            for slide in data['slides']:
                # If we have found the slide then go and delete an item
                if slide['title'] == slide_title:
                    print(f"Found slide: {slide_title}")

                    # Look for the item
                    for path in paths:
                        # Match list items like bullet_points[2]
                        list_match = re.match(r"(\w+)\[(\d+)\]", path)
                        # Match nested keys like line_graph1['Y']
                        dict_match = re.match(r"(\w+)\[['\"]?(\w+)['\"]?\]", path)

                        # Check to see if you can find the item
                        if list_match:
                            list_key, index = list_match.groups()
                            index = int(index)
                            # If you can find the item remove it
                            if list_key in slide and isinstance(slide[list_key], list):
                                if 0 <= index < len(slide[list_key]):
                                    print(f"Removing {list_key}[{index}]: {slide[list_key][index]}")
                                    del slide[list_key][index]

                        # Remove an item from a graph/table
                        elif dict_match:
                            dict_key, sub_key = dict_match.groups()
                            if dict_key in slide and isinstance(slide[dict_key], dict):
                                if sub_key in slide[dict_key]:
                                    print(f"Removing {dict_key}['{sub_key}']: {slide[dict_key][sub_key]}")
                                    del slide[dict_key][sub_key]
                        # If we need to remove an etire slide just remove it
                        elif path in slide:
                            print(f"Removing entire key: {path}")
                            del slide[path]

        # Update the JSON with the updated removed items
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        
    def edit_json(self, critiques):

        """
        This function will take critiques and act occordinly through an LLM, the LLM will then in turn take thos critiques ad decide what to remove, add, and edit
        Once it figures that out it will return a list with items to remove and add.
        Args:
            Critiques (dictionary)-> Critiques given to them by the orchestrator for each slide
        Return:
            Returns two dictionarys:
                - add_items (dict)-> Things to add to the slides
                - remove_items (dict)-> Things to remove from the JSON
        """
        with open(self.json_name, 'r') as file:
            data = json.load(file)

        edit_output = {}
        remove_output = {}
        add_output = {}

        # Look at each slides critique
        for slide_name, critique in critiques.items():
            slide = next((s for s in data['slides'] if s['title'] == slide_name), None)

            # If we can find the slide then run the critique on the slide
            if slide: 
                prompt_builder = PromptUtils(
                    prompt=slide_name,
                    item=slide,
                    company_name=self.company_name,
                    critique=critique
                )
                prompt = prompt_builder.get_parser_edit_prompt()
                response = self.model.invoke(prompt)
                print(response.content)

                # Extract each section from the LLM response
                split_edit = response.content.split('Edit:')[1].split('Remove:')[0].strip() if 'Edit:' in response.content else ''
                split_remove = response.content.split('Remove:')[1].split('Add:')[0].strip() if 'Remove:' in response.content else ''
                split_add = response.content.split('Add:')[1].strip() if 'Add:' in response.content else ''

                # Parse Edit section (new format: question ➔ original value)
                edit_dict = {}
                for line in split_edit.splitlines():
                    if "➔" in line:
                        try:
                            key_part, original = line.split("➔", 1)
                            # Skip mislabeled removes
                            if "remove" in key_part.lower():  #
                                continue
                            # Split removes
                            key = key_part.split(":")[0].strip().lstrip("- ")
                            comment = key_part.split(":", 1)[1].strip().strip('"“”')
                            edit_dict[key] = comment
                        except (ValueError, IndexError):
                            continue
                if edit_dict:
                    edit_output[slide_name] = edit_dict

                # ✅ Parse Remove section: list of json_paths
                remove_list = []
                for line in split_remove.splitlines():
                    if ':' in line:
                        try:
                            key_part, _ = line.lstrip("- ").split(":", 1)
                            key = key_part.strip()
                            remove_list.append(key)
                        except ValueError:
                            continue
                if remove_list:
                    remove_output[slide_name] = remove_list

                # Parse Add section (unchanged)
                add_list = [line.lstrip("- ").strip().strip('"“”') for line in split_add.splitlines() if line.strip()]
                if add_list:
                    add_output[slide_name] = add_list

        # Return dictionaries with changes
        return edit_output, remove_output, add_output

    def gather_useful_info(self):
        """
        This function will plan out what to put on the slides for content.

        Return:
           results (dict)-> returns a dictionary with slides and prompts to look for information.
        """
        results = {}

        # Loop for slide title
        for topic in self.slide_titles:
            # Build and run the prompt for each slide
            # print("slide name:" + str(topic))
            prompt_builder = PromptUtils(prompt=topic, item=topic, company_name=self.company_name)
            prompt = prompt_builder.get_parser_create_prompt()
            response = self.model.invoke(prompt)
            # print(response.content)
            # Put output into list format
            raw = response.content.strip()
            items = [line.lstrip("- ").strip() for line in raw.splitlines() if line.strip().startswith("-")]

            results[topic] = items
        
        print(results)
        return results
    
    def save_slides_to_json(self, new_slides_dict, filename):
        """
        This function will take all the information gathered from the orchestrator and then refine it to put it into actual readable
        slide format. From here everything will now be put into proper slide organization to then be written into the JSON

        Args:
            new_slides_dict (dictionary)-> Slides contain all refined data
        Outcome:
           Saves newly updated slides to the directory
        """
        # Load existing data if file exists
        try:
            with open(filename, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
        except FileNotFoundError:
            existing_data = {
                "company_name": new_slides_dict.get("company_name", self.company_name),
                "slides": []
            }

        # Build title → slide mapping for fast lookup
        existing_slides_by_title = {
            slide.get("title", ""): slide for slide in existing_data.get("slides", [])
        }

        # Save each slide one by one
        for new_slide in new_slides_dict.get("slides", []):
            new_title = new_slide.get("title", "")
            if not new_title or new_title.strip().lower() == self.company_name.strip().lower():
                continue  # Skip title slide or blank titles

            # If there is already a slide there append
            if new_title in existing_slides_by_title:
                existing_slide = existing_slides_by_title[new_title]

                # Merge bullet_points (deduplicated)
                existing_bullets = set(existing_slide.get("bullet_points", []))
                new_bullets = set(new_slide.get("bullet_points", []))
                combined_bullets = list(existing_bullets.union(new_bullets))
                if combined_bullets:
                    existing_slide["bullet_points"] = combined_bullets

                # Overwrite or merge additional content
                for key in ["description", "bar_graph", "line_graph", "table"]:
                    if key in new_slide:
                        existing_slide[key] = new_slide[key]

            else:
                # New slide — append directly
                existing_data["slides"].append(new_slide)

        # Save updated or new data
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(existing_data, f, indent=4)


    def refinment(self, info):
        """
        This function will take all the information gathered from the orchestrator and then refine it to put it into actual readable
        slide format. From here everything will now be put into proper slide organization to then be written into the JSON

        Args:
            Info(dict)-> This dict will contain each slides gather information and the original prompt

        Returns:
            A dictionary with all slide content to push to JSON
        """
        # Beginning of the JSON
        slides = [
            {
                "title": self.company_name,
                "styling": "",
                "description": "title slide"
            }
        ]

        # For every slide that we will have in our deck
        for key, items in info.items():
            bullets = []
            bar_graph = None
            table = None
            line_graph = None

            # Take each piece of information and the original promt
            for prompt, response in items.items():
                # Run refinement
                # Call LLM to determine what we will do with the information
                prompt_builder = PromptUtils(prompt=response, item=key, critique=prompt, company_name=self.company_name)
                prompt = prompt_builder.get_refinement_prompt()
                raw_response = self.model.invoke(prompt)
                # print(raw_response)

                # Try to parse LLM response
                try:
                    parsed = safe_json_parse(raw_response.content)
                except json.JSONDecodeError:
                    print(f"⚠️ JSON decode failed on: {raw_response.content}")
                    continue

                if not parsed:
                    print("⚠️  Un-parseable model response, skipping this item.")
                    continue

                # Handle one format per item
                # Pull all the necessary info if we need to put it as a bar_graph
                if "bar_graph" in parsed:
                    bar_data = parsed["bar_graph"]
                    x_vals = bar_data.get("X_axis", [])
                    y_vals = bar_data.get("Y_axis", [])
                    # Check to see if we can properly extract the bar_graph
                    if (
                        isinstance(x_vals, list) and isinstance(y_vals, list) and
                        len(x_vals) == len(y_vals) >= 2 and
                        all(isinstance(val, (int, float)) for val in y_vals) and
                        all(isinstance(label, str) and label.isalpha() for label in x_vals) and
                        "X_axis_title" in bar_data and "Y_axis_title" in bar_data
                    ):
                        # Grab all the information if possible
                        bar_graph = {
                            "X_axis_title": bar_data["X_axis_title"],
                            "Y_axis_title": bar_data["Y_axis_title"],
                            "X_axis": x_vals,
                            "Y_axis": y_vals,
                            "description": bar_data.get("description", "")
                        }
                        continue

                # Pull all the necessary info if we need to put it as a Table
                if "table" in parsed:
                    table_data = parsed["table"]
                    headers = table_data.get("headers", [])
                    rows = table_data.get("rows", [])
                    # Check to see if we can properly extract the Table
                    if (
                        isinstance(headers, list) and isinstance(rows, list) and
                        len(headers) >= 2 and len(rows) >= 2 and
                        all(isinstance(r, list) and len(r) == len(headers) for r in rows)
                    ):
                        # Grab all the information if possible
                        table = {
                            "headers": headers,
                            "rows": rows,
                            "description": table_data.get("description", "")
                        }
                        continue

                # Pull all the necessary info if we need to put it as a Line Graph
                if "line_graph" in parsed:
                    graph = parsed["line_graph"]
                    x = graph.get("X", [])
                    y1 = graph.get("Y1", [])
                    y2 = graph.get("Y2", [])
                    # Check to see if we can properly extract the line_graph
                    if (
                        isinstance(x, list) and isinstance(y1, list) and
                        len(x) == len(y1) and
                        ("X_axis_title" in graph and "Y_axis_title" in graph)
                    ):
                        # Grab all the information if possible
                        line_graph = {
                            "X_axis_title": graph["X_axis_title"],
                            "Y_axis_title": graph["Y_axis_title"],
                            "X": x,
                            "Y1": y1,
                            "Y2": y2 if len(y2) == len(x) else [],
                            "description": graph.get("description", "")
                        }
                        continue

                # Pull all the necessary info if we need to put it as bullet point
                if "bullet_points" in parsed:
                    bp = parsed["bullet_points"]
                    # Check if it is properly formatted to pull as a bullet point
                    if isinstance(bp, list) and bp:
                        bullets.extend(bp[:1])
                    elif isinstance(bp, str) and bp != "No relevant facts found.":
                        bullets.append(bp)
                    else:
                        bullets.append("No relevant facts found.")

            # Build the slide
            slide = {
                "title": key,
                "description": "",
            }

            if bullets:
                slide["bullet_points"] = bullets
            if bar_graph:
                slide["bar_graph"] = bar_graph
            if table:
                slide["table"] = table
            if line_graph:
                slide["line_graph"] = line_graph

            slides.append(slide)
            print(slides)

        # return the slides
        return {
            "company_name": self.company_name,
            "slides": slides
        }
    
    def person_in_da_loop(self, critique):
        
        slide_title, problem = critique
        with open(self.json_name, 'r') as file:
            data = json.load(file)
        for slide in data["slides"]:
            if slide["title"] == slide_title:
                prompt_builder = PromptUtils(prompt=problem, item=slide_title, company_name=self.company_name)
                prompt = prompt_builder.person_in_da_loop_prompt()
                raw_response = self.model.invoke(prompt)
                print(raw_response.content)
    
    def enforce_slide_rules(self, slides):
        """
        Splits the JSON based off the following rules:
            - no more than 2 graphs on one slide,
            - graphs and tables on separate slides,
            - bullet points and visuals (graphs and tables) on separate slides

        Args:
            Slides (dictionary): This will contain all information directly from the JSON file

        Returns:
            A dictionary with all new formatted slide content to push to JSON
        """

        # Loop through each slide and gather all the information on it
        new_slides = []
        for slide in slides:
            title = slide.get("title", "")
            description = slide.get("description", "")

            bullets = slide.get("bullet_points", [])
            table = slide.get("table", None)

            # keep track of the number of graphs we have
            graphs = []
            if "bar_graph" in slide:
                graphs.append(("bar_graph", slide["bar_graph"]))
            if "line_graph" in slide:
                graphs.append(("line_graph", slide["line_graph"]))

            # Make a new slide just for the bullet points
            if bullets:
                new_slides.append({
                    "title": title,
                    "description": description,
                    "bullet_points": deepcopy(bullets)
                })
            
            # Make a new slide just for the tables
            if table:
                new_slides.append({
                    "title": title,
                    "description": description,
                    "table": deepcopy(table)
                })
            
            # If we have too many graphs on one slide make a new slide for every 2 grapghs
            for i in range(0, len(graphs), 2):
                graph_slide = {
                    "title": title,
                    "description": description
                }
                for gk, gv in graphs[i:i+2]:
                    graph_slide[gk] = deepcopy(gv)
                new_slides.append(graph_slide)

        # return the set of new slide
        return new_slides
    
    
    def merge_json_back(self, slides):
        """
        Merges slides together for content alteration. Will check if there are any slides that have the same name to merge back together

        Args:
            Slides (dictionary): This will contain all information directly from the JSON file

        Returns:
            A dictionary with all new formatted slide content to push to JSON
        """

        # Merge slides with the same title
        # Loop through all slides and check if there is a slide that has the same name
        merged = {}
        for slide in slides:
            title = slide["title"]

            # If nothing has been found then just make a new slide
            if title not in merged:
                merged[title] = {
                    "title": title,
                    "description": "",
                    "bullet_points": [],
                    "table": None,
                    "bar_graph": None,
                    "line_graph": None
                }

            # else something has been found so we need to merge everything back together
            m = merged[title]
            m["description"] += " " + slide.get("description", "").strip()

            # If we have bulletpoints already merge those back with eachother
            if "bullet_points" in slide:
                m["bullet_points"].extend(slide["bullet_points"])

            # Merge all the tables and graph with eachother
            for key in ["table", "bar_graph", "line_graph"]:
                if key in slide and slide[key] and m[key] is None:
                    m[key] = deepcopy(slide[key])

        # Remove empty fields and return the new merged json
        return [
            {k: v for k, v in m.items() if v not in (None, [], "")}
            for m in merged.values()
        ]
    


    def split_json(self):
        """
        Determines whether or not we need to split the JSON or Merge it dependant on what stage it is currently one

        Results:
            JSON will split the JSON if it is currently in a merged state,
            else will merge the JSON if it is in a split state
        """
        # Open the JSON and gather data
        with open(self.json_name, 'r') as file:
            data = json.load(file)

        slides = data.get("slides", [])

        
        # If the JSON is currently merged, then we want to split the JSON
        if self.split_json == True:
            # print("splitting")
            processed_slides = self.enforce_slide_rules(slides)
        # Else we want to merge the Json back together
        else:
            # print("merging")
            processed_slides = self.merge_json_back(slides)
        
        self.split_json = not self.split_json
        
        # Regather all information and push into original JSON
        result = {
            "company_name": data.get("company_name", ""),
            "slides": processed_slides
        }

        with open(self.json_name, 'w') as f:
            json.dump(result, f, indent=4)