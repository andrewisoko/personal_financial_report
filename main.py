"""local-only app version 1.0"""


import asyncio
from data.extract.banks.bank_statements.gmail_extract import Gmail
from data.extract.banks.claude_extract import Claude_Agent
from data.load.cm_run_all import LoadCurrentMonth
from data.load.history_run_all import LoadHistory
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())  # finds .env in this folder or any parent folder

def orchestra():

    gmail = Gmail()
    load_cm = LoadCurrentMonth()
    load_history = LoadHistory()
    agent = Claude_Agent()
    
    
    statements = gmail.get_statements()
    if statements == "No statement submitted":
        print(statements)
        return
  
    asyncio.run(agent.claude_extracts_docs("barclays"))   
    asyncio.run(agent.claude_extracts_docs("wise"))   
    asyncio.run(agent.claude_extracts_docs("monzo"))   
    
    if statements == "Current month":
        load_cm.cm_df_to_postgres()
    elif statements == "History":
        load_history.history_df_to_postgres()
    


if __name__ == "__main__":
    orchestra()
    
    
