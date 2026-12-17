# Library Management System (Team Spark)

The code of the system documented in our report *Library Management System: Software Engineering Documentation Report* (CCE 418, Dr. Hamed Hemeda).

![Dashboard](docs/screenshots/dashboard.png)

The full report is in [`docs/`](docs/) and the diagram files are in [`docs/diagrams/`](docs/diagrams/).

## How to run

1. Install **Python 3.10 or newer** (python.org). During setup, tick "Add Python to PATH".
2. Double-click **run.bat**, or open a terminal in this folder and type:
   ```
   pip install -r requirements.txt
   python app.py
   ```
3. Open **http://127.0.0.1:5000** in the browser.

| Account   | Username    | Password |
|-----------|-------------|----------|
| Librarian | `librarian` | `lib123` |
| Manager   | `manager`   | `man123` |

The catalog terminal (`/`) needs no login, like the visitor in the report.
The first run creates the database with sample books, members and loans.
To start again from the sample data, delete `persistence/library.db`.

## Where each part of the report is in the code

| Report | Code |
|---|---|
| 3.2 Library rules (14 days, 3 books, 1 EGP) | `config.py` (design for change) |
| 6.3 Architecture: N-tier | `gui/` → `controllers/` → `business/` → `persistence/` |
| GUI tier (pages from the ASIM tables, Ch. 8) | `gui/templates/*.html` |
| Controller tier (one per use case) | `controllers/*_controller.py` |
| Business objects (class diagram, Ch. 7) | `business/models.py` |
| Persistence tier (DBMgr) | `persistence/dbmgr.py` |
| Sequence diagrams (Ch. 9) | `BorrowBookController.borrow`, `ReturnBookController.returnBook`, `SearchCatalogController.search` |

| Use case | Page | Controller |
|---|---|---|
| UC1 Search Catalog | `/` | `SearchCatalogController` |
| UC2 Manage Member | `/members` | `ManageMemberController` |
| UC3 Borrow Book | `/borrow` | `BorrowBookController` |
| UC4 Return Book (includes Calculate Fine) | `/return` | `ReturnBookController` |
| UC5 Pay Fine | `/fines` | `PayFineController` |
| UC6 Manage Books | `/books` | `ManageBooksController` |
| UC7 View Overdue & Lost Books | `/reports` | `OverdueReportController` |
| UC8 Reserve Book (extends UC3) | Reserve button on `/borrow` | `ReserveBookController` |
| UC9 Send Overdue Reminders | `/reminders` | `ReminderController` |
| UC10 Daily Backup | `/backup` | `BackupController` |

Method names such as `canBorrow()`, `isAvailable()`, `isLate()` and `calculateFine()` keep the same names as in the report's class and sequence diagrams.

## A short demo for the exam

1. Open `/` and search "learning", then switch to *Subject* and click a shelf.
2. Sign in as the librarian. The dashboard shows today's overdue books, books due soon and the desk log.
3. **Borrow:** member `2021001288`, book `2`, then Check and Confirm loan. You get the due-date stamp.
4. **Blocked loan:** member `2021001319` has an unpaid fine, so the system refuses (R7).
5. **Return late + fine + reservation:** book `14`, then Confirm return. A fine is added and the page says the book is reserved for Mohamed.
6. **Pay fine:** Pay now, then Record payment.
7. Sign in as the manager and open the overdue and lost reports.

Keyboard shortcuts for the librarian: `B` borrow, `R` return, `M` members, `K` books, `F` fines, `D` dashboard.
