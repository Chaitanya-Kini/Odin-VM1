# /home/genaidevassetv1/logesh/fieldOps/Fieldops/config.py

import os

# MySQL Database Configuration
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": "root",
    "passwd": "MyP@ssw0rd!",
    "db": "odin",
    "port": 3306,
    "charset": "utf8mb4",             # Ensure consistent character encoding
    "collation": "utf8mb4_unicode_ci" # Use a common, usually case-insensitive collation
}

# VectorDB Configuration Path
VECTOR_STORE_PATH = os.getenv("VECTOR_STORE_PATH", "./vectorstore")

# LLM Settings (can be used by all agents)
#LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-r1:7b") # Ensure this model name is available in your Ollama setup
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:latest") # Ensure this model name is available in your Ollama setup
LLM_TEMP_ROUTER = float(os.getenv("LLM_TEMP_ROUTER", 0.0)) # Low temperature for router
LLM_TEMP_GENERAL = float(os.getenv("LLM_TEMP_GENERAL", 0.7)) # Higher temperature for general LLM
LLM_TEMP_SQL_GENERATION = float(os.getenv("LLM_TEMP_SQL_GENERATION", 0.0)) # Low temperature for SQL generation
LLM_TEMP_SQL_REFINEMENT = float(os.getenv("LLM_TEMP_SQL_REFINEMENT", 0.0)) # Low temperature for prompt refinement
