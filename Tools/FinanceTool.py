from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import Optional
from Utilities.YFinanceUtils import YFinanceUtils
import os

# Define the input schema for the tool
class FinanceToolInput(BaseModel):
    method: str = Field(description="The name of the method to call (e.g., 'get_stock_info', 'get_income_stmt').")
    symbol: str = Field(description="The stock ticker symbol")
    start_date: Optional[str] = Field(default=None, description="Start date for time series queries (YYYY-mm-dd).")
    end_date: Optional[str] = Field(default=None, description="End date for time series queries (YYYY-mm-dd).")

# Define the tool
@tool("financial_data_tool", args_schema=FinanceToolInput)
def run_yfinance_tool(method: str, symbol: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> str:
    """
    Dispatches a yfinance utility function based on the method identifier and parameters.
    """

    # Ensure the output folder exists
    output_dir = os.path.join(os.path.dirname(__file__),"..", "data", "finance_data")
    os.makedirs(output_dir, exist_ok=True)

    # Define save path
    filename = f"{symbol}_{method}.csv"

    # Before saving the file, check if it already exists
    if os.path.exists(os.path.join(output_dir, filename)):
        return f"File '{filename}' already exists in '{output_dir}'. SKIPPING...\n"
    else:
        print(f"Saving file '{filename}' to '{output_dir}'...\n")
        save_path = os.path.join(output_dir, filename)

    # Map of available method names to actual functions
    dispatch = {
        "get_stock_data": lambda: YFinanceUtils.get_stock_data(symbol, start_date, end_date, save_path),
        "get_stock_info": lambda: YFinanceUtils.get_stock_info(symbol),
        "get_company_info": lambda: YFinanceUtils.get_company_info(symbol, save_path),
        "get_stock_dividends": lambda: YFinanceUtils.get_stock_dividends(symbol, save_path),
        "get_income_stmt": lambda: YFinanceUtils.get_income_stmt(symbol, save_path),
        "get_balance_sheet": lambda: YFinanceUtils.get_balance_sheet(symbol, save_path),
        "get_cash_flow": lambda: YFinanceUtils.get_cash_flow(symbol, save_path),
        "get_analyst_recommendations": lambda: YFinanceUtils.get_analyst_recommendations(symbol),
    }

    if method not in dispatch:
        return f"Invalid method '{method}'. Choose from: {', '.join(dispatch.keys())}"

    try:
        result = dispatch[method]()
        return result.to_string() if hasattr(result, "to_string") else str(result)
    except Exception as e:
        return f"Error calling method '{method}': {str(e)}"
