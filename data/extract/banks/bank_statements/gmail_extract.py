"""Download PDF statements from the Gmail 'Statements' label over IMAP.

Needs EMAIL and GMAIL_APP_PASSWORD in .env (local) or in the environment (GitHub).
"""
import email
import imaplib
import os
from email import policy
from pathlib import Path
from dotenv import find_dotenv, load_dotenv


# load_dotenv(find_dotenv()) 

class Gmail:

    def __init__(self):
        
        self.BASE_DIR = Path(__file__).resolve().parent
        self.SAVE_DIR = self.BASE_DIR / "pdfs"  
        self.LABEL = "Statements"  # for a nested label use "Parent/Statements"

        self.address = os.getenv("EMAIL")
        self.password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
        
        if not self.address or not self.password:
            raise RuntimeError("Set EMAIL and GMAIL_APP_PASSWORD")

    def _fetch_pdfs(self) -> list:
        
        """Return (filename, content) for every PDF under the label."""
        
        pdfs = []
        with imaplib.IMAP4_SSL("imap.gmail.com", timeout=60) as imap:
            imap.login(self.address, self.password)

            status, _ = imap.select(f'"{self.LABEL}"', readonly=True)
            if status != "OK":
                raise ValueError(f"Gmail label '{self.LABEL}' not found")

            status, data = imap.uid("search", None, "ALL")
            if status != "OK":
                raise RuntimeError("Could not search the label")

            for uid in data[0].split():
                status, parts = imap.uid("fetch", uid, "(BODY.PEEK[])")
                if status != "OK":
                    raise RuntimeError("Could not download an email")
                msg = email.message_from_bytes(parts[0][1], policy=policy.default)
                date = msg["date"].datetime.strftime("%Y-%m-%d") if msg["date"] else "undated"

                for number, part in enumerate(msg.walk()):
                    name = part.get_filename()
                    if name and name.lower().endswith(".pdf"):
                        safe_name = Path(name.replace("\\", "/")).name
                        unique = f"{date}_{uid.decode()}_{number}_{safe_name}"
                        pdfs.append((unique, part.get_payload(decode=True)))
        return pdfs

    def get_statements(self) -> str:
        
        pdfs = self._fetch_pdfs()
        if len(pdfs) < 3:
            return "No statement submitted"

        self.SAVE_DIR.mkdir(exist_ok=True)
        for name, content in pdfs:
            (self.SAVE_DIR / name).write_bytes(content)
        print(f"Saved {len(pdfs)} PDF files")  

        return "Current month" if len(pdfs) == 3 else "History"


print(Gmail().get_statements())