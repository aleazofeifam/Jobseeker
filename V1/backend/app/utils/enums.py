from enum import StrEnum


class RemoteType(StrEnum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    UNKNOWN = "unknown"


class RemoteScope(StrEnum):
    WORLDWIDE = "worldwide"
    REGION_EU = "region_eu"
    COUNTRY_ONLY = "country_only"
    US_ONLY = "us_only"
    UNKNOWN = "unknown"


class EligibilityFlag(StrEnum):
    ACCESSIBLE = "accessible"
    US_ONLY = "us_only"
    EU_AUTH_REQUIRED = "eu_auth_required"
    SPONSORSHIP_UNLIKELY = "sponsorship_unlikely"
    UNKNOWN = "unknown"


class TriState(StrEnum):
    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class EmploymentType(StrEnum):
    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"
    TEMPORARY = "temporary"
    UNKNOWN = "unknown"


class Seniority(StrEnum):
    INTERN = "intern"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    MANAGER = "manager"
    DIRECTOR = "director"
    VP = "vp"
    EXECUTIVE = "executive"
    UNKNOWN = "unknown"


class Provenance(StrEnum):
    SOURCE_PROVIDED = "source_provided"
    INFERRED = "inferred"
    UNKNOWN = "unknown"
    USER_OVERRIDDEN = "user_overridden"


class SearchStatus(StrEnum):
    PENDING = "pending"
    PARTIAL = "partial"
    COMPLETE = "complete"
    FAILED = "failed"


class SourceRunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    EMPTY = "empty"


class CompanyUserStatus(StrEnum):
    TARGET = "target"
    AVOID = "avoid"
    NEUTRAL = "neutral"
    FAVORITE = "favorite"


class SignalValue(StrEnum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    UNKNOWN = "unknown"


class SignalSource(StrEnum):
    USER = "user"
    INFERRED = "inferred"


class ApplicationEventType(StrEnum):
    SAVED = "saved"
    MARKED_INTERESTED = "marked_interested"
    APPLIED = "applied"
    RECRUITER_CONTACTED = "recruiter_contacted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    ASSESSMENT_RECEIVED = "assessment_received"
    OFFER_RECEIVED = "offer_received"
    REJECTED = "rejected"
    ARCHIVED = "archived"
    NOTE_ADDED = "note_added"
    FOLLOW_UP_SCHEDULED = "follow_up_scheduled"
    STAGE_CHANGED = "stage_changed"


class ArtifactType(StrEnum):
    RESUME = "resume"
    COVER_LETTER = "cover_letter"
    OUTREACH = "outreach"
    APPLY_CHECKLIST = "apply_checklist"


class TriageRecommendation(StrEnum):
    EVALUATE = "evaluate"
    MAYBE = "maybe"
    SKIP = "skip"


class ConnectorId(StrEnum):
    GREENHOUSE = "greenhouse"
    LEVER = "lever"
    ASHBY = "ashby"
    REMOTIVE = "remotive"
    ARBEITNOW = "arbeitnow"
    JOBSPY = "jobspy"
    USAJOBS = "usajobs"
    INDEX = "index"
