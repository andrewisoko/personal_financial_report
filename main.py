from data.extract.banks.bank_statements.outlook_extract import Outlook
from data.extract.banks.claude_extract import Claude_Agent
from data.load.cm_run_all import LoadCurrentMonth
from data.load.history_run_all import LoadHistory




def orchestra():

    outlook = Outlook()
    agent = Claude_Agent()
    load_cm = LoadCurrentMonth()
    load_history = LoadHistory()
    
    statements = outlook.get_statements()
    agent.claude_extracts_docs()
    
    if statements == "Current month":
        load_cm.cm_df_to_sql()
    elif statements == "History":
        load_history()
    


if __name__ == "__main__":
    orchestra()