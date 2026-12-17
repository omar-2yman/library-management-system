"""UC9 Send Overdue Reminders (R10)."""
from controllers import db


class ReminderController:
    def overdueMembers(self):
        """Groups the overdue loans by member: one reminder letter per member."""
        groups = {}
        for loan in db.getOverdueLoans():
            groups.setdefault(loan.member.memberId, {"member": loan.member, "loans": []})["loans"].append(loan)
        return list(groups.values())
