from app.pipeline.crm.signal_derivation import derive_company_signals
from app.utils.enums import RemoteScope, SignalSource, SignalValue, TriState


class FakeJob:
    def __init__(self, remote_scope=RemoteScope.UNKNOWN, eligibility_flag="unknown", visa=TriState.UNKNOWN):
        self.remote_scope = remote_scope
        self.eligibility_flag = eligibility_flag
        self.visa_sponsorship = visa
        self.is_stale = False


class FakeMemory:
    def __init__(self):
        self.canonical_company_name = "acme"
        self.remote_from_abroad_signal = SignalValue.UNKNOWN
        self.remote_from_abroad_signal_source = SignalSource.INFERRED
        self.sponsorship_signal = SignalValue.UNKNOWN
        self.sponsorship_signal_source = SignalSource.INFERRED


class FakeQuery:
    def __init__(self, result):
        self.result = result

    def filter(self, *a, **k):
        return self

    def first(self):
        return self.result if not isinstance(self.result, list) else None

    def all(self):
        return self.result if isinstance(self.result, list) else []


class FakeDB:
    def __init__(self, memory, jobs):
        self.memory = memory
        self.jobs = jobs

    def query(self, model):
        name = getattr(model, "__name__", str(model))
        if name == "CompanyMemory":
            return FakeQuery(self.memory)
        return FakeQuery(self.jobs)

    def commit(self):
        pass


def test_derive_us_only_negative_signal():
    memory = FakeMemory()
    jobs = [FakeJob(remote_scope=RemoteScope.US_ONLY) for _ in range(8)] + [FakeJob() for _ in range(2)]
    db = FakeDB(memory, jobs)
    result = derive_company_signals(db, "Acme")
    assert result.remote_from_abroad_signal == SignalValue.NEGATIVE
    assert result.remote_from_abroad_signal_source == SignalSource.INFERRED


def test_user_signal_not_overwritten():
    memory = FakeMemory()
    memory.remote_from_abroad_signal = SignalValue.POSITIVE
    memory.remote_from_abroad_signal_source = SignalSource.USER
    jobs = [FakeJob(remote_scope=RemoteScope.US_ONLY) for _ in range(10)]
    db = FakeDB(memory, jobs)
    result = derive_company_signals(db, "Acme")
    assert result.remote_from_abroad_signal == SignalValue.POSITIVE
    assert result.remote_from_abroad_signal_source == SignalSource.USER


def test_below_threshold_no_signal():
    memory = FakeMemory()
    jobs = [FakeJob(remote_scope=RemoteScope.US_ONLY)]
    db = FakeDB(memory, jobs)
    result = derive_company_signals(db, "Acme")
    assert result.remote_from_abroad_signal == SignalValue.UNKNOWN
