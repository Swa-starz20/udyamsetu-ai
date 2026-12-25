from langgraph.checkpoint.postgres import PostgresSaver

from .config import settings


if __name__ == "__main__":
    with PostgresSaver.from_conn_string(settings().checkpoint_database_url) as saver:
        saver.setup()
    print("PostgreSQL LangGraph checkpoints initialized.")
