# Invoice intake workflow with human review (n8n)

A working n8n workflow for accounts payable (AP). It reads new invoice emails, adds complete
invoices to the AP register, and asks a person whenever something is unclear. That person gets
an email with a form that is already filled in as far as possible, and the answer goes straight
into the register. Built as a portfolio sample with AI-assisted development, then tested. It runs
free on one computer, with a test mailbox.

![The workflow after a run](screenshots/1%20Workflow%20after%20the%20run.png)

## What it does

| Step | Result |
|---|---|
| **1. Intake:** watches the AP mailbox | A new email starts a run by itself, usually within 15 seconds |
| Reads the invoice | Vendor, invoice #, PO #, amount, currency and due date, from plain-text and HTML emails. The amount is the total or the balance due, not the subtotal, the tax or a late fee. "Net 30" becomes a date 30 days after the email was received |
| Checks the register first | A re-sent invoice, or an email already handled, is never added twice, even when both copies arrive together |
| Asks instead of guessing | A detail that is missing or unclear goes to a person: different amounts with no total, tax that comes on top, an invoice that is only in a PDF, a number another vendor already used |
| **2. Review:** asks a person and waits | The form shows what to check, the original email and every detail found so far. The person corrects it, then approves or rejects it under their name |
| Checks the answer as well | A missing date or a number that is already in the register comes back with the reason. After a day without an answer, a reminder goes out |
| **3. Excel:** saves `AP_register.xlsx` | Again after every run and every review |
| **4. Errors:** reports its own problems | Sending an email and saving the file are tried up to 3 times. If a step still fails, it is logged, and the AP lead gets an email with the step, the reason, a link to the run and what to do |
| Keeps a run log | One line for every email, review, run and error |

The run log after the sample run on the 6 emails in `test_emails`, with the review answered:

```
Added               Northline Supply INV-20418, CAD 18,284.50, due 2026-11-15
Added               Harbourview Packaging HP-7731, CAD 4,960.00, due 2026-11-19
Added               Maple Freight Lines INV-99102, CAD 2,315.75, due 2026-11-02
Sent to review      Lakeshore Office Supplies LOS-4410: missing due date; currency assumed CAD ($ with no code)
Duplicate skipped   Northline Supply INV-20418 is already in the register (row 1)
Added               Summit Forklift Services SFS-1180, USD 1,240.00, due 2026-11-30
Run finished        Emails: 6, added: 4, sent to review: 1, duplicates skipped: 1
Approved in review  Lakeshore Office Supplies LOS-4410, CAD 612.40, due 2026-10-22; entered in review: due date
```

## Run it on Windows (free)

1. Install Docker Desktop from docker.com (free for personal use and small businesses) and
   Python 3.10 or newer from python.org. Start Docker Desktop.
2. Open this folder, click the address bar, type `cmd` and press Enter.
3. Start n8n and the test mailbox. The first time, this downloads both:
   ```
   docker compose up -d
   ```
4. Open http://localhost:5678 and create the login n8n asks for. It exists only on this computer.
   n8n then offers its Assistant: click **Set up later in Settings**.
5. Load the test mailbox settings and the workflow:
   ```
   docker compose exec n8n n8n import:credentials --input=/sample/test_credentials.json
   docker compose exec n8n n8n import:workflow --input=/sample/invoice_intake_workflow.json
   ```
6. Open the workflow in n8n. At the top right of the canvas, point at **Set up (run once)** and
   click **Execute workflow** beside it. This creates the two tables: AP register and Run log.
7. Put the 6 test emails in the mailbox:
   ```
   py test_mail.py send
   ```
8. Click **Publish** at the top right, then **Publish** again in the window that opens. The
   workflow reads all 6 emails in one run. The results are in `output\AP_register.xlsx` and in
   n8n on the Overview page, under **Data tables**. The tab **Executions** shows the run itself.
9. Answer the open question. This command shows the email to the AP lead in your browser:
   ```
   py test_mail.py show
   ```
   Click **Check the invoice**. The invoice says "Please pay on receipt", so enter October 22, 2026,
   the day it came in, as the due date. Choose **Approve**, type a name and save.

