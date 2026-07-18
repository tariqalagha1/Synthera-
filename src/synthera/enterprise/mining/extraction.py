"""Information Extraction Engine.

Converts raw/normalized content into structured facts (ExtractedFact).
Implements Section 3.4 of the Discovery Engine specification.

Extraction pipeline:
  1. Regex-based pattern matching (highest confidence: 0.85)
  2. Keyword-based entity detection (confidence: 0.70)
  3. Pattern/heuristic rules (confidence: 0.60 / 0.50)
  4. Structured-field extraction from CSV/JSON/DB records
  5. Batch deduplication via content fingerprinting

Supported entity types:
  PERSON, ORGANIZATION, PRODUCT, SERVICE, LOCATION, DATE, AMOUNT,
  EVENT, PROCESS, RISK, OPPORTUNITY, DEPENDENCY, DECISION, OUTCOME,
  PERFORMANCE_INDICATOR, THEME, DOMAIN_SPECIFIC
"""

from __future__ import annotations

import hashlib
import re
from collections import OrderedDict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple
from uuid import uuid4

from synthera.enterprise.mining.mining_types import (
    EntityType,
    ExtractedFact,
    ExtractionMethod,
    NormalizedRecord,
)


# ═══════════════════════════════════════════════════════════════════════
# Confidence constants
# ═══════════════════════════════════════════════════════════════════════

_CONFIDENCE_REGEX = 0.85
_CONFIDENCE_KEYWORD = 0.70
_CONFIDENCE_PATTERN = 0.60
_CONFIDENCE_HEURISTIC = 0.50

# Name of this component for provenance tracking
_RESPONSIBLE_AGENT = "InformationExtractor/v1.0"


# ═══════════════════════════════════════════════════════════════════════
# Helper: context snippet extraction
# ═══════════════════════════════════════════════════════════════════════

def _extract_snippet(
    text: str, start: int, end: int, window: int = 60
) -> str:
    """Extract a context window around a match position."""
    snippet_start = max(0, start - window)
    snippet_end = min(len(text), end + window)
    snippet = text[snippet_start:snippet_end].replace("\n", " ").strip()
    return snippet


def _make_location(
    source_ref: str, lineno: int = 0, col: int = 0, extra: str = ""
) -> str:
    """Build a human-readable location-within-source string."""
    parts: list[str] = []
    if source_ref:
        parts.append(source_ref)
    if lineno > 0:
        parts.append(f"line {lineno}")
    if col > 0:
        parts.append(f"col {col}")
    if extra:
        parts.append(extra)
    return ", ".join(parts)


# ═══════════════════════════════════════════════════════════════════════
# Regex / keyword pattern banks
# ═══════════════════════════════════════════════════════════════════════

# -- Company suffixes for org detection -----------------------------------

_ORG_SUFFIXES = (
    r"\b(?:Inc\.?|Incorporated|Corp\.?|Corporation|Ltd\.?|Limited|LLC|"
    r"GmbH|AG|SA|S\.A\.|S\.p\.A\.|BV|NV|PLC|LLP|PTE\.?\s*LTD\.?|"
    r"Pty\.?\s*Ltd\.?|KG|OHG|Sarl|SARL|SAS|KK|KK\.|Co\.|Company|"
    r"Group|Holdings|Enterprises|International|Global|Solutions|"
    r"Technologies|Associates|Partners|Ventures)\b"
)

# Matches known org patterns: "Name Inc" / "Name Corp" / "Name, Inc."
# Name part is case-sensitive (must start uppercase); suffix is case-insensitive
_ORG_REGEX = re.compile(
    rf"((?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*[,.]?\s*(?i:{_ORG_SUFFIXES}))",
)

# Matches standalone recognized org suffix words for keyword matching
_ORG_SUFFIX_WORDS = {
    "inc", "incorporated", "corp", "corporation", "ltd", "limited",
    "llc", "gmbh", "ag", "sa", "bv", "nv", "plc", "llp", "pte",
    "sarl", "sas", "kg", "ohg", "holdings", "enterprises",
    "international", "global", "solutions", "technologies",
    "associates", "partners", "ventures", "group", "company",
}

# -- Known organization names (common Fortune 500 / global) ----------------

_KNOWN_ORGS = {
    "apple", "microsoft", "google", "alphabet", "amazon", "meta",
    "facebook", "tesla", "openai", "anthropic", "nvidia", "intel",
    "amd", "ibm", "oracle", "salesforce", "sap", "adobe", "cisco",
    "dell", "hp", "hewlett packard", "sony", "samsung", "lg",
    "toyota", "volkswagen", "ford", "gm", "general motors", "bmw",
    "mercedes-benz", "boeing", "airbus", "lockheed martin", "raytheon",
    "northrop grumman", "pfizer", "johnson & johnson", "roche",
    "novartis", "astrazeneca", "moderna", "biontech", "walmart",
    "costco", "target", "mcdonald's", "starbucks", "nike", "adidas",
    "jpmorgan", "goldman sachs", "morgan stanley", "goldman",
    "barclays", "hsbc", "deutsche bank", "ubs", "credit suisse",
    "blackrock", "vanguard", "fidelity", "tencent", "alibaba",
    "baidu", "bytedance", "huawei", "xiaomi", "siemens", "bosch",
    "basf", "bayer", "nestle", "unilever", "procter & gamble",
    "coca-cola", "pepsi", "exxon", "shell", "bp", "chevron",
    "totalenergies", "aramco", "accenture", "deloitte", "pwc",
    "ey", "kpmg", "mckinsey", "bain", "bcg", "netflix", "uber",
    "airbnb", "stripe", "palantir", "databricks", "snowflake",
    "servicenow", "atlassian", "slack", "zoom", "spotify",
    "shopify", "square", "block", "coinbase", "robinhood",
    "doordash", "instacart", "lyft", "rivian", "lucid",
    "spacex", "blue origin", "anduril", "scale ai",
}

