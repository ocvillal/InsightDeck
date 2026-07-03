import bm25s
from langchain_ollama.chat_models import ChatOllama
from langchain.tools import tool
from Utilities.PromptUtils import PromptUtils
from Utilities.SECUtils import SECUtils
from Utilities.VectorDBManager import VectorDBManager
from Tools.FinanceTool import run_yfinance_tool
from Tools.FilingLoader import get_filing
from Tools.Scraping import scraper_tool
from llama_index.core import Document
from llama_index.core.prompts import PromptTemplate
from llama_index.core import VectorStoreIndex
from sklearn.preprocessing import minmax_scale
from llama_index.embeddings.ollama import OllamaEmbedding
import logging

logger = logging.getLogger(__name__)

class SearchAgent:
    """
    SearchAgent combines BM25 keyword-based retrieval with LLM-based semantic search
    to answer queries over SEC 10-K and 10-Q filings.
    """

    def __init__(self, company_name: str, vector_db: VectorDBManager):
        """
        Initialize the SearchAgent.

        Args:
            company_name (str): Company whose SEC filings should be searched.
            vector_db (VectorDBManager): VectorDBManager instance containing the session's data.
        """

        # Initialize parameters
        self.company_name = company_name
        self.vector_db = vector_db
        self.vector_index = self.vector_db.get_index()
        self.bm25_index = self.vector_db.get_bm25()
        self.embedding_model = OllamaEmbedding(model_name="embeddinggemma")

        ticker = SECUtils(company_name=company_name).get_ticker()
        self.ticker = ticker.upper() if ticker else None

        self.llm = ChatOllama(model="llama3.2:1b")        # Main orchestration LLM
        self.search_agent = ChatOllama(model="gemma3:4b") # For semantic summarization

        # Bind the query tool (BM25 + LLM hybrid search) to the agent
        self.query_tool = self._create_query_tool()
        self.model_with_tools = self.llm.bind_tools([
            self.query_tool,
            run_yfinance_tool,
            get_filing,
            scraper_tool
        ],
            tool_choice="Auto"
        )

    def _metadata_boost(self, query: str, metadata: dict) -> float:
        """
            Compute a metadata relevance boost based on query content.

            Returns a multiplicative factor between 0.9 and 1.3.
        """
        query_lower = query.lower()
        boost = 1.0

        # Company relevance
        if metadata.get("company_name") and metadata["company_name"].lower() in query_lower:
            boost += 0.2

        # Form type relevance (e.g., "10-K" or "10-Q" mentioned)
        if metadata.get("form_type") and metadata["form_type"].lower() in query_lower:
            boost += 0.1

        # Temporal cues
        if any(word in query_lower for word in ["recent", "latest", "most recent", "this quarter", "current quarter"]):
            # Recent filings get a small boost
            filing_date = metadata.get("filing_date")
            if filing_date and filing_date.isdigit():
                year = int(filing_date[:4])
                if year >= 2024:
                    boost += 0.1

        return min(boost, 1.3)
    
    def _hybrid_search(self, query: str) -> str:
        """
        Perform a hybrid search:
        1. Retrieve top-k documents using BM25.
        2. Build a temporary VectorStoreIndex over the retrieved documents.
        3. Perform semantic querying using the LLM.

        Args:
            query (str): The user's query.

        Returns:
            str: The best matching response based on the retrieved filings.
        """

        # BM25 retrieval
        query_tokens = bm25s.tokenize(query)
        bm25_docs, bm25_scores = self.bm25_index.retrieve(query_tokens, k=10)

        query_engine = self.vector_index.as_retriever(
            similarity_top_k=1,
            embed_model=self.embedding_model
        )
        vector_nodes = query_engine.retrieve(query)

        bm25_results = []
        for doc, score in zip(bm25_docs.flatten().tolist(), bm25_scores.flatten().tolist()):
            meta = getattr(doc, "metadata", {})
            boost = self._metadata_boost(query, meta)
            bm25_results.append({
                "text": doc.text if hasattr(doc, "text") else doc,
                "metadata": meta,
                "score": float(score) * boost,
                "source": "bm25"
            })

        vector_results = []
        for node in vector_nodes:
            meta = getattr(node.node, "metadata", {})
            boost = self._metadata_boost(query, meta)
            vector_results.append({
                "text": node.node.text,
                "metadata": meta,
                "score": float(node.score) * boost,
                "source": "vector"
            })


        # Normalize scores
        all_scores = [r["score"] for r in bm25_results + vector_results]
        norm_scores = minmax_scale(all_scores)

        for i, result in enumerate(bm25_results + vector_results):
            result["score"] = norm_scores[i]

        # Combine and rerank
        top_k = 5
        merged_results = sorted(bm25_results + vector_results, key=lambda r: r["score"], reverse=True)
        top_docs = [Document(text=r["text"]) for r in merged_results[:top_k]]

        temp_index = VectorStoreIndex.from_documents(
            top_docs,
            embed_model=self.embedding_model
        )

        # Custom prompt for summarization or question answering
        build_prompt = PromptUtils(query).get_index_prompt()
        custom_prompt = PromptTemplate(build_prompt)

        semantic_engine = temp_index.as_query_engine(
            llm=self.search_agent,
            text_qa_template=custom_prompt
        )
        # Run the Semantic query
        final_response = semantic_engine.query(query)
        return str(final_response)
    
    def _create_query_tool(self):
        """
        Create a LangChain-compatible tool that wraps hybrid search.

        Returns:
            Tool: A callable tool that performs hybrid SEC search.
        """

        @tool(
            "query_tool",
            description="Searches the session_data folder and retrieves relevant information. Input is a question or a statement asking for a slide "
                        "title or information on an item."
        )
        def _query_document(query: str) -> str:
            return self._hybrid_search(query)

        return _query_document
    
    def financial_data_helper(self, prompt: str) -> str:
        """
        Helper function to determine which financial data function to use based on the prompt.
        
        Args:
            prompt (str): The user's query about financial data
            
        Returns:
            str: The appropriate financial data function to use
        """
        # Create a system message to help the LLM determine the appropriate function
        system_message = """You are a financial data function selector. Based on the user's query, 
        determine which of these functions is most appropriate:
        - get_stock_data: For general stock price and market data
        - get_stock_info: For basic company information
        - get_company_info: For detailed company information
        - get_stock_dividends: For dividend information
        - get_income_stmt: For income statement data
        - get_balance_sheet: For balance sheet data
        - get_cash_flow: For cash flow statement data
        - get_analyst_recommendations: For analyst ratings and recommendations
        
        Respond with ONLY the function name, nothing else."""
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": prompt}
        ]
        
        response = self.llm.invoke(messages)
        return response.content.strip()
    
    def run_wrapper(self):
        @tool(description="Returns an LLM response to a query that gathers data based on company SEC filings and internet searches")
        def run(prompt: str, force_query: bool = False) -> str:
            """
            Executes the search workflow.

            1. Prompts the LLM with a user query and system instructions.
            2. Allows the LLM to optionally call the `_query_document` tool.
            3. Passes tool output back into the LLM for contextual response.

            Args:
                prompt (str): The query to process
                force_query (bool, optional): Force a query tool search regardless of prompt. Defaults to False.

            Returns:
                str: Final content returned by the model.
            """
            self.vector_db.refresh()
            self.bm25_index = self.vector_db.get_bm25()

            prompt_utils = PromptUtils(prompt)
            messages = prompt_utils.get_search_prompt(self.ticker)

            print("== == == SEARCH AGENT CALLED == == ==\n")
            response = self.model_with_tools.invoke(messages)


            # Handle tool call if LLM requests one
            if response.tool_calls:
                try:
                    for tool_call in response.tool_calls:
                        # Support both dict and object-based formats
                        tool_name = (
                            tool_call.get("name")
                            if isinstance(tool_call, dict)
                            else getattr(tool_call, "name", None)
                        )
                        tool_args = (
                            tool_call.get("args")
                            if isinstance(tool_call, dict)
                            else getattr(tool_call, "args", {})
                        )

                        print(f"== == == [INFO] Tool request received: {tool_name} with args {tool_args} == == ==\n")

                        # SEC hybrid search tool
                        if tool_name == "query_tool" or force_query:
                            print("== == == QUERYING FILE STARTED == == ==\n")
                            # Run the tool
                            if force_query:
                                tool_output = self.query_tool.invoke(prompt)
                            else:
                                query_text = tool_args["query"]
                                tool_output = self.query_tool.invoke(query_text)
                            
                            print("\n== == == QUERYING FILE COMPLETE == == ==\n")
                            return tool_output
                        # yFinance tool
                        elif tool_name == "financial_data_tool":
                            print("== == == FETCHING FINANCIAL DATA STARTED == == ==\n")
                            method = self.financial_data_helper(prompt)
                            tool_args["method"] = method
                            run_yfinance_tool.invoke(tool_args)
                            print("== == == FETCHING FINANCIAL DATA COMPLETE == == ==\n")
                        # Fetch filings tool
                        elif tool_name == "sec_tool":
                            print("== == == SEC Tool called == == ==\n")
                            tool_args["company_name"] = self.company_name
                            get_filing.invoke(tool_args)
                            print("== == == SEC Tool COMPLETE == == ==\n")
                        # Scraper tool
                        elif tool_name == "scraper_tool":
                            print("== == == Scraper Tool called == == ==\n")
                            scraper_tool.invoke(tool_args)
                            print("== == == Scraper Tool COMPLETE == == ==\n")
                        else:
                            print(f"== == == [WARN] Unrecognized tool: {tool_name} == == ==")
                            return f"== == == [ERROR] Unknown tool: {tool_name} == == ==\n"
                except Exception as e:
                    logger.warning(f"Error in search agent: {str(e)} Force query: {force_query}")

            return response.content
        
        return run
    
