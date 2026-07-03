import os
import glob
from datetime import datetime
from Utilities.SECUtils import SECUtils
from langchain_core.tools import tool
from pydantic import BaseModel, Field

class FilingLoaderInput(BaseModel):
    company_name: str = Field(
        description="The name of the company to fetch filings for, not the ticker symbol. (e.g., Tesla, Apple, Amazon, Google)"
    )

@tool(
    "sec_tool",
    description="Checks to see if SEC 10-Q/K filings exist for the company name. If not, fetches filings from the SEC.",
    args_schema=FilingLoaderInput
)
def get_filing(company_name: str) -> None:
    """
    Tool that checks if recent 10-K or 10-Q filings exist for the specified company.
    If no filings are found, the function triggers a fetch operation to download them
    from the SEC and save them in parsed Markdown format.
    """

    # Create a filesystem-safe version of the company name
    safe_company = company_name.replace(" ", "_").replace("/", "-").replace(".", "")

    # Define the path to the directory where parsed filings are stored
    data_folder = os.path.join(os.path.dirname(__file__), "..", "data", "parsed_md")

    # Determine the current year and quarter to construct expected filename patterns
    now = datetime.now()
    year = now.year
    quarter = (now.month - 1) // 3 + 1

    # Construct expected file patterns for 10-K and 10-Q filings
    pattern_k = os.path.join(data_folder, f"{safe_company}_10-K_Q{quarter}_{year}_parsed.md")
    pattern_q = os.path.join(data_folder, f"{safe_company}_10-Q_Q{quarter}_{year}_parsed.md")

    # Search the data folder for matching parsed filings
    matching_files = glob.glob(pattern_k) + glob.glob(pattern_q)

    # If no matching files exist, initiate SEC fetch and parsing
    if not matching_files:
        print(f"[INFO] No parsed SEC filings found for {company_name}. Fetching from SEC...")
        sec_utils = SECUtils(company_name=company_name)
        sec_utils.fetch_filing()
