# InsightDeck

InsightDeck is an AI-powered presentation generator that automatically creates professional slide decks by analyzing company SEC filings and financial data.

## Features

- Automated SEC filing analysis
- Financial data integration
- AI-powered content generation
- Customizable slide templates
- Real-time data updates

## Demo
[End-to-End Video Demonstration](https://drive.google.com/file/d/12KYnGj1qWum2-OeJ-8g9CS2RF5YG8Osx/view?usp=drive_link)

## Prerequisites

- Python 3.8 or higher
- Git
- Ollama (for local LLM support)
- npm
- React
- Node.js

## Installation

1. Make sure that the model gemma3:4b and llama3.2:1b are installed on your system. You can check by doing this:
- If you have not installed Ollama please refer to this guide:
https://www.youtube.com/watch?v=e3j1a2PKw1k

```bash
ollama pull gemma3:4b
ollama pull llama3.2:1b
ollama pull nomic-embed-text
```

2. Clone the repository:
```bash
git clone https://github.com/yizuc/InsightDeck-Sigma.git
cd InsightDeck-Sigma
```
 
3. (If needed) Temporarily provide permissions to activate venv (Powershell)
```bash
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
```
If in a further steps you run into permission issues, perform this step.

4. Go to ...InsightDeck-Sigma/ui and perform npm install, then go back
```bash
cd InsightDeck-Sigma/ui
InsightDeck-Sigma/ui> npm install
cd ..
```

3. Create and activate a virtual environment:
```bash
python -m venv .venv
# On Windows
.venv\Scripts\activate
# On Unix or MacOS
source .venv/bin/activate
```
To exit the (venv) mode type deactivate. Your terminal must be in (venv) mode to execute the python code properly.

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Set up environment variables:
Find/create a `.env` file in the project root and fill in these variables:
Get your OpenAI API key from [OpenAI](https://platform.openai.com/api-keys)
```bash
OPENAI_API_KEY="your openai api key here"
USER_EMAIL="your email here"
```


## Usage

There are two ways to use the InsightDeck system:


### Using the UI Interface

1. Open two terminal windows:
   - Terminal 1: Navigate to `...\InsightDeck-Sigma`
   - Terminal 2: Navigate to `...\InsightDeck-Sigma\ui`

2. In Terminal 1 (main directory):

   Windows:
   ```bash
   .venv/Scripts/activate
   ./insightdeck_server.py
   ```
   or

   Mac/Unix:
   ```bash
   source .venv/bin/activate
   python3 insightdeck_server.py
   ```

3. In Terminal 2 (ui directory):
   ```bash
   npm start
   ```

4. Follow the prompts to edit the auto-generated slide titles to your liking

### Using Command Line Only

1. Activate the virtual environment:
   window:
   ```bash
   .venv/Scripts/activate
   ```
   mac/unix:
   ```bash
   source .venv/bin/activate
   ```

2. Start the application:

   ```bash
   ./main.py
   ```
   or

   ```bash
   python3 main.py
   ```

3. Follow the prompts to edit the auto-generated slide titles to your liking
