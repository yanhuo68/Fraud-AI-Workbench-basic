# tests/security_tests.py
import logging
import io
import re

# Import logic directly for testing
def mock_validate_sql_query(sql: str) -> bool:
    from utils.security import validate_sql_query
    return validate_sql_query(sql)

def test_sql_validation():
    print("Testing SQL Validation...")
    from utils.security import validate_sql_query, SecurityViolation
    
    # Safe
    assert validate_sql_query("SELECT * FROM transactions") is True
    print("  ✓ Safe SELECT passed")
    
    # Unsafe
    try:
        validate_sql_query("DROP TABLE transactions")
        raise Exception("Failed: DROP TABLE was not blocked!")
    except SecurityViolation:
        print("  ✓ DROP TABLE blocked")

    try:
        validate_sql_query("SELECT * FROM transactions; DELETE FROM transactions")
        raise Exception("Failed: Chained DELETE was not blocked!")
    except SecurityViolation:
        print("  ✓ Chained DELETE blocked")

def test_log_masking():
    print("Testing Log Masking...")
    from config.logging_conf import SensitiveDataFilter
    
    logger = logging.getLogger("test_masking")
    logger.setLevel(logging.INFO)
    
    log_capture = io.StringIO()
    handler = logging.StreamHandler(log_capture)
    handler.addFilter(SensitiveDataFilter())
    logger.addHandler(handler)
    
    openai_key = "sk-1234567890abcdef1234567890abcdef123456"
    logger.info(f"Using OpenAI key: {openai_key}")
    
    log_output = log_capture.getvalue()
    if openai_key in log_output:
        raise Exception("Failed: API Key was NOT masked in logs!")
    if "[MASKED_KEY]" not in log_output:
        raise Exception("Failed: [MASKED_KEY] placeholder missing in logs!")
    print("  ✓ API Key masked successfully")

if __name__ == "__main__":
    try:
        test_sql_validation()
        test_log_masking()
        print("\nAll security verifications passed successfully!")
    except Exception as e:
        print(f"\n❌ Security Test Failed: {e}")
        exit(1)
