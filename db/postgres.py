import psycopg
from langgraph.checkpoint.postgres import PostgresSaver
from dotenv import load_dotenv
import os 

load_dotenv()
db_url = os.getenv("DATABASE_URI")


################################ DATABASE CONNECTION ##################################
# DB Connection 
_conn = psycopg.connect(db_url,autocommit=True)
checkpointer = PostgresSaver(_conn)
checkpointer.setup()