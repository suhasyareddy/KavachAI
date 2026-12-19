from typing import Any, List, Literal, Optional
from pydantic import BaseModel, Field


RiskLevel = Literal["SAFE", "CAUTION", "HIGH_RISK"]
SubmissionType = Literal["text", "screenshot", "audio", "apk"]


class AnalyzeJsonRequest(BaseModel):
    """JSON payload sent by the frontend when no file is attached."""

    type: SubmissionType = "text"
    content: str = ""
    recorded_audio_sample: bool = False
    language: str = "en"


class AnalyzeResponse(BaseModel):
    """Threat analysis response shape expected by lib/api.js and ScanResultCard."""

    riskLevel: RiskLevel
    score: int = Field(ge=0, le=100)
    category: str
    redFlags: List[str] = Field(default_factory=list)
    security_flags: List[str] = Field(default_factory=list)
    explanation: str
    recommendedActions: List[str] = Field(default_factory=list)
    categoryHint: Optional[str] = None


class ScanTextRequest(BaseModel):
    """Request payload for POST /api/scan-text (accepts either text or content)."""

    text: Optional[str] = None
    content: Optional[str] = None
    language: str = "en"
    category_hint: Optional[str] = None
    phone_number: Optional[str] = None
    sender_header: Optional[str] = None


class UrlInspectionResult(BaseModel):
    originalUrl: str
    finalUrl: str
    decodedHost: str = ""
    redirectChain: List[str] = Field(default_factory=list)
    chainSummary: str
    isShortener: bool = False
    originalDomain: str = ""
    finalDomain: str = ""
    tld: str = ""
    redFlags: List[str] = Field(default_factory=list)
    securityFlags: List[str] = Field(default_factory=list)
    urlhausStatus: str = "unchecked"
    probeBlocked: bool = False
    probeBlockReason: Optional[str] = None


class RuleLayerDetails(BaseModel):
    triggeredBuckets: List[str] = Field(default_factory=list)
    bucketCount: int = 0
    bucketMatches: dict[str, List[str]] = Field(default_factory=dict)
    extractedUrls: List[str] = Field(default_factory=list)
    suspiciousUrls: List[dict[str, str]] = Field(default_factory=list)
    urlInspections: List[UrlInspectionResult] = Field(default_factory=list)
    leetspeakNormalized: bool = False
    ruleScore: int = Field(ge=0, le=100)
    ruleHighRisk: bool = False


class WeightedScamWord(BaseModel):
    word: str
    weight: float


class MlLayerDetails(BaseModel):
    scamProbability: float = Field(ge=0.0, le=1.0)
    mlScore: int = Field(ge=0, le=100)
    prediction: str
    modelLoaded: bool
    topScamWords: List[str] = Field(default_factory=list)
    topWeightedWords: List[WeightedScamWord] = Field(default_factory=list)


class AiLayerDetails(BaseModel):
    model: str
    language: str
    usedGroq: bool


class ScanTextLayers(BaseModel):
    rules: RuleLayerDetails
    ml: MlLayerDetails
    ai: AiLayerDetails


class CallInspectionResult(BaseModel):
    """Real Google phonenumbers telecom inspection + community report metadata."""

    rawInput: str = ""
    normalizedNumber: str = ""
    e164: str = ""
    isValid: bool = False
    isPossible: bool = False
    countryCode: str = ""
    regionCode: str = ""
    countryOrRegion: str = ""
    carrier: str = ""
    numberType: str = ""
    timeZones: List[str] = Field(default_factory=list)
    traiPrefix: Optional[str] = None
    spoofedInternational: bool = False
    communityReportCount: int = 0
    wasIncremented: bool = False
    telecomScore: int = Field(default=0, ge=0, le=100)
    redFlags: List[str] = Field(default_factory=list)
    securityFlags: List[str] = Field(default_factory=list)


class BankSmsInspectionResult(BaseModel):
    """Indian banking TRAI DLT header + UPI collect-request trap verification."""

    senderInput: str = ""
    headerType: str = "NOT_PROVIDED"
    matchedHeader: str = ""
    matchedBankName: str = ""
    isOfficialDltHeader: bool = False
    isPersonalMobileNumber: bool = False
    upiCollectTrapDetected: bool = False
    upiTraps: List[str] = Field(default_factory=list)
    bankSmsScore: int = Field(default=0, ge=0, le=100)
    redFlags: List[str] = Field(default_factory=list)
    securityFlags: List[str] = Field(default_factory=list)


class ScanTextResponse(AnalyzeResponse):
    """3-layer scan response for POST /api/scan-text."""

    riskyWords: List[str] = Field(default_factory=list)
    layers: ScanTextLayers
    callInspection: Optional[CallInspectionResult] = None
    bankSmsInspection: Optional[BankSmsInspectionResult] = None


class ScanImageResponse(ScanTextResponse):
    """OCR + QR + 3-layer scan response for POST /api/scan-image."""

    extractedText: str = ""
    ocrEngine: str = "easyocr"
    ocrLanguages: List[str] = Field(default_factory=lambda: ["en", "hi"])
    ocrSucceeded: bool = True
    ocrWarning: Optional[str] = None
    qrPayloads: List[str] = Field(default_factory=list)
    qrUrls: List[str] = Field(default_factory=list)
    preprocessingApplied: List[str] = Field(default_factory=list)


