"""
Sends the test emails and shows what the workflow sent back.

    py test_mail.py send      put the six test emails in the mailbox
    py test_mail.py show      open the newest email to the AP lead in your browser
    py test_mail.py show 1    open email number 1 instead

Works with the test mailbox from docker-compose.yml. Nothing leaves this computer.
"""

import email
import html
import imaplib
import smtplib
import sys
import tempfile
import webbrowser
from email import policy
from pathlib import Path

HOST = "127.0.0.1"
AP_MAILBOX = "ap@sample-distributor.example"
AP_LEAD = "ap-lead@sample-distributor.example"
EMAILS = Path(__file__).parent / "test_emails"

# The email as a mail program would show it. Links open in a new tab.
PAGE = """<!doctype html>
<meta charset="utf-8">
<title>{subject}</title>
<body style="margin: 0; font: 15px/1.5 Segoe UI, sans-serif; color: #16233a">
<header style="padding: 20px 28px; border-bottom: 1px solid #d3dae4">
<h1 style="margin: 0 0 6px; font-size: 20px; font-weight: 600">{subject}</h1>
From: {sender}<br>To: {to}
</header>
<iframe srcdoc="{content}" sandbox="allow-popups allow-popups-to-escape-sandbox"
 style="width: 100%; height: calc(100vh - 110px); border: 0"></iframe>
"""


def send() -> None:
    with smtplib.SMTP(HOST, 3025) as server:
        for path in sorted(EMAILS.glob("*.eml")):
            server.sendmail("vendor@sample.example", AP_MAILBOX, path.read_bytes())
            print("sent", path.name)


def show(number: int | None = None) -> None:
    box = imaplib.IMAP4(HOST, 3143)
    box.login(AP_LEAD, "any password works")
    box.select("INBOX", readonly=True)
    messages = []
    for uid in box.uid("search", None, "ALL")[1][0].split():
        raw = box.uid("fetch", uid, "(BODY.PEEK[])")[1][0][1]
        messages.append(email.message_from_bytes(raw, policy=policy.default))
    box.logout()
    if not messages:
        print("No email for the AP lead yet.")
        return
    for i, message in enumerate(messages, start=1):
        print(f"{i}  {message['subject']}")
    message = messages[(number or len(messages)) - 1]
    part = message.get_body(preferencelist=("html", "plain"))
    content = part.get_content()
    if part.get_content_type() == "text/plain":
        content = f"<pre style='font: 15px/1.6 Segoe UI, sans-serif; white-space: pre-wrap'>{html.escape(content)}</pre>"
    page = Path(tempfile.gettempdir()) / "test_email.html"
    page.write_text(PAGE.format(
        subject=html.escape(message["subject"]),
        sender=html.escape(message["from"]),
        to=html.escape(message["to"]),
        content=html.escape(content),
    ), encoding="utf-8")
    webbrowser.open(page.as_uri())
    print(f"\nOpened in your browser: {message['subject']}")


if __name__ == "__main__":
    args = sys.argv[1:]
    try:
        if args[:1] == ["send"]:
            send()
        elif args[:1] == ["show"]:
            show(int(args[1]) if len(args) > 1 else None)
        else:
            print(__doc__.strip())
    except ConnectionRefusedError:
        sys.exit("The test mailbox is not running. Start it with:  docker compose up -d")
