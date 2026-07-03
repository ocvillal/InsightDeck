import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import hashlib
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from langchain.tools import tool

class Scraper:
    """
   Scraper class to search for web pages based on a query, download HTML content, extract readable text,
   and convert it into Markdown files for use in document processing or indexing systems.
   """

    def __init__(self):
        """Initialize file paths and setup directories."""

        self.links = None
        self.raw_html_dir = os.path.join(os.path.dirname(__file__),"..", "data", "raw_html")
        os.makedirs(self.raw_html_dir, exist_ok=True)
        self.host = None
        self.file_paths = None

    def _search_web(self, query: str) -> list[dict]:
        """
        Perform a DuckDuckGo search for the given query and return top link result.

        Args:
            query (str): Search query string.

        Returns:
            list[dict]: A list of dictionaries containing title and href of results.
        """

        options = Options()
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

        try:
            search_url = f"https://www.bing.com/search?q={query}&form=HDRSC"
            driver.get(search_url)
            time.sleep(2)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            results = soup.select("li.b_algo h2 a")

            self.links = []
            for result in results[:5]:
                href = result.get("href")
                title = result.get_text()
                if href and title:
                    self.links.append({"title": title, "href": href})
        except Exception as e:
            print(f"== == == [ERROR] Bing search failed: {e} == == ==")
            self.links = []

        finally:
            driver.quit()

    def _safe_filename(self, url) -> str:
        """
        Generate a safe, unique filename for a given URL using the host name and a hash.

        Args:
            url (str): Target URL.

        Returns:
            str: Safe filename string.
        """

        parsed = urlparse(url)
        self.host = parsed.netloc.replace(".", "_")
        path_hash = hashlib.md5(url.encode("utf-8")).hexdigest()
        return f"{self.host}_{path_hash}_raw.html"

    def _save_pages(self):
        """
        Fetch the web pages from previously collected links and save their raw HTML locally.
        """

        self.file_paths = []
        for link in self.links:
            url = link["href"]
            if not url:
                continue
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    filename = self._safe_filename(url)
                    filepath = os.path.join(self.raw_html_dir, filename)
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(response.text)
                    print(f"Saved: {filename}")
                    self.file_paths.append({
                        "title": link["title"],
                        "file_path": filepath,
                    })
                    break
                else:
                    print(f"== == == [WARN] Failed to fetch {url} - Status Code: {response.status_code} == == ==\n")
            except Exception as e:
                print(f"== == == [ERROR] Exception while fetching {url}: {e} == == ==\n")

    def _html_to_markdown(self):
        """
        Convert saved HTML pages to plain Markdown text and store them in the session_data directory.
        """

        output_dir = os.path.join(os.path.dirname(__file__),"..", "data", "session_data")
        os.makedirs(output_dir, exist_ok=True)

        for file_info in self.file_paths:
            raw_html_path = file_info["file_path"]
            try:
                with open(raw_html_path, "r", encoding="utf-8") as f:
                    html_content = f.read()

                soup = BeautifulSoup(html_content, "html.parser")
                text = soup.get_text(separator="\n")

                cleaned_text = "\n".join(
                    line.strip() for line in text.splitlines() if line.strip()
                )

                base_name = os.path.splitext(os.path.basename(raw_html_path))[0]
                output_path = os.path.join(output_dir,  f"{base_name}.md")

                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(cleaned_text)

                print(f"== == == [INFO] Markdown saved: {base_name}.md == == ==\n")

            except Exception as e:
                print(f"== == == [ERROR] Failed to parse HTML file {raw_html_path}: {e} == == ==\n")

    def scrape(self, query: str):
        """
        The main entry point for scraping workflow: search -> download -> convert to markdown.

        Args:
            query (str): The query to use for web search.
        """
        print(f"== == == [INFO] Starting web scrape for query: '{query}' == == ==\n")
        self._search_web(query)
        self._save_pages()
        self._html_to_markdown()
        print("== == == [INFO] Web scraping pipeline completed successfully. == == ==\n")

@tool("scraper_tool", description="Scrape web pages based on a query")
def scraper_tool(query: str):
    """
    LangChain-compatible tool for invoking the Scraper workflow on a query.

    Args:
        query (str): The query to search and scrape.

    Returns:
        str: Confirmation message after scraping completes.
    """

    scraper = Scraper()
    scraper.scrape(query)
    return (
        f" == == == Scraping completed for query: {query} == == =="
    )

if __name__ == "__main__":
    scraper = Scraper()
    scraper.scrape("What is the public sentiment of Tesla?")