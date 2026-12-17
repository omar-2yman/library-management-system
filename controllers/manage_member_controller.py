"""UC2 Manage Member (R3, R4, R5)."""
from business.models import Member
from controllers import db, Result


class ManageMemberController:
    def find(self, text):
        text = (text or "").strip()
        if not text:
            return Result(False, "Type an ID-card number or a name.")
        member = db.getMember(text)
        if member:
            return Result(True, member=member, loans=db.getOpenLoansOfMember(member.memberId))
        matches = db.findMembers(text)
        if not matches:
            return Result(False, f"No member found for \"{text}\".")
        if len(matches) == 1:
            m = matches[0]
            return Result(True, member=m, loans=db.getOpenLoansOfMember(m.memberId))
        return Result(True, matches=matches)

    def save(self, memberId, name, phone, isNew):
        memberId, name = (memberId or "").strip(), (name or "").strip()
        if not memberId.isdigit() or len(memberId) < 6:
            return Result(False, "The ID-card number must be digits only (at least 6).")
        if len(name) < 3:
            return Result(False, "Please write the member's full name.")
        existing = db.getMember(memberId)
        if isNew and existing:
            return Result(False, f"ID {memberId} is already registered to {existing.name}.")
        member = existing or Member(memberId)
        member.name, member.phone = name, (phone or "").strip()
        db.save(member)
        return Result(True, "Member saved." if not isNew else f"{name} is now a library member.", member=member)

    def setActive(self, memberId, active):
        member = db.getMember(memberId)
        if not member:
            return Result(False, "Member not found.")
        if not active and member.openLoanCount:
            return Result(False, f"{member.name} still has {member.openLoanCount} book(s) on loan. Return them first.")
        member.status = Member.ACTIVE if active else Member.INACTIVE
        db.save(member)
        return Result(True, "Member reactivated." if active else "Member deactivated.", member=member)
