# Imports
import bcrypt, os, logging
import datetime
from backend.database_management.supabase_data_management import insertion_to_supabase, fetch_from_supabase 
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Environment variables
table_name = os.environ.get("SUPABASE_USER_TABLE_NAME")

def create_new_user(username, password):
    """
    Creates a new user in the Supabase database with the provided username and password.
    Args:
        username (str): The desired username for the new user.
        password (str): The desired password for the new user.
    """
    if fetch_from_supabase(table_name, {"user_id": username}).data:
        logging.info(f"User '{username}' already exists.")
        return "User already exists."

    hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    
    user_data = {
        "user_id": username,
        "password": hashed_password,
        "created_at": datetime.datetime.now().isoformat()
    }
    insertion_to_supabase(table_name, user_data)
    logging.info(f"User '{username}' created successfully.")
    return "User created successfully."

def verify_user(username, password):
    """
    Verifies a user's credentials against the stored data in the Supabase database.
    Args:
        username (str): The username of the user to verify.
        password (str): The password provided for verification.
    """
    response = fetch_from_supabase(table_name, {"user_id": username})
    if not response.data:
        logging.info(f"User '{username}' not found.")
        return False

    stored_hashed_password = response.data[0]["password"].encode("utf-8")
    logging.info(f"Verifying user '{username}' with provided password.")
    return bcrypt.checkpw(password.encode("utf-8"), stored_hashed_password)


# if __name__ == "__main__":
#     create_new_user("test_user", "secure_password123")
#     print(verify_user("test_user", "secure_passwrd123"))