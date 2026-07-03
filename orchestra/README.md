# Orchestra Module

The Orchestra module is a core component of the InsightDeck system, responsible for orchestrating the presentation generation process. It manages the workflow between different agents and tools to create comprehensive business presentations.

## Components

### Magick Class
The main orchestrator class that coordinates the presentation generation process.

Key features:
- Manages the presentation generation workflow
- Coordinates between different agents (Search, Parser, etc.)
- Handles tool binding and execution
- Processes search queries from the Parser through the Search Agent

### Orchestra Class
Handles the critique and validation of presentation content.

Key features:
- Manages slide critiques and scoring
- Initializes and manages LLM models (local or GPT-based)
- Generates slide titles
- Processes and validates slide content
- Provides grounding prompts for slide analysis

## Key Functions

### Presentation Generation
- `main(company_name, slide_titles)`: Orchestrates presentation generation process
- `process_queries(queries)`: Processes search queries and returns gathered information

### Slide Management
- `verify_slides(slide_titles)`: Interactive function to verify and edit slide titles
- `ask_for_slide_titles()`: Generates a list of slide titles for the presentation
- `complete_critique(json_path)`: Critiques the presentation json produced so far

### Model Management
- `initialize_checker_local(m="gemma3:4b")`: Initializes local LLM model
- `initialize_checker_gpt(m="gpt-4o-mini")`: Initializes GPT model
- `process_to_tool(messages)`: Dynamic tool call; allows llm to choose next step in the process

## Various steps in the workflow

1. **Initialization**
   - Set up company information and parameters
   - Initialize necessary agents and tools

2. **Slide Generation**
   - Generate and verify slide titles
   - Process search queries for each slide
   - Gather and validate information

3. **Critique and Improvement**
   - Critique slides using established criteria
   - Process critiques and make improvements
   - Track completion percentage

4. **Final Generation**
   - Generate final presentation when criteria are met
   - Save evaluation metrics
   - Create backup of slide information

## Configuration

The module uses several configuration files:
- `criteria.txt`: Contains criteria for slide evaluation
- `analyze_intent.txt`: Contains intent analysis prompts
- `ponder.txt`: Contains prompts for system state analysis

## Notes

- This module allows plug and play. As long as the llms chosen can handle their job (e.g llm set for tool calling can support tool calling) then any llms can be used.
    - Keep in mind, the llm used for critique should be decent enough to handle formatting outputs. Otherwise you may run into issues with complete_critque.
- Backs up old slide information before starting the process.
- Performance metrics are saved for each step of the process 