_KNOWN_ORGS_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(o) for o in sorted(_KNOWN_ORGS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Location patterns ----------------------------------------------------

# A curated set of major cities, countries, and regions
_KNOWN_LOCATIONS: set[str] = {
    # Countries
    "united states", "united kingdom", "canada", "australia", "germany",
    "france", "japan", "china", "india", "brazil", "mexico", "italy",
    "spain", "netherlands", "switzerland", "sweden", "norway", "denmark",
    "finland", "south korea", "singapore", "ireland", "belgium", "austria",
    "poland", "portugal", "russia", "south africa", "israel", "uae",
    "united arab emirates", "saudi arabia", "turkey", "indonesia",
    "malaysia", "thailand", "vietnam", "philippines", "new zealand",
    "argentina", "chile", "colombia", "peru", "egypt", "nigeria",
    "kenya", "ukraine", "czech republic", "romania", "hungary",
    "pakistan", "bangladesh", "taiwan", "hong kong",
    # Major cities
    "new york", "los angeles", "chicago", "houston", "phoenix",
    "philadelphia", "san antonio", "san diego", "dallas", "austin",
    "san francisco", "san jose", "seattle", "boston", "denver",
    "washington dc", "miami", "atlanta", "portland", "london",
    "paris", "berlin", "munich", "frankfurt", "hamburg", "madrid",
    "barcelona", "rome", "milan", "amsterdam", "brussels", "zurich",
    "geneva", "stockholm", "oslo", "copenhagen", "helsinki", "vienna",
    "tokyo", "osaka", "seoul", "beijing", "shanghai", "shenzhen",
    "guangzhou", "hong kong", "singapore", "mumbai", "delhi",
    "bangalore", "hyderabad", "chennai", "pune", "sydney", "melbourne",
    "toronto", "vancouver", "montreal", "dubai", "abu dhabi",
    "tel aviv", "istanbul", "moscow", "sao paulo", "rio de janeiro",
    "buenos aires", "mexico city", "kuala lumpur", "bangkok",
    "jakarta", "manila", "dublin", "lisbon", "warsaw", "prague",
    "budapest", "athens", "auckland", "cape town", "johannesburg",
    "nairobi", "lagos", "cairo",
    # US states
    "california", "texas", "florida", "new york", "pennsylvania",
    "illinois", "ohio", "georgia", "north carolina", "michigan",
    "new jersey", "virginia", "washington", "arizona", "massachusetts",
    "tennessee", "indiana", "missouri", "maryland", "colorado",
    "minnesota", "wisconsin", "oregon", "alabama", "south carolina",
    "louisiana", "kentucky", "utah", "connecticut", "nevada",
    # Regions
    "europe", "asia", "north america", "south america", "africa",
    "oceania", "middle east", "southeast asia", "latin america",
    "european union", "eu", "apac", "emea", "mena", "nordics",
    "benelux", "dach", "scandinavia",
}

_LOCATIONS_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(loc) for loc in sorted(_KNOWN_LOCATIONS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Date patterns --------------------------------------------------------

# ISO 8601 dates: 2024-01-15, 2024/01/15, 2024.01.15
_ISO_DATE_REGEX = re.compile(
    r"\b(\d{4}[-/.]\d{1,2}[-/.]\d{1,2})\b"
)

# US date: Jan 15, 2024 or January 15, 2024 (year optional for short forms)
_US_DATE_REGEX = re.compile(
    r"\b((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s+\d{1,2}(?:,?\s+\d{4})?)\b",
    re.IGNORECASE,
)

# Relative dates
_RELATIVE_DATE_REGEX = re.compile(
    r"\b("
    r"(?:last|next|this)\s+(?:week|month|quarter|year|semester|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"(?:Q[1-4]\s*\d{4})|"
    r"(?:quarter\s+[1-4]\s+\d{4})|"
    r"(?:H[12]\s+\d{4})|"
    r"(?:FY\s*\d{4})|"
    r"(?:fiscal year\s+\d{4})"
    r")\b",
    re.IGNORECASE,
)

# -- Amount patterns ------------------------------------------------------

# Currency: $100, $1,000.50, USD 100, €500, £200, ¥1000
# Use alternation so multi-char codes like CHF aren't treated as single chars
_CURRENCY_SYMBOLS = r"(?:\$|€|£|¥|₹|₽|₩|CHF)"
_CURRENCY_REGEX = re.compile(
    r"("
    rf"{_CURRENCY_SYMBOLS}\s*[\d,]+(?:\.[\d]+)?\s*(?:[Kk]|[Mm]|[Bb]|[Tt])?"
    r"|"
    rf"[\d,]+(?:\.[\d]+)?\s*(?:[Kk]|[Mm]|[Bb]|[Tt])?\s*"
    r"(?:USD|EUR|GBP|JPY|CNY|INR|CHF|AUD|CAD|"
    r"SEK|NOK|DKK|BRL|MXN|KRW|SGD|rubles?|rupees?|yuan|yen|pounds?|"
    r"dollars?|euros?|cents|million|billion|trillion|thousand)"
    r")",
    re.IGNORECASE,
)

# Percentages: 15%, 3.5%, 100 percent
_PERCENTAGE_REGEX = re.compile(
    r"([\d,]+(?:\.[\d]+)?\s*(?:%|percent|pct|bps|basis\s+points))"
    r"(?=\s|$|[.,;:!?)])",
    re.IGNORECASE,
)

# Quantities with units: 500 tons, 1.5M users, 2B, 3K
_QUANTITY_REGEX = re.compile(
    r"([\d,]+(?:\.[\d]+)?\s*(?:[Kk]|[Mm]|[Bb]|[Tt]|"
    r"thousand|million|billion|trillion)?\s*(?:"
    r"tons?|tonnes?|kg|kilograms?|g|grams?|mg|liters?|litres?|"
    r"barrels?|gallons?|units?|users?|customers?|employees?|staff|"
    r"people|patients?|attendees?|visitors?|subscribers?|followers?|"
    r"transactions?|devices?|servers?|nodes?|"
    r"requests?|queries?|records?|rows?|documents?|files?|"
    r"pages?|hours?|days?|weeks?|months?|years?|"
    r"items?|products?|orders?|shipments?|deliveries?"
    r"))"
    r"(?=\s|$|[.,;:!?)])",
    re.IGNORECASE,
)

# -- Person name patterns -------------------------------------------------

_TITLES = r"Mr\.?|Mrs\.?|Ms\.?|Dr\.?|Prof\.?|Sir|Lord|Lady|Capt\.?|Col\.?|Gen\.?|Adm\.?|Sen\.?|Rep\.?|Gov\.?"
_NAME_REGEX = re.compile(
    rf"\b((?:{_TITLES})\s+(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+){{1,3}}))\b"
)

# Also match simple capitalized name pairs (FirstName LastName style)
_SIMPLE_NAME_REGEX = re.compile(
    r"\b([A-Z][a-z]+\s+(?:[A-Z]\.\s+)?[A-Z][a-z]+)\b"
)

# -- Event indicators -----------------------------------------------------

_EVENT_KEYWORDS: set[str] = {
    "conference", "summit", "meeting", "workshop", "seminar", "webinar",
    "launch", "release", "merger", "acquisition", "ipo", "partnership",
    "announcement", "demo", "pilot", "rollout", "deployment", "migration",
    "upgrade", "downtime", "outage", "incident", "breach", "audit",
    "review", "inspection", "certification", "reorganization", "restructure",
    "layoff", "hiring", "election", "regulation", "legislation", "ruling",
    "lawsuit", "settlement", "bankruptcy", "divestiture", "spin-off",
    "integration", "consolidation", "expansion", "relocation",
    "opening", "closing", "signing", "ceremony", "celebration",
    "milestone", "deadline", "quarterly earnings", "earnings call",
    "board meeting", "shareholder meeting", "annual general meeting",
    "product launch", "press conference", "trade show", "exhibition",
    "hackathon", "codefest", "sprint", "retrospective", "standup",
}

_EVENT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(ev) for ev in sorted(_EVENT_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Risk language patterns -----------------------------------------------

_RISK_INDICATORS: list[str] = [
    r"\brisk\s+(?:of|to|that|with|factor)",
    r"\b(?:potential|possible|likely|expected)\s+risk",
    r"\b(?:high|medium|low|critical|severe|moderate)\s+risk",
    r"\bthreat\s+(?:of|to|from|actor|vector)",
    r"\bvulnerability\s+(?:in|to|of|assessment)",
    r"\b(?:could|could\s+potentially)\s+(?:cause|lead\s+to|result\s+in|impact)",
    r"\b(?:may|might|likely\s+to)\s+(?:fail|cause|trigger|disrupt)",
    r"\bexposure\s+(?:to|of|limit)",
    r"\b(?:regulatory|compliance|legal|operational|financial|"
    r"strategic|reputational|cyber|market|credit|liquidity|"
    r"counterparty|systemic|concentration)\s+risk",
    r"\brisk\s+(?:appetite|tolerance|exposure|mitigation|management|assessment)",
    r"\b(?:adverse|negative|downside)\s+(?:impact|effect|consequence|scenario)",
    r"\bcontingency\s+(?:plan|planning|risk)",
    r"\bworst.case\s+scenario",
    r"\b(?:supply\s+chain|single\s+point\s+of\s+failure)\s+(?:risk|disruption|issue)",
    r"\b(?:data\s+breach|security\s+breach|cyberattack|ransomware|phishing)",
    r"\b(?:non.compliance|violation|penalty|fine|sanction)",
    r"\b(?:litigation|lawsuit|dispute|claim|liability)",
    r"\b(?:force\s+majeure|act\s+of\s+god|pandemic|natural\s+disaster)",
    r"\b(?:obsolescence|disruption|commoditization)\s+risk",
]

_RISK_REGEX = re.compile(
    r"(" + "|".join(_RISK_INDICATORS) + r")",
    re.IGNORECASE,
)

# -- Process keywords -----------------------------------------------------

_PROCESS_KEYWORDS: set[str] = {
    "workflow", "pipeline", "process", "procedure", "protocol",
    "standard operating procedure", "sop", "approval chain", "review process",
    "onboarding", "offboarding", "provisioning", "deprovisioning",
    "deployment pipeline", "ci/cd", "continuous integration",
    "continuous delivery", "continuous deployment", "build process",
    "release process", "change management", "incident management",
    "problem management", "capacity planning", "demand forecasting",
    "budgeting process", "procurement process", "vendor management",
    "contract management", "supply chain", "logistics", "fulfillment",
    "quality assurance", "qa process", "testing process",
    "code review", "peer review", "performance review",
    "interview process", "hiring process", "recruiting pipeline",
    "training program", "certification process", "audit process",
    "compliance process", "risk assessment", "due diligence",
    "mergers and acquisitions process", "integration process",
    "data pipeline", "etl process", "data ingestion",
    "model training pipeline", "mlops", "devops",
}

_PROCESS_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(p) for p in sorted(_PROCESS_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Opportunity keywords -------------------------------------------------

_OPPORTUNITY_KEYWORDS: set[str] = {
    "opportunity", "growth opportunity", "market opportunity",
    "revenue opportunity", "cost savings", "efficiency gain",
    "competitive advantage", "first mover advantage", "moat",
    "untapped market", "emerging market", "adjacent market",
    "cross-sell", "upsell", "expansion opportunity",
    "strategic partnership", "joint venture", "alliance",
    "new vertical", "new segment", "new geography",
    "product-market fit", "innovation opportunity",
    "digital transformation", "automation opportunity",
    "ai opportunity", "machine learning opportunity",
    "synergy", "economies of scale", "network effect",
    "viral growth", "platform play", "ecosystem play",
    "blue ocean", "disruption opportunity", "niche market",
    "underserved market", "customer need", "pain point",
}

_OPPORTUNITY_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(o) for o in sorted(_OPPORTUNITY_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Dependency keywords --------------------------------------------------

_DEPENDENCY_KEYWORDS: set[str] = {
    "depends on", "dependency", "dependent on", "prerequisite",
    "blocked by", "blocking", "waiting on", "requires",
    "precondition", "postcondition", "gating factor",
    "critical path", "bottleneck", "upstream dependency",
    "downstream dependency", "interdependency", "coupling",
    "hard dependency", "soft dependency", "optional dependency",
    "mandatory dependency", "external dependency",
    "third-party dependency", "vendor dependency",
    "api dependency", "service dependency", "data dependency",
    "infrastructure dependency", "platform dependency",
    "library dependency", "package dependency",
}

_DEPENDENCY_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(d) for d in sorted(_DEPENDENCY_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Decision keywords ----------------------------------------------------

_DECISION_KEYWORDS: set[str] = {
    "decision", "decided", "approved", "rejected", "deferred",
    "go/no-go", "go decision", "no-go decision", "sign-off",
    "authorization", "clearance", "green light", "red light",
    "executive decision", "board decision", "committee decision",
    "strategic decision", "tactical decision", "operational decision",
    "investment decision", "pricing decision", "resource allocation",
    "budget approval", "project approval", "scope decision",
    "make vs buy", "build vs buy", "vendor selection",
    "technology choice", "architecture decision", "design decision",
    "hiring decision", "promotion", "termination decision",
}

_DECISION_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(d) for d in sorted(_DECISION_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Outcome keywords -----------------------------------------------------

_OUTCOME_KEYWORDS: set[str] = {
    "outcome", "result", "impact", "effect", "consequence",
    "achievement", "milestone reached", "target met", "goal achieved",
    "objective met", "kpi met", "success metric", "failure",
    "lesson learned", "post-mortem", "retrospective finding",
    "roi", "return on investment", "payback", "break-even",
    "profit", "loss", "revenue growth", "cost reduction",
    "customer satisfaction", "nps", "net promoter score",
    "churn rate", "retention rate", "adoption rate",
    "market share", "time to market", "cycle time",
    "throughput", "efficiency", "productivity gain",
    "quality improvement", "defect rate", "error rate",
    "uptime", "availability", "reliability",
}

_OUTCOME_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(o) for o in sorted(_OUTCOME_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Performance indicator keywords ---------------------------------------

_KPI_KEYWORDS: set[str] = {
    "kpi", "key performance indicator", "metric", "measure",
    "okr", "objective and key result", "mbo", "balanced scorecard",
    "north star metric", "oee", "csat", "ces", "mrr", "arr",
    "ltv", "cac", "cac payback", "gross margin", "net margin",
    "ebitda", "run rate", "burn rate", "runway", "arpu", "acv",
    "tcv", "clv", "churn", "retention", "conversion rate",
    "cpa", "cpc", "cpm", "ctr", "roas", "roi",
    "tco", "total cost of ownership", "unit economics",
    "velocity", "lead time", "cycle time", "throughput",
    "wip", "work in progress", "sla", "slo", "sli",
    "error budget", "availability", "latency", "p99", "p95",
    "p50", "median", "average", "mean", "standard deviation",
    "growth rate", "cagr", "yoy", "qoq", "mom", "ytd",
}

_KPI_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(_KPI_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Theme keywords -------------------------------------------------------

_THEME_KEYWORDS: set[str] = {
    "artificial intelligence", "machine learning", "deep learning",
    "generative ai", "large language model", "llm", "nlp",
    "computer vision", "robotics", "automation", "rpa",
    "blockchain", "web3", "defi", "nft", "cryptocurrency",
    "cloud computing", "saas", "paas", "iaas", "serverless",
    "microservices", "kubernetes", "docker", "containerization",
    "edge computing", "iot", "internet of things", "5g",
    "quantum computing", "augmented reality", "virtual reality",
    "metaverse", "digital twin", "digital transformation",
    "agile", "scrum", "kanban", "lean", "six sigma",
    "design thinking", "systems thinking", "first principles",
    "growth mindset", "product-led growth", "sales-led growth",
    "sustainability", "esg", "carbon neutral", "net zero",
    "circular economy", "renewable energy", "clean tech",
    "diversity", "equity", "inclusion", "belonging",
    "remote work", "hybrid work", "distributed team",
    "gig economy", "creator economy", "attention economy",
    "data privacy", "gdpr", "ccpa", "data sovereignty",
    "zero trust", "defense in depth", "security by design",
    "shift left", "devsecops", "platform engineering",
    "data mesh", "data fabric", "data lakehouse",
    "real-time analytics", "streaming", "event-driven",
    "observability", "monitoring", "alerting", "incident response",
    "site reliability engineering", "chaos engineering",
    "finops", "greenops", "gitops",
}

_THEME_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in sorted(_THEME_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Product keywords (heuristic: known product names) --------------------

_PRODUCT_KEYWORDS: set[str] = {
    "iphone", "ipad", "macbook", "imac", "apple watch", "airpods",
    "windows", "office 365", "microsoft 365", "azure", "teams",
    "aws", "amazon web services", "ec2", "s3", "lambda", "dynamodb",
    "google cloud", "gcp", "workspace", "gmail", "chrome",
    "android", "pixel", "youtube", "google maps",
    "salesforce crm", "slack", "tableau", "mulesoft",
    "servicenow", "workday", "snowflake", "databricks",
    "kubernetes", "docker", "terraform", "ansible", "jenkins",
    "github", "gitlab", "bitbucket", "jira", "confluence",
    "splunk", "datadog", "new relic", "pagerduty",
    "stripe", "twilio", "sendgrid", "auth0", "okta",
    "zoom", "webex", "ringcentral", "8x8",
    "shopify", "magento", "woocommerce", "bigcommerce",
    "sap s/4hana", "oracle erp", "netsuite", "dynamics 365",
    "power bi", "qlik", "looker", "thoughtspot",
    "chatgpt", "gpt-4", "claude", "gemini", "copilot",
    "notion", "airtable", "asana", "monday.com", "trello",
    "figma", "sketch", "adobe xd", "canva",
}

_PRODUCT_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(p) for p in sorted(_PRODUCT_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# -- Service keywords -----------------------------------------------------

_SERVICE_KEYWORDS: set[str] = {
    "consulting", "managed services", "professional services",
    "support services", "customer success", "implementation services",
    "integration services", "migration services", "training services",
    "cloud consulting", "strategy consulting", "management consulting",
    "it services", "outsourcing", "business process outsourcing",
    "software as a service", "platform as a service",
    "infrastructure as a service", "dbaas", "faas",
    "security operations center", "soc as a service",
    "managed detection and response", "mdr", "xdr",
    "penetration testing", "vulnerability assessment",
    "compliance as a service", "audit services",
    "tax services", "legal services", "accounting services",
    "marketing services", "advertising", "creative services",
    "logistics services", "fulfillment services", "shipping",
    "insurance", "banking", "wealth management", "asset management",
    "cloud migration", "application modernization",
    "data analytics services", "ai/ml services",
    "devops services", "platform engineering services",
    "staff augmentation", "managed teams", "nearshoring",
}

_SERVICE_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(s) for s in sorted(_SERVICE_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


# ═══════════════════════════════════════════════════════════════════════
# The Information Extractor
# ═══════════════════════════════════════════════════════════════════════

class InformationExtractor:
    """Extracts structured facts from text and structured data.

    Orchestrates multiple extraction strategies:

    * Regex pattern matching for dates, amounts, names (confidence: 0.85)
    * Keyword / dictionary matching for known entities (confidence: 0.70)
    * Pattern / heuristic rules for abstract concepts (confidence: 0.60 / 0.50)
    * Structured field extraction for tabular / JSON data

    All extracted facts carry full provenance: source reference, location,
    extraction method, confidence, and a surrounding context snippet.

    Typical usage::

        extractor = InformationExtractor(tenant_id="t-123", job_id="j-456")
        facts = extractor.extract_entities(
            "Apple Inc. launched iPhone 15 in Cupertino on 2024-09-12.",
            context={"source": "press_release.txt", "section": "headline"},
        )
        for f in facts:
            print(f.entity_value, f.entity_type.value, f.confidence_score)
    """

    def __init__(
        self,
        tenant_id: str = "",
        job_id: str = "",
        agent_name: str = _RESPONSIBLE_AGENT,
    ):
        self.tenant_id = tenant_id
        self.job_id = job_id
        self.agent_name = agent_name

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract_entities(
        self,
        text: str,
        context: Optional[dict] = None,
    ) -> list[ExtractedFact]:
        """Main extraction pipeline — run all extractors against *text*.

        Args:
            text: Raw or normalized text content.
            context: Optional dict with keys like ``source_reference``,
                     ``source_ingestion_id``, ``source_record_id``,
                     ``section``, ``page``, ``row``, etc.

        Returns:
            Deduplicated list of :class:`ExtractedFact`.
        """
        ctx = context or {}
        source_ref = ctx.get("source_reference", "")
        ingestion_id = ctx.get("source_ingestion_id", "")
        record_id = ctx.get("source_record_id", "")
        section = ctx.get("section", "")

        all_facts: list[ExtractedFact] = []

        # Extract each entity type independently
        all_facts.extend(self.extract_dates(text, source_ref, section))
        all_facts.extend(self.extract_amounts(text, source_ref, section))
        all_facts.extend(self.extract_organizations(text, source_ref, section))
        all_facts.extend(self.extract_locations(text, source_ref, section))
        all_facts.extend(self.extract_people(text, source_ref, section))
        all_facts.extend(self.extract_events(text, source_ref, section))
        all_facts.extend(self.extract_risks(text, source_ref, section))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.PROCESS, _PROCESS_PATTERN, "process",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.OPPORTUNITY, _OPPORTUNITY_PATTERN, "opportunity",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.DEPENDENCY, _DEPENDENCY_PATTERN, "dependency",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.DECISION, _DECISION_PATTERN, "decision",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.OUTCOME, _OUTCOME_PATTERN, "outcome",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.PERFORMANCE_INDICATOR, _KPI_PATTERN, "kpi",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.THEME, _THEME_PATTERN, "theme",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.PRODUCT, _PRODUCT_PATTERN, "product",
        ))
        all_facts.extend(self._extract_keyword_entities(
            text, source_ref, section,
            EntityType.SERVICE, _SERVICE_PATTERN, "service",
        ))

        # Populate shared provenance fields
        for fact in all_facts:
            fact.tenant_id = self.tenant_id
            fact.job_id = self.job_id
            fact.responsible_agent = self.agent_name
            fact.source_ingestion_id = ingestion_id
            fact.source_record_id = record_id

        return _deduplicate_facts(all_facts)

    def extract_dates(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract dates: ISO 8601, US-style, relative, quarters."""
        facts: list[ExtractedFact] = []

        # ISO dates
        for m in _ISO_DATE_REGEX.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.DATE,
                method=ExtractionMethod.REGEX,
                confidence=_CONFIDENCE_REGEX,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        # US-style dates
        for m in _US_DATE_REGEX.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.DATE,
                method=ExtractionMethod.REGEX,
                confidence=_CONFIDENCE_REGEX,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        # Relative dates & quarters
        for m in _RELATIVE_DATE_REGEX.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.DATE,
                method=ExtractionMethod.PATTERN_MATCH,
                confidence=_CONFIDENCE_PATTERN,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        return facts

    def extract_amounts(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract amounts: currency, percentages, quantities with units."""
        facts: list[ExtractedFact] = []

        for pattern in (_CURRENCY_REGEX, _PERCENTAGE_REGEX, _QUANTITY_REGEX):
            for m in pattern.finditer(text):
                facts.append(self._build_fact(
                    entity_value=m.group(1).strip(),
                    entity_type=EntityType.AMOUNT,
                    method=ExtractionMethod.REGEX,
                    confidence=_CONFIDENCE_REGEX,
                    source_ref=source_ref,
                    section=section,
                    text=text,
                    start=m.start(),
                    end=m.end(),
                ))

        return facts

    def extract_organizations(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract organizations: suffix-based regex + known orgs dict."""
        facts: list[ExtractedFact] = []

        # Regex: "Name Inc/Corp/LLC…"
        for m in _ORG_REGEX.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.ORGANIZATION,
                method=ExtractionMethod.REGEX,
                confidence=_CONFIDENCE_REGEX,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        # Keyword: known orgs dictionary
        for m in _KNOWN_ORGS_PATTERN.finditer(text):
            val = m.group(1).strip()
            # Avoid double-counting if already matched by suffix regex
            if not any(
                f.entity_value.lower() == val.lower() for f in facts
            ):
                facts.append(self._build_fact(
                    entity_value=val,
                    entity_type=EntityType.ORGANIZATION,
                    method=ExtractionMethod.KEYWORD_MATCH,
                    confidence=_CONFIDENCE_KEYWORD,
                    source_ref=source_ref,
                    section=section,
                    text=text,
                    start=m.start(),
                    end=m.end(),
                ))

        return facts

    def extract_locations(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract locations from known cities/countries/regions dictionary."""
        facts: list[ExtractedFact] = []

        for m in _LOCATIONS_PATTERN.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.LOCATION,
                method=ExtractionMethod.KEYWORD_MATCH,
                confidence=_CONFIDENCE_KEYWORD,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        return facts

    def extract_people(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract person names using title+name patterns."""
        facts: list[ExtractedFact] = []

        # Title + Name patterns (higher confidence)
        for m in _NAME_REGEX.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.PERSON,
                method=ExtractionMethod.REGEX,
                confidence=_CONFIDENCE_REGEX,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        # Simple capitalized name pairs (lower confidence)
        # Skip names already captured as orgs or locations
        for m in _SIMPLE_NAME_REGEX.finditer(text):
            val = m.group(1).strip()
            # Filter out names that are actually orgs, locations, or events
            if self._is_likely_name(val) and not any(
                f.entity_value.lower() == val.lower() for f in facts
            ):
                facts.append(self._build_fact(
                    entity_value=val,
                    entity_type=EntityType.PERSON,
                    method=ExtractionMethod.HEURISTIC,
                    confidence=_CONFIDENCE_HEURISTIC,
                    source_ref=source_ref,
                    section=section,
                    text=text,
                    start=m.start(),
                    end=m.end(),
                ))

        return facts

    def extract_events(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract event indicators from keyword dictionary."""
        facts: list[ExtractedFact] = []

        for m in _EVENT_PATTERN.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=EntityType.EVENT,
                method=ExtractionMethod.KEYWORD_MATCH,
                confidence=_CONFIDENCE_KEYWORD,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        return facts

    def extract_risks(
        self, text: str, source_ref: str = "", section: str = ""
    ) -> list[ExtractedFact]:
        """Extract risk statements via regex patterns for risk language."""
        facts: list[ExtractedFact] = []

        for m in _RISK_REGEX.finditer(text):
            snippet = _extract_snippet(text, m.start(), m.end(), window=80)
            facts.append(self._build_fact(
                entity_value=snippet.strip(),
                entity_type=EntityType.RISK,
                method=ExtractionMethod.REGEX,
                confidence=_CONFIDENCE_REGEX,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
                override_snippet=snippet,
            ))

        return facts

    def extract_from_structured(
        self,
        records: Sequence[dict],
        field_mapping: dict[str, EntityType],
        *,
        source_ref: str = "structured_data",
        source_ingestion_id: str = "",
        source_record_id: str = "",
        section: str = "",
    ) -> list[ExtractedFact]:
        """Extract facts from structured data (CSV rows, JSON objects, DB records).

        Args:
            records: A sequence of dicts (one per row / record).
            field_mapping: Maps field names to ``EntityType`` values,
                e.g. ``{"company_name": EntityType.ORGANIZATION, "city": EntityType.LOCATION}``.
            source_ref: Human-readable source label.
            source_ingestion_id: ID of the ingestion this data came from.
            source_record_id: Base record ID.
            section: Document section or sheet name.

        Returns:
            Deduplicated list of :class:`ExtractedFact`.
        """
        facts: list[ExtractedFact] = []

        for row_idx, record in enumerate(records):
            for field_name, entity_type in field_mapping.items():
                value = record.get(field_name)
                if value is None or (isinstance(value, str) and not value.strip()):
                    continue

                entity_value = str(value).strip()
                location = _make_location(
                    source_ref, lineno=row_idx + 1,
                    extra=f"field '{field_name}'",
                )

                facts.append(ExtractedFact(
                    fact_id=str(uuid4()),
                    entity_value=entity_value,
                    entity_type=entity_type,
                    source_ingestion_id=source_ingestion_id,
                    source_record_id=source_record_id,
                    source_reference=source_ref,
                    location_within_source=location,
                    extraction_method=ExtractionMethod.STRUCTURED_FIELD,
                    confidence_score=0.95,
                    tenant_id=self.tenant_id,
                    job_id=self.job_id,
                    extracted_at=datetime.now(timezone.utc).isoformat(),
                    responsible_agent=self.agent_name,
                    context_snippet=entity_value,
                    metadata={"row": row_idx + 1, "field": field_name},
                ))

        return _deduplicate_facts(facts)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_fact(
        self,
        entity_value: str,
        entity_type: EntityType,
        method: ExtractionMethod,
        confidence: float,
        source_ref: str,
        section: str,
        text: str,
        start: int,
        end: int,
        override_snippet: Optional[str] = None,
    ) -> ExtractedFact:
        """Construct one :class:`ExtractedFact` with consistent metadata."""
        if override_snippet is not None:
            snippet = override_snippet
        else:
            snippet = _extract_snippet(text, start, end)

        lineno = text[:start].count("\n") + 1 if "\n" in text else 1
        location = _make_location(source_ref, lineno=lineno, extra=section)

        return ExtractedFact(
            fact_id=str(uuid4()),
            entity_value=entity_value,
            entity_type=entity_type,
            source_ingestion_id="",
            source_record_id="",
            source_reference=source_ref,
            location_within_source=location,
            extraction_method=method,
            confidence_score=confidence,
            tenant_id=self.tenant_id,
            job_id=self.job_id,
            extracted_at=datetime.now(timezone.utc).isoformat(),
            responsible_agent=self.agent_name,
            context_snippet=snippet,
            metadata={},
        )

    def _extract_keyword_entities(
        self,
        text: str,
        source_ref: str,
        section: str,
        entity_type: EntityType,
        pattern: re.Pattern,
        category_label: str,
    ) -> list[ExtractedFact]:
        """Generic keyword-based extraction for a given entity type."""
        facts: list[ExtractedFact] = []

        for m in pattern.finditer(text):
            facts.append(self._build_fact(
                entity_value=m.group(1).strip(),
                entity_type=entity_type,
                method=ExtractionMethod.KEYWORD_MATCH,
                confidence=_CONFIDENCE_KEYWORD,
                source_ref=source_ref,
                section=section,
                text=text,
                start=m.start(),
                end=m.end(),
            ))

        return facts

    @staticmethod
    def _is_likely_name(value: str) -> bool:
        """Heuristic: check if a capitalized pair is likely a person name.

        Filters out strings that look like orgs, locations, events, months,
        or products.
        """
        vl = value.lower()
        # Skip if any word matches known non-person categories
        words = vl.split()
        for w in words:
            if w in _ORG_SUFFIX_WORDS:
                return False
            if w in _EVENT_KEYWORDS:
                return False
        # Skip known locations
        if vl in _KNOWN_LOCATIONS:
            return False
        # Skip known products
        if vl in _PRODUCT_KEYWORDS:
            return False
        # Skip common false positives (months, days, etc.)
        false_positives = {
            "monday", "tuesday", "wednesday", "thursday", "friday",
            "saturday", "sunday", "january", "february", "march",
            "april", "may", "june", "july", "august", "september",
            "october", "november", "december",
            "new york", "los angeles", "san francisco", "san diego",
            "hong kong", "south korea", "north america", "european union",
        }
        if vl in false_positives:
            return False
        return True


# ═══════════════════════════════════════════════════════════════════════
# Batch deduplication
# ═══════════════════════════════════════════════════════════════════════

def _deduplicate_facts(facts: list[ExtractedFact]) -> list[ExtractedFact]:
    """Remove duplicate facts based on (entity_value, entity_type, source).

    When duplicates are found, keeps the one with the *highest* confidence
    and widest context snippet.

    Args:
        facts: Potentially duplicated list of extracted facts.

    Returns:
        Deduplicated list preserving original order for unique items.
    """
    seen: OrderedDict[str, ExtractedFact] = OrderedDict()

    for fact in facts:
        key = _dedup_key(fact)

        if key in seen:
            existing = seen[key]
            # Keep the higher-confidence extraction
            if fact.confidence_score > existing.confidence_score:
                seen[key] = fact
            elif (
                fact.confidence_score == existing.confidence_score
                and len(fact.context_snippet) > len(existing.context_snippet)
            ):
                seen[key] = fact
        else:
            seen[key] = fact

    return list(seen.values())


def _dedup_key(fact: ExtractedFact) -> str:
    """Stable dedup key: normalized (value, type, source)."""
    value_norm = _normalize_for_dedup(fact.entity_value)
    return (
        f"{value_norm}"
        f"|{fact.entity_type.value}"
        f"|{fact.source_reference}"
    ).lower()


def _normalize_for_dedup(value: str) -> str:
    """Normalize a string for deduplication comparison.

    Strips extra whitespace, collapses multiple spaces, converts to lowercase.
    """
    return re.sub(r"\s+", " ", value.strip()).lower()


# ═══════════════════════════════════════════════════════════════════════
# Convenience: extract from NormalizedRecord
# ═══════════════════════════════════════════════════════════════════════

def extract_from_normalized_record(
    record: NormalizedRecord,
    extractor: Optional[InformationExtractor] = None,
    context: Optional[dict] = None,
) -> list[ExtractedFact]:
    """Extract facts from a single :class:`NormalizedRecord`.

    Examines text fields in both ``original_record`` and ``normalized_record``.
    Falls back to structured extraction if dict fields map cleanly to known
    entity types.

    Args:
        record: The normalized record to extract from.
        extractor: An existing :class:`InformationExtractor` instance (created
            if not supplied).
        context: Additional context dict (merged with record metadata).

    Returns:
        Deduplicated list of :class:`ExtractedFact`.
    """
    if extractor is None:
        extractor = InformationExtractor(
            tenant_id=record.tenant_id,
            job_id=record.job_id,
        )

    ctx = {
        "source_reference": f"record:{record.record_id}",
        "source_ingestion_id": record.ingestion_id,
        "source_record_id": record.record_id,
        **(context or {}),
    }

    all_facts: list[ExtractedFact] = []

    # Extract from text fields in normalized record first
    for field_name, value in record.normalized_record.items():
        if isinstance(value, str) and len(value) > 3:
            field_ctx = {**ctx, "section": f"field:{field_name}"}
            all_facts.extend(extractor.extract_entities(value, field_ctx))

    # Fall back to original record for fields not in normalized
    normalized_keys = set(record.normalized_record.keys())
    for field_name, value in record.original_record.items():
        if field_name not in normalized_keys and isinstance(value, str) and len(value) > 3:
            field_ctx = {**ctx, "section": f"original:{field_name}"}
            all_facts.extend(extractor.extract_entities(value, field_ctx))

    return _deduplicate_facts(all_facts)


def batch_extract_from_records(
    records: Sequence[NormalizedRecord],
    extractor: Optional[InformationExtractor] = None,
    context: Optional[dict] = None,
) -> list[ExtractedFact]:
    """Extract facts from a batch of :class:`NormalizedRecord` objects.

    Useful for processing records from a mining job.

    Args:
        records: Sequence of normalized records.
        extractor: Existing extractor instance (created per-batch if not given).
        context: Shared context dict passed to every record extraction.

    Returns:
        Deduplicated list across all records.
    """
    if extractor is None and records:
        first = records[0]
        extractor = InformationExtractor(
            tenant_id=first.tenant_id,
            job_id=first.job_id,
        )

    all_facts: list[ExtractedFact] = []
    for record in records:
        all_facts.extend(extract_from_normalized_record(record, extractor, context))

    return _deduplicate_facts(all_facts)
