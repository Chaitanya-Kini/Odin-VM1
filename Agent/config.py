import os

# MySQL Database Configuration
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": "root",
    "passwd": "MyP@ssw0rd!",
    "db": "odin", # NOTE: Your database is "odin", not "temp". Be sure to change this.
    "port": 3306,
    "charset": "utf8mb4",
    "collation": "utf8mb4_unicode_ci"
}

# LLM Settings
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.1:latest")
LLM_TEMP_SQL_GENERATION = float(os.getenv("LLM_TEMP_SQL_GENERATION", 0.0))
LLM_TEMP_SQL_REFINEMENT = float(os.getenv("LLM_TEMP_SQL_REFINEMENT", 0.0))