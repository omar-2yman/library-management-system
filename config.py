"""Library rules (Report Section 3.2).

Design for change (Report Section 6.2): the rules live here, not inside the code,
so if the library changes the loan period, the loan limit or the fine,
we only edit this file.
"""
LOAN_DAYS = 14          # loan period in days
MAX_LOANS = 3           # maximum books a member can hold at the same time
FINE_PER_DAY = 1        # EGP per late day per book

LIBRARY_NAME = "Faculty of Engineering Library"
DB_FILE = "persistence/library.db"
BACKUP_FOLDER = "backups"
SECRET_KEY = "team-spark-library-2026"
