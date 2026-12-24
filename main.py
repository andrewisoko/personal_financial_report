import asyncio
from data.extract.banks.bank_statements.outlook_extract import Outlook
from data.extract.banks.claude_extract import Claude_Agent
from data.load.cm_run_all import LoadCurrentMonth
from data.load.history_run_all import LoadHistory



def orchestra():

    outlook = Outlook()
    load_cm = LoadCurrentMonth()
    load_history = LoadHistory()
    agent = Claude_Agent()
    
    
    statements = outlook.mic_api_get_statements()
  
    asyncio.run(agent.claude_extracts_docs("barclays"))   
    asyncio.run(agent.claude_extracts_docs("wise"))   
    asyncio.run(agent.claude_extracts_docs("monzo"))   
    
    if statements == "Current month":
        load_cm.cm_df_to_postgres()
    elif statements == "History":
        load_history.history_df_to_postgres()
    


if __name__ == "__main__":
    orchestra()