"""UC7 View Overdue & Lost Books (R14)."""
from controllers import db


class OverdueReportController:
    def overdue(self):
        return db.getOverdueLoans()

    def lost(self):
        return db.getLostBooks()
