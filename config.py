import os
from dotenv import load_dotenv

load_dotenv()

# Open WebUI Settings
OPENWEBUI_API_URL = os.getenv("OPENWEBUI_API_URL", "http://localhost:3000/api")
OPENWEBUI_API_KEY = os.getenv("OPENWEBUI_API_KEY", "none")
OPENWEBUI_MODEL_ID = os.getenv("OPENWEBUI_MODEL_ID", "gpt-4o-mini") # or llama3, etc.

# Gradio Settings
GRADIO_SERVER_NAME = os.getenv("GRADIO_SERVER_NAME", "0.0.0.0")
GRADIO_SERVER_PORT = int(os.getenv("GRADIO_SERVER_PORT", 7860))
