# utils/security.py
import re
import logging

logger = logging.getLogger(__name__)

class SecurityViolation(Exception):
    """Exception raised for security violations in generated queries."""
    pass

def validate_sql_query(sql: str) -> bool:
    """
    Validates a generated SQL query for security risks.
    Ensures it is a SELECT statement and doesn't contain forbidden keywords.
    """
    if not sql:
        return False
        
    query = sql.strip().upper()
    
    # 1. Must start with SELECT
    if not query.startswith("SELECT"):
        logger.warning(f"Security Block: Query does not start with SELECT. Query: {sql}")
        raise SecurityViolation("Only SELECT statements are allowed.")
        
    # 2. Forbidden keywords (data mutation or system commands)
    forbidden = [
        "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", 
        "GRANT", "REVOKE", "ATTACH", "DETACH", "PRAGMA", "EXEC"
    ]
    
    for word in forbidden:
        # Use regex to match whole words only to avoid false positives (e.g., in column names)
        pattern = rf"\b{word}\b"
        if re.search(pattern, query):
            logger.warning(f"Security Block: Forbidden keyword '{word}' detected. Query: {sql}")
            raise SecurityViolation(f"Forbidden keyword '{word}' detected in query.")
            
    return True
