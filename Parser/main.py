import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from Agents.Search_agent import SearchAgent
from Parser.Agents.Parser_agent import ParserAgent
from Utilities.VectorDBManager import VectorDBManager

if __name__ == "__main__":
    # Simulate how magick.py does it: slide_titles[0] is the true company name
    slide_titles = ["Tesla", "Revenue Breakdown", "Market Opportunity"]
    company_name = slide_titles[0]

    parser_agent = ParserAgent(
        slide_titles=slide_titles[1:],  # omit first title
        company_name=company_name,
    )

    parser_driver = parser_agent.parser_driver_wrapper()
    vector_db = VectorDBManager()

    search_agent = SearchAgent(
        company_name=company_name,
        vector_db=vector_db
    )
    search_runner = search_agent.run_wrapper()

    # Phase 1: Generate info
    info = parser_driver.invoke({"gather": True})

    slides = {}
    for key, items in info.items():
        slide_content = {}
        for item in items:
            response = search_runner.invoke(item)
            slide_content[item] = response
        slides[key] = slide_content

    # Phase 2: Save content
    parser_driver.invoke({"write_to_json": True, "query_data": slides})

    # Phase 3: Apply critique
    critique = {
    "Revenue Breakdown": {
        "Accuracy": "9/10 – The numerical data presented regarding revenue figures for both 2024 and 2025 is accurate based on the provided search results. There's a minor discrepancy ($3,535 vs $3.54 billion) in automotive sales decline, but this is likely due to rounding.",
        "Hallucinations": "8/10 – The additional contextual information regarding the reasons behind the revenue changes (Model Y transition, average selling price, currency exchange rates, Megapack deployments) and interpretations of data points like regulatory credits are largely correct and supported by the search results. However, the interpretation of “FSD revenue is recognized as ‘Automotive Regulatory Credits’” requires a deeper dive into Tesla's accounting practices which isn't explicitly stated in the provided 10-Q but is reasonable given the context.",
        "Substance": "8/10 – The slide provides substantial information regarding Tesla’s financial performance, outlining key revenue drivers and changes across different segments. It effectively communicates a critical overview of the company’s financial situation for the specified timeframe. However, it could benefit from a more detailed breakdown of costs or profitability metrics.",
        "Wordiness": "125 – The slide contains a reasonable amount of information given its purpose, but could be slightly condensed to improve clarity and impact.",
        "Score": "8/10"
        }
    }

    # Apply edits to JSON
    parser_driver.invoke({"edit": True, "critiques": critique})
