import asyncio
from claude_agent_sdk import query,ClaudeAgentOptions
from pathlib import Path
import os
from dotenv import load_dotenv



class Claude_Agent:
    
    def __init__(self):
            pass
        
    async def claude_extracts_docs(self,bank_name):
        
            env_path = Path(__file__).resolve().parents[3] / ".env"
            load_dotenv(env_path, override=True)

            key = os.getenv("ANTHROPIC_API_KEY")
            if not key:
                raise RuntimeError(f"ANTHROPIC_API_KEY not found in {env_path}")
            print(f"API key loaded, ends in ...{key[-4:]}")
            
            
            options = ClaudeAgentOptions(
                    allowed_tools=["Read", "Write", "Bash"],
                    permission_mode="acceptEdits",
                )
        
            CLAUDE_DEF_PROMPT = f"""
                    You are working inside the project directory.

                    INPUT DIRECTORY:
                    data/banks_doc_to_excel/banks/bank_statements/{bank_name}

                    OUTPUT DIRECTORY:
                    data/banks_doc_to_excel/extract/{bank_name}_excel/

                    TASK:
                    
                    1. Find every PDF in the input directory.
                    
                    2. Extract the table from every PDF.
                    
                    3. The required columns are:
                    
                    - Barclays:
                        Date
                        Description
                        Money Out
                        Money In
                        Balance
                        
                    - Monzo:
                        Date
                        Description
                        (GBP) Amount
                        (GBP) Balance
                        
                    - Wise:
                        Description
                        Incoming
                        Outgoing
                        Amount

                    4. Use Python with pdfplumber/pandas/openpyxl if useful.

                    5. Update the already existing workbooks: data/banks_doc_to_excel/extract/{bank_name}_excel/.

                    6. Create one worksheet for each new monthly period.

                    7. Do not merely describe what you would do. Actually perform the extraction
                    and update the Excel file.

                    8. If you encounter an error, investigate it and try another approach.
                    
                    9. Once succeeded add all the barclays end balance on file: /personal_financial_report/blc_balances.py

                    10. At the end, report:
                    - number of PDFs processed
                    - number of transactions extracted
                    - Excel file path
                    - worksheets created
                    - any errors encountered
            """
        
            async for message in query(prompt= CLAUDE_DEF_PROMPT,options=options):
                    print(message)

claude_agent = Claude_Agent()

asyncio.run(claude_agent.claude_extracts_docs("barclays"))   
asyncio.run(claude_agent.claude_extracts_docs("wise"))   
asyncio.run(claude_agent.claude_extracts_docs("monzo"))   