"""Shared application policy and scripted intent for both SDK adapters."""

from dataclasses import dataclass, field


@dataclass
class TicketStore:
    scenario: str
    deduplicate: bool = True
    approved: bool = False
    attempts: int = 0
    tickets: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)

    def request_approval(self) -> str:
        """Ask the fake human to approve this operation."""
        self.approved = self.scenario != "denied"
        decision = "approved" if self.approved else "denied"
        self.events.append(decision)
        return decision

    def create_ticket(self, operation_id: str) -> str:
        """Persist one support ticket for the approved operation."""
        self.attempts += 1
        if not self.approved:
            self.events.append("write_denied")
            return "write_denied"
        if self.deduplicate and operation_id in self.tickets:
            self.events.append("reused")
            return "created"
        self.tickets.append(operation_id)
        self.events.append("saved")
        try:
            if self.scenario == "timeout" and self.attempts == 1:
                raise TimeoutError("acknowledgement lost after persistence")
        except TimeoutError:
            self.events.append("timeout")
            return "timeout"
        return "created"


@dataclass
class Script:
    """Advance only after the SDK returns the expected tool result to the model."""

    turn: int = 0
    expected: str | None = None

    def advance(self, result: str | None) -> tuple[str, dict[str, str] | str]:
        valid = {
            None: {None},
            "approval": {"approved", "denied"},
            "write": {"created", "timeout", "write_denied"},
        }
        if result not in valid[self.expected]:
            raise AssertionError(f"SDK tool result out of sequence at turn {self.turn}")
        self.turn += 1
        if self.turn == 1:
            self.expected = "approval"
            return "request_approval", {}
        if result in {"approved", "denied", "timeout"}:
            self.expected = "write"
            return "create_ticket", {"operation_id": "support-request-001"}
        if result == "created":
            return "final", "ticket created"
        if result == "write_denied":
            return "final", "ticket denied"
        raise AssertionError(f"Unexpected tool result: {result!r}")
