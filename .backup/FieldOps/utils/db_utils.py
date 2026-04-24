# /home/genaidevassetv1/logesh/fieldOps/Fieldops/utils/db_utils.py

import pymysql
import pandas as pd
from typing import Dict, List, Union, Tuple, Any
from Fieldops.config import DB_CONFIG # Absolute import from Fieldops.config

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
    """Executes a MySQL query using pymysql for LangGraph."""
    conn = None
    cursor = None
    try:
        conn = pymysql.connect(**DB_CONFIG)
        if conn is None:
            error_message = "Failed to connect to MySQL"
            print(error_message)
            return {"query_result": [], "query_columns": [], "error": error_message}
        cursor = conn.cursor()
        if cursor is None:
            error_message = "Failed to create a cursor"
            print(error_message)
            return {"query_result": [], "query_columns": [], "error": error_message}
        
        # --- DEBUG PRINT STATEMENTS ADDED HERE ---
        print(f"DEBUG: execute_query_lg - Query received: {query}")
        print(f"DEBUG: execute_query_lg - Values received: {values}")
        # --- END DEBUG ADDITIONS ---

        cursor.execute(query, values)
        
        # For SELECT queries, fetch results
        if query.strip().upper().startswith(("SELECT", "SHOW")):
            results = cursor.fetchall()
            columns = [col[0] for col in cursor.description] if cursor.description else []
            
            # --- DEBUG PRINT STATEMENTS ADDED HERE ---
            print(f"DEBUG: execute_query_lg - Raw fetchall results: {results}")
            print(f"DEBUG: execute_query_lg - Columns fetched: {columns}")
            # --- END DEBUG ADDITIONS ---

            return {"query_result": results, "query_columns": columns, "error": None}
        else:
            # For INSERT, UPDATE, DELETE, etc., commit changes
            conn.commit()
            return {"query_result": [], "query_columns": [], "error": None}

    except pymysql.Error as err:
        error_message = f"MySQL Query Error: {err}"
        print(error_message)
        return {"query_result": [], "query_columns": [], "error": error_message}
    except Exception as e:
        error_message = f"Unexpected error during query execution: {e}"
        print(error_message)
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
        except pymysql.Error as err:
            print(f"Error fetching table names: {err}")
            return []
        except Exception as e:
            print(f"Unexpected error fetching table names: {e}")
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
        except pymysql.Error as err:
            print(f"Error describing table {table_name}: {err}")
            return []
        except Exception as e:
            print(f"Unexpected error describing table {table_name}: {e}")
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

def update_record_mysql(table_name: str, id_column: str, record_id: str, updates: Dict) -> bool:
    """Updates a record in a MySQL table."""
    conn = None
    cursor = None
    try:
        conn = get_mysql_connection()
        if conn is None:
            print("Failed to connect to MySQL for update.")
            return False
        cursor = conn.cursor()

        set_clauses = []
        update_values = []
        for col, val in updates.items():
            set_clauses.append(f"`{col}` = %s")
            update_values.append(val)
        
        update_values.append(record_id) # Add the ID for the WHERE clause

        sql_query = f"UPDATE `{table_name}` SET {', '.join(set_clauses)} WHERE `{id_column}` = %s"
        
        print(f"DEBUG: update_record_mysql - SQL Query: {sql_query}")
        print(f"DEBUG: update_record_mysql - Update Values: {update_values}")

        cursor.execute(sql_query, tuple(update_values))
        conn.commit()
        print(f"Record {record_id} in {table_name} updated successfully.")
        return True
    except pymysql.Error as err:
        print(f"MySQL Update Error: {err}")
        return False
    except Exception as e:
        print(f"Unexpected error during update: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()