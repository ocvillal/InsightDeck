import requests
import os
from datetime import datetime
from Utilities.Config import  Config
from bs4 import BeautifulSoup
import re
import yaml

# Load environment variables
config = Config()

class SECUtils:
    def __init__(self, base_dir=None, company_name=None):
        """
        Initialize the SECUtils with an optional base directory for storing files. If base_dir is not provided,
        it defaults to a directory named 'data' under the project root.
        """
        # Initialize the necessary values
        self.company_name = company_name
        self.company_cik = None
        self.form_type = "10-K" # Default to 10-K first
        self.file_name = None

        # Determine the project root directory
        if base_dir is None:
            # Use the directory of this file and go one level up as a project root
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
            base_dir = os.path.join(project_root, 'data')
        self.base_dir = base_dir

        # Set up directories for raw HTML and parsed Markdown outputs
        self.raw_html_dir = os.path.join(self.base_dir, 'raw_html')
        self.session_dir = os.path.join(self.base_dir, 'session_data')
        os.makedirs(self.raw_html_dir, exist_ok=True)
        os.makedirs(self.session_dir, exist_ok=True)

        # Initialize a persistent session for HTTP requests
        self.session = requests.Session()
        user_email = config.get("USER_EMAIL")
        self.session.headers.update({'User-Agent': user_email})

    def _search_cik(self):
        """
        Searches the SEC EDGAR database for the CIK of the given company name.
        """
        search_url = "https://www.sec.gov/files/company_tickers.json"

        try:
            # Response from database
            response = self.session.get(search_url)
            data = response.json()

            # Check if the request was successful
            if response.status_code == 200:
                # Iterate through each company entry in the JSON
                for entry in data.values():
                    # Check if the given company name (self.company_name) is contained in the company's official title
                    if self.company_name.lower() in entry["title"].lower():
                        # Store and return the matched company's CIK
                        self.company_cik = str(entry["cik_str"])
                        print(f"✅ Found CIK: {self.company_cik}")
                        return self.company_cik

            raise ValueError(f"Company name '{self.company_name}' not found in SEC ticker database.")

        except Exception as e:
            print(f"Error searching for CIK: {e}")
            raise e


    def _search_filing_index(self):
        """
        Searches the SEC EDGAR database for the latest filing (10-K first, fallback 10-Q) using the company's CIK.
        """

        # Variables to find the latest filing
        now = datetime.now()
        year = now.year
        quarter = (now.month - 1) // 3 + 1

        # URL to the SEC's company index file for Q1 2025 (contains all filings in plain text)
        filing_url = f"https://www.sec.gov/Archives/edgar/full-index/{year}/QTR{quarter}/company.idx"

        try:
            # Response from database
            response = self.session.get(filing_url)

            # Check if the request was successful
            if response.status_code == 200:
                content = response.text.splitlines()

                # Try to find 10-K first
                for line in content:
                    # Skip malformed or short lines
                    if len(line) < 98:
                        continue

                    # Extract the form type and CIK from the fixed-width fields
                    form_type_in_line = line[62:74].strip()
                    cik_in_line = line[74:86].strip()

                    # Check if both form types and CIK match what we're looking for
                    if cik_in_line == self.company_cik and form_type_in_line == "10-K":
                        self.form_type = "10-K"
                        self.file_name = line.rsplit(maxsplit=1)[-1]
                        print("✅ Found latest 10-K")
                        return self.file_name

                # Try the fallback 10-Q if 10-K was not found
                for line in content:
                    # Skip malformed or short lines
                    if len(line) < 98:
                        continue

                    # Extract the form type and CIK from the fixed-width fields
                    form_type_in_line = line[62:74].strip()
                    cik_in_line = line[74:86].strip()

                    # Check if both form types and CIK match what we're looking for
                    if cik_in_line == self.company_cik and form_type_in_line == "10-Q":
                        self.form_type = "10-Q"
                        self.file_name = line.rsplit(maxsplit=1)[-1]
                        print("✅ Found latest 10-Q")
                        return self.file_name

            raise ValueError(f"No recent 10-K or 10-Q filing found for {self.company_name}.")

        except Exception as e:
            print(f"Error searching for filing index: {e}")
            raise e

    def _download_filing(self):
        """
        Downloads the latest filing from the SEC EDGAR database using the company's CIK and file name.
        """

        # Check again for the correct file name
        if not self.file_name:
            raise ValueError("File name not found. Please run _search_filing_index() first.")

        # Construct filing URL
        filing_url = f"https://www.sec.gov/Archives/{self.file_name}"

        try:
            response = self.session.get(filing_url)

            # Check if the request was successful
            if response.status_code == 200:
                content = response.text

                # Build save file name
                now = datetime.now()
                year = now.year
                quarter = (now.month - 1) // 3 + 1
                safe_name = self.company_name.replace(" ", "_").replace("/", "-")
                safe_form = self.form_type.replace("/", "-")
                output_path = os.path.join(self.raw_html_dir, f"{safe_name}_{safe_form}_Q{quarter}_{year}_raw.html")

                # Save the file to the raw_html dir
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(content)

                print(f"✅ Downloaded filing and saved to {output_path}")
                return output_path

            else:
                raise ValueError(f"Failed to download filing. Status code: {response.status_code}")
        except Exception as e:
            print(f"Error downloading filing: {e}")
            raise e

    def _html_to_markdown(self, raw_html_path: str) -> str:
        """
        Parsed the raw HTML filing into the useful sections and saves it as a Markdown file.
        """
        
        filing_date = None
        period_end_date = None
        accession_number = None
        source_url = f"https://www.sec.gov/Archives/{self.file_name}"
        retrieved_at = datetime.now().isoformat()

        # Load raw HTML
        with open(raw_html_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        # Parse and extract plain text
        soup = BeautifulSoup(html_content, "html.parser")
        text = soup.get_text(separator="\n")

        if soup.find("acceptance-datetime"):



            filing_date = soup.find("acceptance-datetime").get_text(strip=True)


        if soup.find("periodofreport"):


            period_end_date = soup.find("periodofreport").get_text(strip=True)


        if self.file_name:


            accession_number = self.file_name.split("/")[-1].replace(".txt", "")





        metadata = {
            "company_name": self.company_name,
            "company_cik": self.company_cik,
            "form_type": self.form_type,
            "filing_date": filing_date,
            "period_end_date": period_end_date,
            "accession_number": accession_number,
            "retrieved_at": retrieved_at,
            "source_url": source_url,
            "tags": ["sec_filing", self.form_type]
        }

        # Determine allowed Items based on the form type
        if self.form_type == "10-K":
            allowed_items = [f"item {i}" for i in range(1, 17)] + ["item 1a", "item 1b", "item 7a", "item 9a", "item 9b", "item 9c"]
            last_item = "16"
        elif self.form_type == "10-Q":
            allowed_items = ["item 1", "item 1a", "item 2", "item 3", "item 4", "item 5", "item 6"]
            last_item = "6"
        else:
            allowed_items = []
            last_item = None

        allowed_items = [item.replace(".", "").lower() for item in allowed_items]

        # Find all "Item" sections
        item_pattern = re.compile(r"Item\s*([0-9]{1,2}[A-Z]?)\s*\.", re.IGNORECASE)
        matches = list(item_pattern.finditer(text))

        extracted_sections = []
        stop_index = None
        real_item6_or_16_count = 0

        for i in range(len(matches)):
            start = matches[i].start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)

            item_title = f"Item {matches[i].group(1)}"
            normalized_title = item_title.lower().replace(".", "")
            item_content = text[start:end].strip()

            # Track when real Item 6 or 16 appears
            if matches[i].group(1).lower() == last_item.lower():
                real_item6_or_16_count += 1
                if real_item6_or_16_count == 2:
                    stop_index = end
                    break  # Stop after the second occurrence

            if normalized_title in allowed_items:
                extracted_sections.append((item_title, item_content))

        # Build the output path
        now = datetime.now()
        year = now.year
        quarter = (now.month - 1) // 3 + 1
        safe_name = self.company_name.replace(" ", "_").replace("/", "-")
        safe_form = self.form_type.replace("/", "-")
        parsed_output_path = os.path.join(self.session_dir, f"{safe_name}_{safe_form}_Q{quarter}_{year}_parsed.md")

        os.makedirs(self.session_dir, exist_ok=True)

        # Save extracted sections to Markdown
        with open(parsed_output_path, "w", encoding="utf-8") as f:
            f.write("---\n")
            f.write(yaml.dump(metadata, sort_keys=False))
            f.write("---\n\n")
            for item_title, item_content in extracted_sections:
                # If stop index is set and this section goes beyond, stop writing
                if stop_index and matches[i].start() >= stop_index:
                    break
                f.write(f"## {item_title}\n\n")
                f.write(item_content)
                f.write("\n\n---\n\n")

        print(f"✅ Successfully parsed and saved important sections to {parsed_output_path}")
        return parsed_output_path

    def get_ticker(self):
        """
        Searches the SEC EDGAR database for the ticker of the given company name.
        """

        search_url = "https://www.sec.gov/files/company_tickers.json"

        if self.company_name == "Samsung Electronics":
            return "SSNLF"
        
        try:
            # Response from database
            response = self.session.get(search_url)
            data = response.json()

            # Check if the request was successful
            if response.status_code == 200:
                # Iterate through each company entry in the JSON
                for entry in data.values():
                    # Check if the given company name (self.company_name) is contained in the company's official title
                    if self.company_name.lower() in entry["title"].lower():
                        # Store and return the matched company's ticker symbol
                        company_ticker = str(entry["ticker"])
                        return company_ticker

            raise ValueError(f"Company name '{self.company_name}' not found in SEC ticker database.")

        except Exception as e:
            print(f"Error searching for Ticker: {e}")
            raise e

    def fetch_filing(self) -> None | str:
        """
        Methods to fetch, download, and parse an SEC filing.
        If the parsed Markdown file already exists, it will not be downloaded again.
        """
        
        # Find the CIK and filing index first
        self._search_cik()
        self._search_filing_index()

        # Build the expected output path FIRST
        now = datetime.now()
        year = now.year
        quarter = (now.month - 1) // 3 + 1
        safe_name = self.company_name.replace(" ", "_").replace("/", "-")
        safe_form = self.form_type.replace("/", "-")
        parsed_output_path = os.path.join(
            self.session_dir,
            f"{safe_name}_{safe_form}_Q{quarter}_{year}_parsed.md"
        )

        # Check if the parsed Markdown already exists
        if os.path.exists(parsed_output_path):
            print(f"✅ Parsed filing already exists at {parsed_output_path}. Skipping fetch.")
            return parsed_output_path

        output_path = self._download_filing()
        self._html_to_markdown(output_path)
