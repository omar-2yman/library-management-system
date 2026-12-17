"""UC5 Pay Fine (R11, R12). Extends UC4."""
from controllers import db, Result


class PayFineController:
    def show(self, memberId):
        m = db.getMember(memberId or "")
        if m is None:
            return Result(False, "No member with this ID-card number.")
        fines = db.getUnpaidFines(m.memberId)
        return Result(True, member=m, fines=fines, total=sum(f.amount for f in fines))

    def pay(self, memberId, fineIds):
        if not fineIds:
            return Result(False, "Select at least one fine.")
        paid = 0
        for fid in fineIds:
            f = db.getFine(int(fid))
            if f and not f.isPaid and f.loan.member.memberId == memberId:
                f.pay()
                db.save(f)
                paid += f.amount
        m = db.getMember(memberId)
        return Result(True, f"{paid:g} EGP paid.", paid=paid, balance=m.unpaidFineTotal, member=m)
