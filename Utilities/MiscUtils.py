import pandas as pd
from typing import Annotated, Callable, Any
from functools import wraps
import yfinance as yf

SavePathType = Annotated[str, "File path to save data. If None, data is not saved."]

def decorate_all_methods(decorator):
    """
    A class decorator that applies a given decorator to all callable methods in a class.

    Args:
        decorator (callable): The decorator function to be applied to all methods.

    Returns:
        callable: A class decorator function that when applied to a class, decorates all its methods.

    This decorator function is used to automatically apply a given decorator to all methods
    within a class, reducing boilerplate code and ensuring consistent decoration across
    all class methods. It works by iterating through all attributes of the class and
    applying the decorator to any callable attributes (methods).
    """
    def class_decorator(cls):
        for attr_name, attr_value in cls.__dict__.items():
            if callable(attr_value):
                setattr(cls, attr_name, decorator(attr_value))
        return cls
    return class_decorator

def init_ticker(func: Callable) -> Callable:
    """
    Decorator to initialize yf.Ticker and pass it to the function.
    """

    @wraps(func)
    def wrapper(symbol: Annotated[str, "ticker symbol"], *args, **kwargs) -> Any:
        ticker = yf.Ticker(symbol)
        return func(ticker, *args, **kwargs)

    return wrapper