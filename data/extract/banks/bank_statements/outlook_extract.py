import win32com.client
import os
from dotenv import load_dotenv
from pathlib import Path


class Outlook:
    
    def __init__(self):
        pass
    
    def get_statements(self):
        
        load_dotenv()
        
        outlook = win32com.client.Dispatch("Outlook.Application").GetNamespace("MAPI")
        target_account = os.getenv("EMAIL")
        
        save_dir = Path(__file__).parent
        statement_folder = outlook.Folders[target_account].Folders["Statements"]
        count_files = [ attachment for msg in statement_folder.Items for attachment in msg.Attachments if attachment.FileName.lower().endswith(".pdf")]
        
        for msg in statement_folder.Items:
            if msg.Class == 43 and len(count_files) == 3:
                for attachment in msg.Attachments:
                    if attachment.FileName.lower().endswith(".pdf"):
                        file_path = os.path.join(save_dir, attachment.FileName)
                        attachment.SaveAsFile(file_path)
                        print(f"Saved: {attachment.FileName}")
                    
                return "Current month"
            
            elif msg.Class == 43 and len(count_files) > 3:
                for attachment in msg.Attachments:
                    if attachment.FileName.lower().endswith(".pdf"):
                        file_path = os.path.join(save_dir, attachment.FileName)
                        attachment.SaveAsFile(file_path)
                        print(f"Saved: {attachment.FileName}")
                return "History"
       

                
# outlook = Outlook()
# print(outlook.get_statements())