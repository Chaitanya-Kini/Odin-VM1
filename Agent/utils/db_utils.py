# Agent/utils/db_utils.py

import pymysql
import json
from typing import Dict, List, Union, Tuple, Any
from Agent.config import DB_CONFIG

def get_mysql_connection():
    """Establishes and returns a MySQL connection."""
    try:
        mydb = pymysql.connect(**DB_CONFIG, connect_timeout=5)
        print("MySQL connection successful.")
        return mydb
    except pymysql.Error as err:
        print(f"Error: Could not connect to MySQL: {err}")
        return None
    except Exception as e:
        print(f"Unexpected error during MySQL connection: {e}")
        return None

def execute_query_lg(query: str, values: Union[List, Tuple, None] = None) -> Dict:
    """Executes a MySQL query for LangGraph."""
    conn = None
    cursor = None
    try:
        conn = get_mysql_connection()
        if conn is None:
            error_message = "Failed to connect to MySQL"
            return {"query_result": [], "query_columns": [], "error": error_message}
        cursor = conn.cursor()

        cursor.execute(query, values)

        if query.strip().upper().startswith(("SELECT", "SHOW")):
            results = cursor.fetchall()
            columns = [col[0] for col in cursor.description] if cursor.description else []
            return {"query_result": results, "query_columns": columns, "error": None}
        else:
            conn.commit()
            return {"query_result": [], "query_columns": [], "error": None}

    except pymysql.Error as err:
        error_message = f"MySQL Query Error: {err}"
        return {"query_result": [], "query_columns": [], "error": error_message}
    except Exception as e:
        error_message = f"Unexpected error during query execution: {e}"
        return {"query_result": [], "query_columns": [], "error": error_message}
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

def get_all_table_names() -> List[str]:
    """Fetches all table names from the MySQL database."""
    mydb = get_mysql_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            return tables
        except Exception as e:
            print(f"Error fetching table names: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if mydb: mydb.close()
    return []

def get_table_columns(table_name: str) -> List[str]:
    """Fetches column names for a given table from the MySQL database."""
    mydb = get_mysql_connection()
    if mydb:
        cursor = mydb.cursor()
        try:
            cursor.execute(f"DESCRIBE `{table_name}`")
            columns = [row[0] for row in cursor.fetchall()]
            return columns
        except Exception as e:
            print(f"Error describing table {table_name}: {e}")
            return []
        finally:
            if cursor: cursor.close()
            if mydb: mydb.close()
    return []

def get_db_schema() -> str:
    """Retrieves the schema of all tables in the database."""
    table_names = get_all_table_names()
    if not table_names:
        print("No tables found in the database.")
        return "No tables found in the database."
    schema_info = ""
    for table_name in table_names:
        columns = get_table_columns(table_name)
        if columns:
            schema_info += f"Table: {table_name} (Columns: {', '.join(columns)})\n"
    return schema_info
