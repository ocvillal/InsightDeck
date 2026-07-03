import os
from dotenv import load_dotenv

class Config:
    def __init__(self):
        load_dotenv()  # Load the .env file at once when initializing

        # Define required environment variables here
        required_keys = [
            "USER_EMAIL",
        ]

        # Create a dictionary to store them
        self.env_vars = {}

        for key in required_keys:
            value = os.getenv(key)
            if not value:
                raise EnvironmentError(f"Environment variable '{key}' not set")
            self.env_vars[key] = value

    def get(self, key: str) -> str:
        """
        Retrieve a specific environment variable by key.
        """
        return self.env_vars.get(key)

