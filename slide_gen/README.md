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
- OpenAI API key (for GPT 4o-mini)

## Installation

1. Install the required dependencies:
```bash
pip install -r slide_gen/requirements.txt
```

2. Set up your environment variables:
Create a `.env` file in the root directory with:
```
PERSONAL_OPENAI_KEY=your_openai_api_key_here
```

## Component Structure

```
slide_gen/
├── images/          # Retrieved and processed images are stored here
├── output/          # Generated presentation files
├── prompts/         # LLM prompts for each slide template
├── slide_code/      # Generated slide code is stored here after generation
├── gen.py          # Main generation script
├── helpers.py      # Utility functions
└── requirements.txt # Project dependencies
```

## Usage

1. Run the generate_presentation() function

- This function kicks off the slide_gen pipeline
- Takes loaded json data, and an edit boolean, to indicate if generated from scratch or performing edits

2. Find your generated presentation in the `slide_gen/output` directory.

## Customization

The tool supports various customization options:
- Brand colors (automatically extracted or manually specified)
- Background images (dynamically retrieved based on company context)
- Slide layouts and content
- Typography and design elements

## Contributions

- Designed and developed by Nihal Ernest
- CSE 247 Capstone Project, University of California Santa Cruz
- Supervised by Professor Yi Zhang
- JSON input created by Parser agent designed by Octavio Villalobos