Run step 7 again: all 6 emails are recognised and skipped. `docker compose down` stops everything
and keeps the data. `docker compose down --volumes` deletes it, with the login, for a fresh start.

## Tested

| Test | Result |
|---|---|
| The 6 sample emails, from zero | 4 added, 1 sent to review, 1 duplicate skipped, in about 2 seconds. Every field matches our Python version of the same job |
| The same 6 emails again | 6 skipped, nothing added |
| 7 awkward emails: only a PDF, a newsletter with prices, broken HTML, no sender, an empty email, a number another vendor already used, program code in the text | All 7 sent to review. The code was shown as plain text and did nothing |
| 19 invoices written in other ways: with a deposit, in different table layouts, in US dollars, with tax on top, with two amounts and no total, a credit note, a statement | 13 added with the right amount, 6 sent to review |
| Review answered without a date, with a number that is already in the register, with the amount 0 | Came back each time with the reason, and the other answers were kept |
| No answer to a review | Reminder sent (tested with a wait of 1 minute instead of 1 day) |
| Invoice rejected, corrected invoice sent later with the same number | The corrected one was added |
| Excel file locked during a run | 3 tries, then a line in the run log and an email to the AP lead. The next run saved the file |
| Register table missing when 6 emails came in | Logged and reported by email. After the fix, n8n's retry button continued at the failed step, and all 6 emails were handled |
| Mail server silent for 3 minutes, then offline for 4 minutes | n8n reconnected by itself both times, within a minute, and read the next email. The long outage is in the run log, but its alert couldn't go out without the mail server |
| n8n stopped and started while a review was open | The link in the email still worked, and the answer was saved |

## Files

| File | What it is |
|---|---|
| `invoice_intake_workflow.json` | The workflow (33 steps), ready to import into n8n |
| `test_credentials.json` | The connection to the test mailbox. Nothing in it is secret: the test mailbox accepts any password |
| `docker-compose.yml` | Starts n8n 3.4.5 and the test mailbox (GreenMail). Only this computer can reach them |
| `test_mail.py` | Sends the test emails and shows what the workflow sent back |
| `test_emails\` | 6 sample invoice emails: plain text, HTML, payment terms, a missing due date, a duplicate |
| `output\AP_register.xlsx` | The register after the sample run and the review |
| `screenshots\` | The workflow after the run, the review form, and the run log with the review, the second sending and the locked Excel file |
| `video\` | A 67-second recording of the sample run with captions: the run, the review by a person, the register and the run log |

## How a client version would connect

- **Mailbox:** Microsoft 365 or Gmail through n8n's own connections, or any other mailbox (IMAP). "Fetch only new emails" is switched on, so the first run doesn't import years of old mail.
- **PDF invoices:** a step that turns the PDF into text, with text recognition for scans, before the same rules and the same review.
- **Vendors' wording:** every vendor writes invoices a little differently, so the rules are first tried on the client's own past emails and adjusted. Whatever stays unclear goes to a person.
- **Register:** a shared Excel file in SharePoint or OneDrive, Google Sheets, or the accounting system, instead of a table in n8n.
- **Vendors and orders:** every invoice checked against the approved vendor list and the open purchase orders.
- **Review:** the right person for each vendor or amount, by email, Microsoft Teams or Slack.
- **Alerts:** in Teams or Slack as well, because an email can't report that the mail server is down.
- **Where it runs:** on the client's own server or their own n8n Cloud account, with backups, behind the company's sign-in.

## Notes

- The workflow reads the text of an email, not its attachments. An invoice that is only in a PDF
  goes to a person, with the name of the file.
- The register is the table in n8n. The Excel file is a plain copy that is written again each
  time, so changes made in Excel are lost.
- Whoever has the link to a form can answer it, and "Checked by" is what they type. That is why a
  client version sits behind the company's sign-in.
- One intake run works at a time (`N8N_CONCURRENCY_PRODUCTION_LIMIT` in `docker-compose.yml`), so
  two runs can't add the same invoice.
- The steps find the two tables by name. To try the workflow in an n8n that is already in use, make
  sure no other table there has "AP register" or "Run log" in its name.
- The test mailbox forgets its emails when it stops. The register and the open reviews stay.

All sample vendors, emails and amounts are invented. The email addresses use the
reserved `.example` domain.