class ScanAudioResponse(ScanTextResponse):
    """Groq Whisper transcription + 3-layer scan response for POST /api/scan-audio."""

    transcript: str = ""
    detectedLanguage: Optional[str] = None
    transcriptionModel: str = "whisper-large-v3"
    audioPreprocessed: bool = True
    audioFormat: str = "16kHz mono WAV (normalized)"


class DangerousPermissionInfo(BaseModel):
    permission: str
    shortName: str
    risk: str


class FlaggedPermissionCombo(BaseModel):
    name: str
    permissions: List[str] = Field(default_factory=list)
    explanation: str


class ScanApkResponse(AnalyzeResponse):
    """Static AndroidManifest.xml inspection response for POST /api/scan-apk."""

    verdict: Literal["RED", "YELLOW", "GREEN"]
    packageName: Optional[str] = None
    appName: Optional[str] = None
    permissions: List[str] = Field(default_factory=list)
    dangerousPermissions: List[DangerousPermissionInfo] = Field(default_factory=list)
    flaggedCombinations: List[FlaggedPermissionCombo] = Field(default_factory=list)
    inspectorLibrary: str = "androguard"


class DashboardKPIs(BaseModel):
    totalScans: str
    scamsBlocked: str
    topScamType: str
    topLanguage: str
    weeklyGrowth: str
    savedEstimate: str


class DashboardCategory(BaseModel):
    name: str
    count: int
    percent: int = Field(ge=0, le=100)
    color: str


class DashboardRiskSlice(BaseModel):
    label: str
    value: int = Field(ge=0, le=100)
    count: int
    stroke: str
    badgeClass: str


class DashboardTickerItem(BaseModel):
    id: str
    city: str
    type: str
    risk: Literal["HIGH_RISK", "CAUTION", "SAFE"]
    time: str
    summary: str


class DashboardResponse(BaseModel):
    """Dashboard payload expected by app/dashboard/page.js."""

    kpis: DashboardKPIs
    categories: List[DashboardCategory]
    riskBreakdown: List[DashboardRiskSlice]
    liveTicker: List[DashboardTickerItem]
    isDemoData: bool = False
    dataSource: Literal["database", "demo"] = "database"


class ChartJsDataset(BaseModel):
    label: str
    data: List[int] = Field(default_factory=list)
    backgroundColor: Any = None
    borderColor: Any = None
    borderWidth: Optional[int] = None


class ChartJsData(BaseModel):
    labels: List[str] = Field(default_factory=list)
    datasets: List[ChartJsDataset] = Field(default_factory=list)


class StatsSummary(BaseModel):
    totalScans: int
    highRiskCount: int
    cautionCount: int
    safeCount: int
    sosAlertsCount: int = 0
    topCategory: str
    topScanType: str


class AnonymizedScanMetadataItem(BaseModel):
    timestamp: str
    scanType: Literal["text", "url", "image", "audio", "call", "apk"]
    scamCategory: str
    riskLevel: RiskLevel


class StatsResponse(BaseModel):
    """Chart.js-formatted anonymized telemetry payload for GET /api/stats."""

    summary: StatsSummary
    riskDistributionChart: ChartJsData
    scanTypeChart: ChartJsData
    topCategoriesChart: ChartJsData
    dailyTrendChart: ChartJsData
    recentMetadata: List[AnonymizedScanMetadataItem] = Field(default_factory=list)


class RequestOtpPayload(BaseModel):
    phone: str


class VerifyOtpPayload(BaseModel):
    phone: str
    otp: str


class EmailLoginPayload(BaseModel):
    email: str
    password: str


class AuthUser(BaseModel):
    name: str
    identifier: str
    role: str = "Citizen Shield"


class AuthResponse(BaseModel):
    ok: bool = True
    user: AuthUser
    message: Optional[str] = None


class DarkwebCheckRequest(BaseModel):
    email: Optional[str] = None
    password: Optional[str] = None
    check_type: Optional[Literal["email", "password", "both"]] = None
    language: str = "en"


class DarkwebCheckResponse(BaseModel):
    email: str = ""
    checkType: Literal["email", "password", "both"] = "email"
    pwnedCount: Optional[int] = None
    sha1Prefix: Optional[str] = None
    riskLevel: Literal["Low", "Medium", "High"]
    breachCount: int
    breaches: List[str] = Field(default_factory=list)
    breachDetails: List[dict[str, Any]] = Field(default_factory=list)
    exposedDataTypes: List[str] = Field(default_factory=list)
    pastesCount: int = 0
    summary: str
    recoverySteps: List[str] = Field(default_factory=list)
    language: str = "en"
    usedGroq: bool = False
    aiModel: str = ""


class TtsRequest(BaseModel):
    text: str
    language: str = "en"


class ChatMessageItem(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessageItem] = Field(default_factory=list)
    language: str = "en"


class ChatResponse(BaseModel):
    reply: str
    language: str = "en"
    usedGroq: bool = False
    aiModel: str = ""
    detectedRiskLevel: Optional[RiskLevel] = None


class SosAlertRequest(BaseModel):
    family_phone: str
    user_name: str = "Your Family Member"
    scam_type: str = "Suspected Cyber Scam"
    language: str = "en"


class SosAlertResponse(BaseModel):
    status: Literal["sent", "fallback"]
    message_sid: str = ""
    wa_url: str
    detail: str


class TranslateRequest(BaseModel):
    text: str
    target_language: str = "en"


class TranslateResponse(BaseModel):
    translatedText: str
    targetLanguage: str = "en"
    usedGroq: bool = False
    aiModel: str = ""
