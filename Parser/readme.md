# InsightDeck-Sigma

A powerful presentation generation tool that automatically creates professional slides using AI. This tool is particularly useful for creating IPO presentations with consistent branding and professional design.

## Features

- Automatic brand color extraction and application
- Dynamic background image retrieval and processing based on company context
- Smart slide layout and content organization
- Customizable slide content and styling
- OpenAI LLM integration
- Professional typography and design elements

## Prerequisites

- Python 3.8 or higher
- User Email

## Installation

1. Set up your environment variables:
Create a `.env` file in the root directory with:
```
USER_EMAIL="your email here"
```

If you havent completed the steps in the original read me:
2. Create and activate a virtual environment in the root directory 'InsightDeck-Sigma':
```bash
python -m venv .venv
# On Windows
.venv\Scripts\activate
# On Unix or MacOS
source .venv/bin/activate
```

3. Install the required dependencies in the root directory 'InsightDeck-Sigma':
```bash
pip install -r requirements.txt
```

## Parser Project Structure

```
Parser/
├── Agents/                 # Parser Agent Driver code
├── previous_memory/        # All previously generated JSONs
├── Utilities/              # LLM prompts for parser driver
├── "company_name".json     # Json with that companies information
├── main.py                 # Main code for testing and example usage
└── requirements.txt # Project dependencies
```

## Usage

1. (OPTIONAL) To run the individual parser edit main.py with the following for customization:

    *NOTE: THIS IS OPTIONAL MAIN.PY HAS AN EXAMPLE TO CREATE TESLA SLIDES ALREADY

    Initialize a list with the companies name as the first item and the rest with the slide titles you'd like:
    ```py
    line 10 - slide_titles = ['company name', 'slide title 1', 'slide title 2'..., 'slide title x']
    ```

    If you would like to critique the JSON, edit the dictionary that looks like this:
    ```py
    critique = {
        "Slide Name: {
            "Accuracy": "9/10 – Whatever you believe is inaccurate",
            "Hallucinations": "8/10 – Whatever you think Hallucinated",
            "Substance": "8/10 – If you we need more or less items",
            "Wordiness": "Number of words – How wordy you think the slide is",
            "Score": "Overall score from 0/10"
        }",
        ...
        "Slide Name: {
            "Accuracy": "1/10 - ...""
            "Hallucinations": "8/10 – ...",
            "Substance": "3/10 – ...",
            "Wordiness": "123 – ..",
            "Score": "5/10"
        }"
    }
    ```

2. Running the code:
    
    Once you are ready to run the code or have customized it to your liking execute code with the following:

    ```bash
   ./main.py
   ```
   or

   ```bash
   python3 main.py
   ```

3. Look at results:

    Once you have finished running your code in the same directory you should see:

    'company_name.JSON'

    within your working directory. Navigate to it and open it to look at the results

## Contributions

- Designed and developed by Octavio
- Edited occasionaly by Alexei Palyushenko
- CSE 247 Capstone Project, University of California Santa Cruz
- Supervised by Professor Yi Zhang
- Parser power by responses by Search Agent by Sahil Konjarla
