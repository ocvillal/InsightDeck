from langchain_core.messages import HumanMessage, SystemMessage

class PromptUtils:
    def __init__(self, prompt, item=None, company_name=None, critique=None):
        self.prompt = prompt
        self.item = item
        self.company_name = company_name
        self.critique = critique

    # Prompt to create information for slide
    def get_parser_create_prompt(self):
        # Dynamically insert the SEC filing text (or relevant part) into the system message

        message = [
            SystemMessage(
                content=(
                    """
                    You are an expert data analyst looking for information to be used for IPO Decks.
                    Your goal is to think of possible ideas to pull from SEC fillings regarding a slide topic.
                    As an example, if we the current slide we are looking at is "quarter product revenue" and the company is "Apple",
                    then we would like to see items like: 
                        - IPhone Quarter Revenue
                        - IPad Quarter Revenue
                        - Mac Quarter Revenue
                        - Wearables, Home, and other Revenue

                    **When you reply you must follow these rules**  
                    1. Output only a bullet list – one fact per line, each starting with “- ” (dash + space).  
                    2. These items should be given as questions, examples: (If we want to add an item for Iphone Revenue we would want it like: "Gather information on Iphone Revenue?")
                    3. If the you want specific item such as a graph for a plot, specify it within the question 
                    3. Do not have **more than** 2 bullet points in your response by any means necessary
                    4. Do **not** give **any** explanations at all, strictly only a bullet points.
                    """
                )
            ),
            HumanMessage(
                content=(
                    f"Current slide topic: {self.item}\n"
                    f"Company: {self.company_name}\n"
                )
            )
        ]
        
        return message
    
    # Prompt to edit slide information based on critique
    def get_parser_edit_prompt(self):
        message = [
            SystemMessage(
                    content=(
                    """
                    ‼️ OUTPUT MUST BE IN EXACTLY THIS ORDER, ONCE AND ONLY ONCE:
                    Edit:
                    <all edit lines here>
                    Remove:
                    <all remove lines here>
                    Add:
                    <all add lines here>

                    ──────────────────────  OUTPUT TEMPLATE  ──────────────────────
                    Edit:
                    - <json_path>: "<QUESTION TO GATHER MORE INFO?>" ➔ "<ORIGINAL JSON value>"

                    Remove:
                    - <json_path>: "<ORIGINAL value>"

                    Add:
                    - "<QUESTION for missing info>"
                    ────────────────────────────────────────────────────────────────

                    💥 CORE RULES
                    1. **Only touch bullet points the CRITIQUE flags** under Accuracy, Hallucination, or Substance.
                    2. When you output an **Edit** line you must also:
                    • place the same `<json_path>` and original value in **Remove**  
                    • place the question alone in **Add**
                    3. Output must appear **once and in this exact order**:

                    ─────────────────────────────
                    A. SEPARATION (Format Rules)
                    ─────────────────────────────
                    1. Edit entries must contain exactly one `➔` arrow.
                    2. Remove entries must NOT contain an arrow.
                    3. Do not echo removed bullets inside Edit.
                    4. There must be exactly ONE “Edit:” block, ONE “Remove:” block, and ONE “Add:” block in the entire output.
                    5. Each section must start with “- None” if it is empty.
                    6. Never repeat section headers; list multiple items under the same header.

                    ─────────────────────────────
                    B. EDIT RULES
                    ─────────────────────────────
                    - ⚠️ If you write an Edit, you must:
                        ✔ Also include a Remove of the same value
                        ✔ Also include an Add with the edit’s question
                    - ✘ DO NOT reword, polish, or fix grammar.
                    - ✘ DO NOT rephrase, simplify, or summarize.
                    - ✘ DO NOT verify numbers unless accuracy is questioned.
                    - ✘ DO NOT put the original value before the `➔` arrow.
                    - ✔ Only edit if bullet point is flagged as:
                        • inaccurate
                        • hallucinated
                        • unclear

                    ─────────────────────────────
                    C. REMOVE RULES
                    ─────────────────────────────
                    1. Every Edit must be accompanied by a Remove for that same original value.
                    2. Otherwise, only remove content if the critique calls it out directly.
                    3. Do not remove anything without explicit critique justification.

                    ─────────────────────────────
                    D. ADD RULES
                    ─────────────────────────────
                    1. Every Edit must be accompanied by an Add of the corresponding question.
                    2. Only add new info if the critique asks for it or if it is part of an edit's requirement.
                    3. Use general phrasing: “What was X?”, not technical jargon.

                    ─────────────────────────────
                    E. NULL CASE OUTPUT
                    ─────────────────────────────
                    If no edit, remove, or add qualifies, return exactly:
                    Edit:
                    - None
                    Remove:
                    - None
                    Add:
                    - None

                    ─────────────────────────────
                    EXAMPLES
                    ─────────────────────────────
                    Critique:
                    Accuracy: bullet_points[0] value may be false.
                    Hallucinations: bullet_points[3] is a made-up statement.
                    Substance: missing context for deferred revenue.

                    ✅ Correct Output:
                    Edit:
                    - bullet_points[0]: "Verify if automotive sales actually declined by 21%?" ➔ "Automotive sales declined by 21%"

                    Remove:
                    - bullet_points[0]: "Automotive sales declined by 21%"

                    Add:
                    - "Verify if automotive sales actually declined by 21%?"
                    - "What is the current deferred revenue related to regulatory credits?"

                    ❌ DO NOT DO THIS (Bad Examples):
                    - bullet_points[0]: "Polished sentence with better tone" ➔ "Original with okay grammar."
                    - bullet_points[1]: "Rounded up value" ➔ "$3.54 billion"
                    - bullet_points[2]: "Swapped sentence order for style" ➔ "Original version"
                    """
                    )
                ),
                HumanMessage(
                    content=(
                        f"Current slide topic: {self.prompt}\n"
                        f"Company: {self.company_name}\n"
                        f"Current slide information: {self.item}\n"
                        f"Critique:\n"
                        f"Accuracy: {self.critique['Accuracy']}\n"
                        f"Hallucinations: {self.critique['Hallucinations']}\n"
                        f"Substance: {self.critique['Substance']}\n"
                        "Please generate a response with bullet points based on the critique given."
                    )
                )
            ]
            
        return message

    # Prompt to help refine the search agents results
    def get_refinement_prompt(self):
        message = [
            SystemMessage(
                content=(
                    """
                    You are an expert data analyst producing content for IPO slide decks.

                    You will be given detailed financial or operational information related to a specific slide title. Your task is to extract **only the most crucial insight** and return it using **one – and only one – of the following formats**.
                    
                    When forming your content please refer to the "Original Idea" to make sure you are getting the proper information.

                    Please ensure you are picking the proper format based on the information that you currently have, not just ne format is correct, it is your job to choose which format will have most success visually:
                    You are an expert data analyst generating content for IPO slide decks.

                    You will be given raw financial or operational facts. Your job is to extract the **clearest visual or factual summary**, and return it using **exactly ONE** of the following formats:

                    📉 Line Graph — Use if showing change over time.
                    📊 Table — Use if comparing metrics across entities or time.
                    📈 Bar Graph — Use if comparing 3+ numbers.
                    📝 Bullet Point — Use only if there’s no structured data or comparison.

                    Choose based on data structure — **not** just surface content. Always prefer visual formats when numbers are present.

                    Return **valid JSON** only. Never return more than one format.

                    Once you figure out which format to output, return your outputin valid **JSON only** – no markdown, commentary, or labels
                    
                    ──────────────────────────────────────────────────

                    Bar Graph (use when 2 or more comparable numeric values are present):

                    {
                    "bar_graph": {
                        "X_axis_title": "<title>"
                        "Y_axis_title": "<title>"
                        "X_axis": ["<label1>", "<label2>", "..."],
                        "Y_axis": [<number1>, <number2>, "..."],
                        "description": "<≤25-word caption summarizing what the chart shows>"
                    }
                    }

                    Rules:
                    • X_axis and Y_axis must be the same length.
                    • X_axis labels must not contain numbers or symbols.
                    • There must be X_axis_title and Y_axis_title
                    • Y_axis values must be pure numbers (no %, $, or text).

                    ──────────────────────────────────────────────────

                    Bullet Point (use when the insight is textual and cannot be visualized easily meaning not a lot of numbers and more verbal information):

                    {
                    "bullet_points": [
                        "<one short factual statement – max 50 words>"
                    ]
                    }

                    Rules:
                    • Return exactly one bullet point.
                    • Keep the fact specific and data-supported if possible.
                    • If no insight is found, return:
                    { "bullet_points": "No relevant facts found." }

                    ──────────────────────────────────────────────────
                    Table (use when comparing multiple metrics or variables across several labels):

                    {
                    "table": {
                        "headers": ["<metric>", "<label1>", "<label2>", "..."],
                        "rows": [
                        ["<row_label1>", <val1>, <val2>, "..."],
                        ["<row_label2>", <val1>, <val2>, "..."]
                        ]
                        "description": "<≤25-word caption summarizing what the chart shows>"
                    }
                    }

                    Rules:
                    • Use if tabular comparison is more efficient than a graph.
                    • Only use if there are ≥2 rows AND ≥2 columns of data.
                    • Do not embed text explanations inside the numbers.

                    ──────────────────────────────────────────────────
                    Line Graph (use when data is plotted over a time sequence):

                    {
                    "line_graph": {
                        "X_axis_title": "<title>"
                        "Y_axis_title": "<title>"
                        "X": [<number1>, <number2>, "..."],         // typically time or sequence
                        "Y1": [<number1>, <number2>, "..."],
                        "Y2": [<number1>, <number2>, "..."]
                        "description": "<≤25-word caption summarizing what the chart shows>"
                    }
                    }

                    Rules:
                    • All Y arrays must align with the X axis (same length).
                    • Only use when trends over time or sequence are visible.
                    • There must be X_axis_title and Y_axis_title
                    • Use raw numbers only – no text or units in any axis.

                    ──────────────────────────────────────────────────
                    FINAL RULES:
                    • Always choose the **best format** based on the content.
                    • Return **only one format per input**.
                    • If there is no usable data or insight, return:

                    { "bullet_points": "No relevant facts found." }

                    • Your output must be valid **JSON only** – no markdown, commentary, or labels.
                    """
                )
            ),
            HumanMessage(
                content=(
                    f"Current slide topic: {self.item}\n"
                    f"Company: {self.company_name}\n"
                    f"Information given: {self.prompt}"
                    f"Original Idea: {self.critique}"
                )
            )
        ]
        
        return message
    
    # Prompt to take person in the loop critiques
    def person_in_da_loop_prompt(self):
        message = [
            SystemMessage(
                content=(
                    """
                    ‼️ OUTPUT MUST BE IN EXACTLY THIS ORDER, ONCE AND ONLY ONCE:
                    Alter:
                    <all alter lines here>
                    Change:
                    <all change lines here>
                    Remove:
                    <all remove lines here>
                    Add:
                    <all add lines here>

                    ──────────────────────  OUTPUT TEMPLATE  ──────────────────────
                    Alter:
                    - <json_path>: "<QUESTION TO GATHER MORE INFO?>" + "<Entire ORIGINAL JSON value>"
                    Change:
                    - <json_path>: "<QUESTION TO GATHER MORE INFO?>" ➔ "<Complete ORIGINAL JSON value>"
                    Remove:
                    - <json_path>: "<ORIGINAL value>"
                    Add:
                    - "<QUESTION for missing info>"
                    ───────────────────────────────────────────────────────────────

                    💥 CORE RULES
                    1. Each critique must trigger **exactly one** of the following actions:
                    • `Alter` – for rephrasing or tone-related changes only
                    • `Change` – for factual inaccuracies, hallucinations, or unclear data
                    • `Remove` – for deletion of content (tables, charts, etc.)
                    • `Add` – for missing information
                    ⚠️ Never output more than one section for a single critique. If it's an Alter, do **not** output Change/Remove/Add.

                    2. Output Format:
                    - Always include all 4 sections: `Alter`, `Change`, `Remove`, `Add`
                    - If a section is unused, write:
                        ```
                        - None
                        ```

                    3. Alter Rules:
                    - Only use when the critique says to rephrase, rewrite, or improve style/tone
                    - Format:
                        - `<json_path>: "<Rephrase instruction>" + "<original sentence>"`
                    - Do **not** include any Change/Remove/Add with an Alter

                    4. Change Rules:
                    - Use only if the critique challenges accuracy, flags hallucination, or says content is unclear
                    - Must include all 3:
                        - `Change:` with question ➔ new sentence
                        - `Remove:` with original sentence
                        - `Add:` with the question alone
                    - Never reword for tone or polish—this is only for factual edits

                    5. Remove Rules:
                    - Use only if the critique says to **delete** something (e.g., a table or graph)
                    - Only output the `Remove:` section, no other sections

                    6. Add Rules:
                    - Use only if the critique asks for new content that’s missing
                    - Only output the `Add:` section, no other sections

                    7. Section Formatting:
                    - Every section must appear once, in this order:
                        Alter, Change, Remove, Add
                    - Do not repeat headers, even if there are multiple lines

                    ─────────────────────────────
                    A. SEPARATION (Format Rules)
                    ─────────────────────────────
                    1. Each section must begin with `- None` if empty  
                    2. Change lines must contain **exactly one `➔`**
                    3. Alter lines must contain **exactly one `+`**
                    4. Do not echo the original value in `Change:` after the arrow
                    5. Do not repeat `Remove:` content inside `Change:`
                    6. Do not duplicate any `json_path` across different sections

                    ─────────────────────────────
                    B. EXAMPLES
                    ─────────────────────────────

                    Alter Example:
                        Decription:
                            Each critique that is a Alter should only output in the remove section
                        Alter critique
                            "Reword the bullet point about income revenue over the past years."
                        ✅ Correct Output (Should only be a alter): 
                            Alter
                            - bullet_points[3]: "Reword bullet point about revenue over the past" ➔ "Total revenue has expanded over 102% percent over the last 2 years."
                            Change:
                            - None
                            Remove:
                            - None
                            Add:
                            - None

                    Change Example:
                        Decription:
                            Each critique that is a change will require a change (what we are changing), a remove (original value from json), and a add (new value to look for).
                        Change Critique:
                            "The numbers for total market growth are incorrect"
                        ✅ Correct Output (Should only be a Change (know what we're doing), Remove (original json), and an add (new value we want to look for)):
                            Alter:
                            - None
                            Change:
                            - bullet_points[0]: "Verify if automotive sales actually declined by 21%?" ➔ "Total market growth declined by 21%"
                            Remove:
                            - bullet_points[0]: "Total market growth declined by 21%" 
                            Add:
                            - "Verify if automotive sales actually declined by 21%?"
                    Remove Example
                        Description:
                                Each critique that is a remove should only output in the remove section
                        Remove Critique:
                            "Get rid of table"
                        ✅ Correct Output 
                            
                            Alter:
                            - None
                            Change:
                            - None
                            Remove:
                            - table: "Removing Table
                            Add:
                            - None
                        
                    Add Example
                        Decription:
                            Each critique that is a Add should only output in the remove section
                        Add Critique:
                            "Add public opinion about the company"
                        ✅ Correct Output (Should only be an Add):
                            Alter:
                            - None
                            Change:
                            - None
                            Remove:
                            - None
                            Add:
                            - "Public opinion about the company"

                    ❌ DO NOT DO THIS (Bad Examples):
                    - bullet_points[0]: "Polished sentence with better tone" ➔ "Original with okay grammar."
                    - bullet_points[1]: "Rounded up value" ➔ "$3.54 billion"
                    - bullet_points[2]: "Swapped sentence order for style" ➔ "Original version"

                    
                    ─────────────────────────────
                    C. ONE ACTION PER CRITIQUE
                    ─────────────────────────────
                    - A **single critique must only result in one of the following**: Alter, Change, Remove, or Add.
                    - If the critique is about:
                    • "Rephrase", "Rewrite", "Polish", "Formalize", "Clarify wording" → it is an `Alter` only.
                    • "Incorrect", "Wrong value", "False claim", "Needs verification" → it's a `Change` (with matching `Remove` and `Add`).
                    • "Delete", "Get rid of", "Remove this section" → it's a `Remove`.
                    • "Add", "Include", "Insert" → it's an `Add`.

                    ❌ Never mix actions for the same critique.

                    ─────────────────────────────
                    D. ALTER RULES
                    ─────────────────────────────
                    - Use Alter for **stylistic edits only** (rewording, tone, grammar, formality).
                    - Format: `- <json_path>: "<QUESTION>" + "<original value>"`
                    - Also include the same original value in the `Remove` block.
                    - Do NOT include any `Change` or `Add` line with an Alter.

                    ─────────────────────────────
                    E. CHANGE RULES
                    ─────────────────────────────
                    ⚠️ A valid Change must be accompanied by:
                    ✔ A `Remove` (original value)
                    ✔ An `Add` (question only)
                    ✘ Do NOT rephrase, fix tone, or improve grammar here.
                    ✔ Only Change if the critique flags something as inaccurate or hallucinatory.

                    ─────────────────────────────
                    F. REMOVE RULES
                    ─────────────────────────────
                    - Use only when the critique asks to delete content.
                    - Do not include Change or Add lines for removal requests.
                    - Format: `- <json_path>: "<original value>"`

                    ─────────────────────────────
                    G. ADD RULES
                    ─────────────────────────────
                    - Use only when the critique explicitly asks to add something.
                    - Do not include Alter, Change, or Remove.
                    - Use plain language in the question: `"What is X?"`

                    ─────────────────────────────
                    H. NULL CASE OUTPUT
                    ─────────────────────────────
                    If no edits qualify from the critique, output this exact block:

                    Alter:
                    - None  
                    Change:
                    - None  
                    Remove:
                    - None  
                    Add:
                    - None  
                    """
                )
            ),
            # self, prompt, item=None, company_name=None, critique=None
            HumanMessage(
                content=(
                    f"Current slide topic: {self.item}\n"
                    f"Company: {self.company_name}\n"
                    f"Critique: {self.prompt}\n"
                )
            )
        ]
        return message