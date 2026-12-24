import win32com.client
import msal
import requests
import base64
import os
from dotenv import load_dotenv
from pathlib import Path


class Outlook:
    
    def __init__(self):
        pass
    
    def outlook_local_get_statements(self):
        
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
            
            else:
                return "No statement submitted"
       
    def get_access_token(self) -> str:
        client_id = os.getenv("MICROSOFT_CLIENT_ID")
        tenant_id = os.getenv("MICROSOFT_TENANT_ID")
        authority = f"https://microsoftonline.com{tenant_id}"
        scopes = ["Mail.Read"]

        app = msal.PublicClientApplication(client_id, authority=authority)
        result = app.acquire_token_interactive(scopes=scopes)

        if "access_token" not in result:
            raise RuntimeError(f"Authentication failed: {result.get('error_description')}")

        return result["access_token"]
    
    def mic_api_get_statements(self,save_dir: str, target_account: str = "me") -> str:
        # 1. Run your MSAL auth block to get the token
        access_token = self.get_access_token()
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        base_url = (
            "https://microsoft.com"
            if target_account == "me"
            else f"https://microsoft.com{target_account}"
        )

        # 2. Find the "Statements" folder
        folder_resp = requests.get(
            f"{base_url}/mailFolders",
            headers=headers,
            params={"$filter": "displayName eq 'Statements'"},
        )
        folder_resp.raise_for_status()
        folders = folder_resp.json().get("value", [])

        if not folders:
            raise ValueError("Folder 'Statements' not found.")

        statement_folder_id = folders[0]["id"]

        # 3. Fetch messages and attachments
        msgs_resp = requests.get(
            f"{base_url}/mailFolders/{statement_folder_id}/messages",
            headers=headers,
            params={"$expand": "attachments", "$top": 10},
        )
        msgs_resp.raise_for_status()
        messages = msgs_resp.json().get("value", [])

        # 4. Count all PDF attachments
        count_files = [
            att
            for msg in messages
            for att in msg.get("attachments", [])
            if att.get("@odata.type") == "#microsoft.graph.fileAttachment"
            and att.get("name", "").lower().endswith(".pdf")
        ]

        os.makedirs(save_dir, exist_ok=True)

        # 5. Save files and return status
        for msg in messages:
            if len(count_files) == 3:
                for att in msg.get("attachments", []):
                    if att.get("@odata.type") == "#microsoft.graph.fileAttachment" and att.get("name", "").lower().endswith(".pdf"):
                        file_path = os.path.join(save_dir, att["name"])
                        with open(file_path, "wb") as f:
                            f.write(base64.b64decode(att["contentBytes"]))
                        print(f"Saved: {att['name']}")
                return "Current month"

            elif len(count_files) > 3:
                for att in msg.get("attachments", []):
                    if att.get("@odata.type") == "#microsoft.graph.fileAttachment" and att.get("name", "").lower().endswith(".pdf"):
                        file_path = os.path.join(save_dir, att["name"])
                        with open(file_path, "wb") as f:
                            f.write(base64.b64decode(att["contentBytes"]))
                        print(f"Saved: {att['name']}")
                return "History"

            else:
                return "No statement submitted"

        return "No statement submitted"
    
                
# outlook = Outlook()
# print(outlook.get_statements())