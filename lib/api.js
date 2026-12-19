import { MOCK_DASHBOARD_DATA, MOCK_SCAN_RESULTS } from "@/data/mockData";

export const API_BASE_URL =
  (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export const UPLOAD_RULES = {
  screenshot: {
    maxBytes: 5 * 1024 * 1024, // 5 MB
    maxLabel: "5 MB",
    allowedExtensions: [".png", ".jpg", ".jpeg", ".webp"],
    allowedMimeTypes: ["image/png", "image/jpeg", "image/jpg", "image/webp"],
  },
  audio: {
    maxBytes: 15 * 1024 * 1024, // 15 MB
    maxLabel: "15 MB",
    allowedExtensions: [".mp3", ".wav", ".m4a", ".ogg", ".webm"],
    allowedMimeTypes: [
      "audio/mpeg",
      "audio/mp3",
      "audio/wav",
      "audio/x-wav",
      "audio/wave",
      "audio/mp4",
      "audio/x-m4a",
      "audio/m4a",
      "audio/aac",
      "audio/ogg",
      "application/ogg",
      "audio/webm",
      "video/webm",
    ],
  },
  apk: {
    maxBytes: 50 * 1024 * 1024, // 50 MB
    maxLabel: "50 MB",
    allowedExtensions: [".apk"],
    allowedMimeTypes: [
      "application/vnd.android.package-archive",
      "application/octet-stream",
      "application/zip",
    ],
  },
};

/**
 * Validates file type (extension + MIME when available) and file size before acceptance.
 */
export function validateUploadFile(file, kind) {
  if (!file) {
    return { valid: false, error: "No file selected." };
  }

  const rule = UPLOAD_RULES[kind];
  if (!rule) {
    return { valid: false, error: "Unsupported upload category." };
  }

  const lowerName = (file.name || "").toLowerCase();
  const hasValidExt = rule.allowedExtensions.some((ext) => lowerName.endsWith(ext));
  const normalizedMime = file.type
    ? file.type.split(";")[0].trim().toLowerCase()
    : "";
  const hasValidMime =
    !normalizedMime || rule.allowedMimeTypes.includes(normalizedMime);

  if (!hasValidExt || !hasValidMime) {
    return {
      valid: false,
      error: `Invalid file type. Allowed formats: ${rule.allowedExtensions.join(", ")}`,
    };
  }

  if (file.size <= 0) {
    return { valid: false, error: "The selected file appears to be empty." };
  }

  if (file.size > rule.maxBytes) {
    return {
      valid: false,
      error: `File is too large (${(file.size / (1024 * 1024)).toFixed(2)} MB). Maximum allowed size is ${rule.maxLabel}.`,
    };
  }

  return { valid: true, error: null };
}

/**
 * Checks whether the FastAPI backend is reachable at /health (or root).
 */
export async function checkBackendHealth(timeoutMs = 2500) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      signal: controller.signal,
    });
    clearTimeout(timer);
    return response.ok;
  } catch {
    clearTimeout(timer);
    return false;
  }
}

const CATEGORY_SCAN_TABS = [
  "digital_arrest",
  "cybercrime_attack",
  "spam_call",
  "bank_otp",
];

/**
 * Infers the most relevant government reporting category from tab or scan text/category.
 */
function inferCategoryHint({ tab, textInput = "", category = "", explanation = "" }) {
  if (CATEGORY_SCAN_TABS.includes(tab)) {
    return tab;
  }
  const combined = `${category || ""} ${explanation || ""} ${textInput || ""}`.toLowerCase();
  if (
    combined.includes("digital arrest") ||
    combined.includes("cbi") ||
    combined.includes("narcotics") ||
    combined.includes("warrant") ||
    combined.includes("skype")
  ) {
    return "digital_arrest";
  }
  if (
    combined.includes("otp") ||
    combined.includes("upi") ||
    combined.includes("collect request") ||
    combined.includes("bank") ||
    combined.includes("debit") ||
    combined.includes("kyc") ||
    combined.includes("rbi")
  ) {
    return "bank_otp";
  }
  if (
    combined.includes("spam") ||
    combined.includes("fraud call") ||
    combined.includes("caller") ||
    combined.includes("trai") ||
    combined.includes("sim") ||
    combined.includes("ivr") ||
    combined.includes("voice")
  ) {
    return "spam_call";
  }
  return "cybercrime_attack";
}

/**
 * Picks a realistic mock response based on the input tab and content.
 */
function buildMockAnalysis({ tab, textInput, apkInput, file }) {
  if (tab === "digital_arrest") {
    const content = (textInput || "").toLowerCase();
    if (
      content.length < 30 &&
      !content.includes("cbi") &&
      !content.includes("arrest") &&
      !content.includes("police") &&
      !content.includes("customs") &&
      !content.includes("video")
    ) {
      return { ...MOCK_SCAN_RESULTS.cautionText, categoryHint: "digital_arrest" };
    }
    return { ...MOCK_SCAN_RESULTS.digitalArrestHighRisk };
  }

  if (tab === "cybercrime_attack") {
    return { ...MOCK_SCAN_RESULTS.cybercrimeAttackHighRisk };
  }

  if (tab === "spam_call") {
    return { ...MOCK_SCAN_RESULTS.spamCallHighRisk };
  }

  if (tab === "bank_otp") {
    return { ...MOCK_SCAN_RESULTS.bankOtpHighRisk };
  }

  if (tab === "screenshot") {
    return { ...MOCK_SCAN_RESULTS.screenshotHighRisk, categoryHint: "digital_arrest" };
  }

  if (tab === "audio") {
    return { ...MOCK_SCAN_RESULTS.audioHighRisk, categoryHint: "spam_call" };
  }

  if (tab === "apk") {
    const combined = `${apkInput || ""} ${file?.name || ""}`.toLowerCase();
    if (
      combined.includes("play.google.com") &&
      !combined.includes(".apk")
    ) {
      return {
        riskLevel: "CAUTION",
        score: 42,
        category: "Verify Official Publisher on Google Play",
        redFlags: [
          "Always verify developer name and reviews before installing",
        ],
        explanation:
          "This appears to be a Google Play Store reference rather than a raw .apk installer. Still verify that the publisher matches the official bank or government agency.",
        recommendedActions: [
          "Check the developer email and download count on Google Play.",
          "Never install apps recommended by callers on WhatsApp or phone calls.",
        ],
      };
    }
    return { ...MOCK_SCAN_RESULTS.apkHighRisk };
  }

  // Text / URL heuristics for realistic interactive feedback
  const content = (textInput || "").toLowerCase();
  const highRiskKeywords = [
    "bescom",
    "disconnect",
    "digital arrest",
    "cbi",
    "customs",
    "fedex",
    "rbi",
    "kyc",
    "otp",
    "urgent",
    "warrant",
    "seized",
    "challan",
    "bit.ly",
    ".top",
    ".xyz",
    "aadhaar",
    "lottery",
    "prize",
    "upi pin",
    "verify",
  ];

  const cautionKeywords = [
    "http://",
    "https://",
    "offer",
    "cashback",
    "free",
    "click",
    "congratulations",
    "bonus",
    "claim",
  ];

  const matchedHigh = highRiskKeywords.filter((kw) => content.includes(kw));
  const matchedCaution = cautionKeywords.filter((kw) => content.includes(kw));

  if (matchedHigh.length >= 2 || content.includes(".top") || content.includes(".xyz") || content.includes("bescom")) {
    return { ...MOCK_SCAN_RESULTS.highRiskText };
  }

  if (matchedHigh.length === 1 || matchedCaution.length >= 1) {
    return { ...MOCK_SCAN_RESULTS.cautionText };
  }

  return { ...MOCK_SCAN_RESULTS.safeText };
}

/**
 * Centralized analysis function pointing to POST /api/analyze on the FastAPI backend.
 * Separates Demo Mode from Live Mode and falls back gracefully if the backend is offline.
 */
export async function analyzeSubmission({
  mode = "demo",
  tab,
  textInput = "",
  phoneNumber = "",
  senderHeader = "",
  apkInput = "",
  file = null,
  language = "en",
}) {
  // Demo Mode: deterministic local simulation without calling backend
  if (mode !== "live") {
    await new Promise((resolve) => setTimeout(resolve, 650));
    const mock = buildMockAnalysis({ tab, textInput, apkInput, file });
    return {
      ...mock,
      categoryHint:
        mock.categoryHint ||
        inferCategoryHint({
          tab,
          textInput,
          category: mock.category,
          explanation: mock.explanation,
        }),
      language,
      source: "demo",
      analyzedAt: new Date().toISOString(),
    };
  }

  // Live Mode: route to the dedicated FastAPI endpoint for each scan type
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);

  try {
    let response;

    if (tab === "text" || CATEGORY_SCAN_TABS.includes(tab)) {
      const payload = {
        text: textInput,
        language,
      };
      if (CATEGORY_SCAN_TABS.includes(tab)) {
        payload.category_hint = tab;
      }
      if (phoneNumber && phoneNumber.trim()) {
        payload.phone_number = phoneNumber.trim();
      }
      if (senderHeader && senderHeader.trim()) {
        payload.sender_header = senderHeader.trim();
      }
      response = await fetch(`${API_BASE_URL}/api/scan-text`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
        signal: controller.signal,
      });
    } else if (tab === "screenshot" && file) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("language", language);
      if (textInput) formData.append("input", textInput);

      response = await fetch(`${API_BASE_URL}/api/scan-image`, {
        method: "POST",
        body: formData,
        signal: controller.signal,
      });
    } else if (tab === "audio" && file) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("language", language);
      if (textInput) formData.append("input", textInput);

      response = await fetch(`${API_BASE_URL}/api/scan-audio`, {
        method: "POST",
        body: formData,
        signal: controller.signal,
      });
    } else if (tab === "apk" && file) {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("language", language);

      response = await fetch(`${API_BASE_URL}/api/scan-apk`, {
        method: "POST",
        body: formData,
        signal: controller.signal,
      });
    } else if (tab === "audio" && !file) {
      const validationError = new Error(
        "Please upload an audio file or record microphone audio before scanning."
      );
      validationError.isClientValidation = true;
      throw validationError;
    } else {
      response = await fetch(`${API_BASE_URL}/api/analyze`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          type: tab,
          content: tab === "apk" ? apkInput : textInput,
          recorded_audio_sample: false,
          language,
        }),
        signal: controller.signal,
      });
    }

    clearTimeout(timer);

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      const detail = errData?.detail || `Backend responded with HTTP ${response.status}`;
      if (response.status >= 400 && response.status < 500) {
        const validationError = new Error(detail);
        validationError.isClientValidation = true;
        throw validationError;
      }
      throw new Error(detail);
    }

    const data = await response.json();
    return {
      riskLevel: data.riskLevel || data.risk_level || "CAUTION",
      score: typeof data.score === "number" ? data.score : 65,
      category: data.category || "Backend Threat Analysis",
      categoryHint:
        data.categoryHint ||
        inferCategoryHint({
          tab,
          textInput,
          category: data.category,
          explanation: data.explanation,
        }),
      redFlags: Array.isArray(data.redFlags || data.red_flags)
        ? data.redFlags || data.red_flags
        : [],
      securityFlags: Array.isArray(data.security_flags || data.securityFlags)
        ? data.security_flags || data.securityFlags
        : [],
      riskyWords: Array.isArray(data.riskyWords) ? data.riskyWords : [],
      layers: data.layers || null,
      callInspection: data.callInspection || null,
      bankSmsInspection: data.bankSmsInspection || null,
      extractedText: data.extractedText || "",
      ocrEngine: data.ocrEngine || "",
      ocrLanguages: Array.isArray(data.ocrLanguages) ? data.ocrLanguages : [],
      ocrSucceeded: typeof data.ocrSucceeded === "boolean" ? data.ocrSucceeded : true,
      ocrWarning: data.ocrWarning || null,
      qrUrls: Array.isArray(data.qrUrls) ? data.qrUrls : [],
      qrPayloads: Array.isArray(data.qrPayloads) ? data.qrPayloads : [],
      transcript: data.transcript || "",
      detectedLanguage: data.detectedLanguage || "",
      packageName: data.packageName || "",
      appName: data.appName || "",
      verdict: data.verdict || "",
      dangerousPermissions: Array.isArray(data.dangerousPermissions)
        ? data.dangerousPermissions
        : [],
      explanation:
        data.explanation || "Analysis completed by the live FastAPI engine.",
      recommendedActions: Array.isArray(
        data.recommendedActions || data.recommended_actions
      )
        ? data.recommendedActions || data.recommended_actions
        : [],
      language: data.layers?.ai?.language || language,
      source: "live",
      analyzedAt: new Date().toISOString(),
    };
  } catch (err) {
    clearTimeout(timer);
    if (err?.isClientValidation) {
      throw err;
    }
    const mock = buildMockAnalysis({ tab, textInput, apkInput, file });
    return {
      ...mock,
      categoryHint:
        mock.categoryHint ||
        inferCategoryHint({
          tab,
          textInput,
          category: mock.category,
          explanation: mock.explanation,
        }),
      language,
      source: "fallback",
      fallbackReason: err?.message || "FastAPI backend unreachable",
      analyzedAt: new Date().toISOString(),
    };
  }
}

/**
 * Centralized dashboard stats fetcher with Demo/Live separation and graceful fallback.
 */
export async function fetchDashboardStats(mode = "demo") {
  if (mode !== "live") {
    return {
      ...MOCK_DASHBOARD_DATA,
      isDemoData: true,
      sqliteStats: null,
      source: "demo",
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);

  try {
    const [dashRes, statsRes] = await Promise.allSettled([
      fetch(`${API_BASE_URL}/api/dashboard`, {
        method: "GET",
        signal: controller.signal,
      }),
      fetch(`${API_BASE_URL}/api/stats`, {
        method: "GET",
        signal: controller.signal,
      }),
    ]);
    clearTimeout(timer);

    if (dashRes.status !== "fulfilled" || !dashRes.value.ok) {
      throw new Error("Dashboard endpoint unreachable");
    }

    const data = await dashRes.value.json();
    let sqliteStats = null;
    if (statsRes.status === "fulfilled" && statsRes.value.ok) {
      sqliteStats = await statsRes.value.json().catch(() => null);
    }

    return {
      ...data,
      isDemoData: Boolean(data?.isDemoData),
      sqliteStats,
      source: "live",
    };
  } catch {
    clearTimeout(timer);
    return {
      ...MOCK_DASHBOARD_DATA,
      isDemoData: true,
      sqliteStats: null,
      source: "fallback",
    };
  }
}

const AUTH_DISABLED_MESSAGE =
  "Account login and SMS OTP are disabled in this preview (no server session verification configured). You can use all KavachAI tools openly without signing in.";

/**
 * OTP request helper: real SMS OTP dispatch is disabled until an SMS gateway and session store exist.
 */
export async function requestLoginOtp({ mode = "demo", phone }) {
  const cleaned = String(phone || "").replace(/\D/g, "");
  if (cleaned.length !== 10) {
    return { ok: false, error: "Please enter a valid 10-digit Indian mobile number." };
  }

  if (mode !== "live") {
    return { ok: false, disabled: true, demoOnly: true, error: AUTH_DISABLED_MESSAGE };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 3500);
  try {
    const res = await fetch(`${API_BASE_URL}/api/auth/request-otp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: `+91${cleaned}` }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      return {
        ok: false,
        disabled: res.status === 501,
        error: data?.detail || AUTH_DISABLED_MESSAGE,
      };
    }
    return { ok: true, source: "live" };
  } catch {
    clearTimeout(timer);
    return { ok: false, disabled: true, error: AUTH_DISABLED_MESSAGE };
  }
}

/**
 * OTP verification helper: never allows hardcoded OTP bypasses.
 */
export async function verifyLoginOtp({ mode = "demo", phone, otp }) {
  const cleanedPhone = String(phone || "").replace(/\D/g, "");
  const cleanedOtp = String(otp || "").trim();
  if (!/^\d{6}$/.test(cleanedOtp)) {
    return { ok: false, error: "Please enter the 6-digit OTP." };
  }

  if (mode !== "live") {
    return { ok: false, disabled: true, demoOnly: true, error: AUTH_DISABLED_MESSAGE };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 3500);
  try {
    const res = await fetch(`${API_BASE_URL}/api/auth/verify-otp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: `+91${cleanedPhone}`, otp: cleanedOtp }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      return {
        ok: false,
        disabled: res.status === 501,
        error: data?.detail || AUTH_DISABLED_MESSAGE,
      };
    }
    return {
      ok: true,
      source: "live",
      user: data.user,
    };
  } catch {
    clearTimeout(timer);
    return { ok: false, disabled: true, error: AUTH_DISABLED_MESSAGE };
  }
}

/**
 * Email/password helper: never falls back to client-side acceptance on backend errors.
 */
export async function loginWithEmail({ mode = "demo", email, password }) {
  const trimmedEmail = String(email || "").trim();
  if (!trimmedEmail.includes("@") || !trimmedEmail.includes(".")) {
    return { ok: false, error: "Please enter a valid email address." };
  }
  if (!password || password.length < 6) {
    return { ok: false, error: "Password must be at least 6 characters." };
  }

  if (mode !== "live") {
    return { ok: false, disabled: true, demoOnly: true, error: AUTH_DISABLED_MESSAGE };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 3500);
  try {
    const res = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: trimmedEmail, password }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      return {
        ok: false,
        disabled: res.status === 501,
        error: data?.detail || AUTH_DISABLED_MESSAGE,
      };
    }
    return {
      ok: true,
      source: "live",
      user: data.user,
    };
  } catch {
    clearTimeout(timer);
    return { ok: false, disabled: true, error: AUTH_DISABLED_MESSAGE };
  }
}

/**
 * Checks breach exposure respecting Demo Mode (local simulation) vs Live API (HIBP + XposedOrNot).
 */
export async function scanDarkWebEmail({
  mode = "demo",
  checkType = "email",
  email = "",
  password = "",
  language = "en",
}) {
  const isPasswordCheck = checkType === "password";
  const trimmedEmail = String(email || "").trim().toLowerCase();
  const rawPassword = String(password || "");
  const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  if (isPasswordCheck) {
    if (!rawPassword) {
      throw new Error("Please enter a password to check.");
    }
  } else if (!emailPattern.test(trimmedEmail)) {
    throw new Error("Please enter a valid email address.");
  }

  // Demo Mode: deterministic simulated result without contacting live FastAPI or external APIs
  if (mode !== "live") {
    await new Promise((resolve) => setTimeout(resolve, 550));
    if (isPasswordCheck) {
      const isWeakSample =
        rawPassword.length < 8 ||
        /^(123456|password|qwerty|admin|letmein|111111)/i.test(rawPassword);
      return {
        email: "",
        checkType: "password",
        pwnedCount: isWeakSample ? 142850 : 0,
        sha1Prefix: "DEMO0",
        riskLevel: isWeakSample ? "High" : "Low",
        breachCount: isWeakSample ? 142850 : 0,
        breaches: isWeakSample
          ? ["Simulated Breach Sample (HaveIBeenPwned Demo Mode)"]
          : [],
        breachDetails: [],
        exposedDataTypes: isWeakSample ? ["Passwords"] : [],
        pastesCount: 0,
        summary: isWeakSample
          ? "Simulated Demo Result: Weak or common passwords typically appear in hundreds of thousands of public leaks. Switch to Live API mode for real HIBP k-Anonymity verification."
          : "Simulated Demo Result: No simulated breach match for this password format. Switch to Live API mode to verify against live HIBP k-Anonymity records.",
        recoverySteps: [
          "Switch to Live API mode to run a real k-Anonymity SHA-1 prefix check.",
          "Use a unique 12+ character passphrase with letters, numbers, and symbols.",
          "Enable two-factor authentication (2FA) on email and banking accounts.",
        ],
        language,
        usedGroq: false,
        aiModel: "demo-simulation",
        isDemoData: true,
        source: "demo",
        analyzedAt: new Date().toISOString(),
      };
    }

    const demoFlagged =
      trimmedEmail.includes("test") ||
      trimmedEmail.includes("demo") ||
      trimmedEmail.includes("leak");
    return {
      email: trimmedEmail,
      checkType: "email",
      pwnedCount: null,
      sha1Prefix: null,
      riskLevel: demoFlagged ? "Medium" : "Low",
      breachCount: demoFlagged ? 2 : 0,
      breaches: demoFlagged
        ? ["Simulated E-Commerce Dataset (Demo)", "Simulated Forum Leak (Demo)"]
        : [],
      breachDetails: [],
      exposedDataTypes: demoFlagged
        ? ["Email addresses", "Usernames"]
        : [],
      pastesCount: 0,
      summary: demoFlagged
        ? "Simulated Demo Result: This demonstration shows how historical breach exposures appear for sample addresses. Switch to Live API mode for real XposedOrNot breach checks."
        : "Simulated Demo Result: Demonstration scan complete — no live database or XposedOrNot API was queried. Switch to Live API mode for real breach checking.",
      recoverySteps: [
        "Switch to Live API mode to check your email against real XposedOrNot records.",
        "Avoid reusing the same password across banking and shopping websites.",
        "Monitor SMS/email alerts for unexpected login or OTP requests.",
      ],
      language,
      usedGroq: false,
      aiModel: "demo-simulation",
      isDemoData: true,
      source: "demo",
      analyzedAt: new Date().toISOString(),
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 25000);

  try {
    const bodyPayload = isPasswordCheck
      ? { check_type: "password", password: rawPassword, language }
      : { check_type: "email", email: trimmedEmail, language };

    const response = await fetch(`${API_BASE_URL}/api/darkweb-check`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(bodyPayload),
      signal: controller.signal,
    });

    clearTimeout(timer);

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(
        data?.detail || `Dark web check failed (HTTP ${response.status})`
      );
    }

    return {
      email: data.email || trimmedEmail,
      checkType: data.checkType || checkType,
      pwnedCount: typeof data.pwnedCount === "number" ? data.pwnedCount : null,
      sha1Prefix: data.sha1Prefix || null,
      riskLevel: data.riskLevel || "Low",
      breachCount: typeof data.breachCount === "number" ? data.breachCount : 0,
      breaches: Array.isArray(data.breaches) ? data.breaches : [],
      breachDetails: Array.isArray(data.breachDetails) ? data.breachDetails : [],
      exposedDataTypes: Array.isArray(data.exposedDataTypes)
        ? data.exposedDataTypes
        : [],
      pastesCount: typeof data.pastesCount === "number" ? data.pastesCount : 0,
      summary: data.summary || "",
      recoverySteps: Array.isArray(data.recoverySteps) ? data.recoverySteps : [],
      language: data.language || language,
      usedGroq: Boolean(data.usedGroq),
      aiModel: data.aiModel || "",
      isDemoData: false,
      source: "live",
      analyzedAt: new Date().toISOString(),
    };
  } catch (err) {
    clearTimeout(timer);
    if (err?.name === "AbortError") {
      throw new Error(
        "Dark web check timed out while contacting the breach service. Please try again."
      );
    }
    throw err;
  }
}

const SPEECH_LOCALE_MAP = {
  en: "en-IN",
  kn: "kn-IN",
  hi: "hi-IN",
  te: "te-IN",
};

export const MAX_TTS_CHUNK_CHARS = 2000;

function _sliceSafeCodePoints(token, maxLen) {
  const parts = [];
  let i = 0;
  while (i < token.length) {
    let end = Math.min(token.length, i + maxLen);
    if (end < token.length) {
      const lastCode = token.charCodeAt(end - 1);
      // Avoid splitting a UTF-16 surrogate pair
      if (lastCode >= 0xd800 && lastCode <= 0xdbff && end > i + 1) {
        end -= 1;
      }
    }
    const piece = token.slice(i, end).trim();
    if (piece) parts.push(piece);
    i = end;
  }
  return parts;
}

/**
 * Splits long readout text into ordered chunks <= maxChars (default 2,000),
 * preferring sentence boundaries (., !, ?, Devanagari ।/॥, newlines), then word boundaries.
 * Never discards remaining text.
 */
export function splitTextForTts(text, maxChars = MAX_TTS_CHUNK_CHARS) {
  const limit = Math.max(1, Math.floor(Number(maxChars) || MAX_TTS_CHUNK_CHARS));
  const normalized = String(text || "")
    .replace(/\r\n?/g, "\n")
    .replace(/[ \t\f\v]+/g, " ")
    .trim();

  if (!normalized) return [];
  if (normalized.length <= limit) return [normalized];

  const sentenceUnits = normalized
    .split(/(?<=[.!?।॥…;])\s+|\n+/)
    .map((part) => part.trim())
    .filter(Boolean);

  const chunks = [];
  let current = "";

  const pushCurrent = () => {
    if (current) {
      chunks.push(current);
      current = "";
    }
  };

  for (const unit of sentenceUnits) {
    if (unit.length <= limit) {
      const candidate = current ? `${current} ${unit}` : unit;
      if (candidate.length <= limit) {
        current = candidate;
      } else {
        pushCurrent();
        current = unit;
      }
      continue;
    }

    // Sentence unit itself exceeds limit -> split at word boundaries
    pushCurrent();
    const words = unit.split(/\s+/).filter(Boolean);
    for (const word of words) {
      if (word.length <= limit) {
        const candidate = current ? `${current} ${word}` : word;
        if (candidate.length <= limit) {
          current = candidate;
        } else {
          pushCurrent();
          current = word;
        }
      } else {
        pushCurrent();
        for (const piece of _sliceSafeCodePoints(word, limit)) {
          chunks.push(piece);
        }
      }
    }
    pushCurrent();
  }

  pushCurrent();
  return chunks;
}

let _activeTtsAudio = null;
let _activeTtsSourceNode = null;
let _activeTtsAnalyser = null;
let _activeTtsRaf = 0;
let _activeTtsTimer = 0;
let _activeAudioCtx = null;
let _activeTtsObjectUrl = null;
let _activeSpeechUtterance = null;
let _activeChunkResolve = null;
let _activeTtsAbortController = null;
let _activeTtsSeq = 0;

const _voiceListeners = new Set();
let _voiceState = { isSpeaking: false, mouthOpen: 0.25 };

function _emitVoiceState(partial) {
  const prevSpeaking = _voiceState.isSpeaking;
  _voiceState = { ..._voiceState, ...partial };
  const speakingChanged = prevSpeaking !== _voiceState.isSpeaking;
  _voiceListeners.forEach((cb) => {
    try {
      cb(_voiceState, speakingChanged);
    } catch {
      // Ignore subscriber errors
    }
  });
}

export function getVoiceState() {
  return _voiceState;
}

export function subscribeVoiceState(listener) {
  if (typeof listener !== "function") return () => {};
  _voiceListeners.add(listener);
  listener(_voiceState, true);
  return () => {
    _voiceListeners.delete(listener);
  };
}

function getUnlockedAudioContext() {
  if (typeof window === "undefined") return null;
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return null;
  if (!_activeAudioCtx) {
    _activeAudioCtx = new Ctx();
  }
  if (_activeAudioCtx.state === "suspended") {
    _activeAudioCtx.resume().catch(() => {});
  }
  return _activeAudioCtx;
}

function _stopLipSyncLoop() {
  if (_activeTtsRaf && typeof cancelAnimationFrame === "function") {
    cancelAnimationFrame(_activeTtsRaf);
  }
  _activeTtsRaf = 0;
  if (_activeTtsTimer) {
    clearTimeout(_activeTtsTimer);
    _activeTtsTimer = 0;
  }
  if (_activeTtsAnalyser) {
    try {
      _activeTtsAnalyser.disconnect();
    } catch {
      // Ignore cleanup errors
    }
    _activeTtsAnalyser = null;
  }
}

function _cleanupCurrentTtsMedia() {
  _stopLipSyncLoop();
  if (_activeTtsAbortController) {
    try {
      _activeTtsAbortController.abort();
    } catch {
      // Ignore abort errors
    }
    _activeTtsAbortController = null;
  }
  _activeSpeechUtterance = null;
  if (_activeTtsSourceNode) {
    try {
      _activeTtsSourceNode.onended = null;
      _activeTtsSourceNode.stop();
      _activeTtsSourceNode.disconnect();
    } catch {
      // Ignore cleanup errors
    }
    _activeTtsSourceNode = null;
  }
  if (_activeTtsAudio) {
    try {
      _activeTtsAudio.onended = null;
      _activeTtsAudio.onerror = null;
      _activeTtsAudio.onplaying = null;
      _activeTtsAudio.pause();
      _activeTtsAudio.src = "";
    } catch {
      // Ignore cleanup errors
    }
    _activeTtsAudio = null;
  }
  if (_activeTtsObjectUrl) {
    URL.revokeObjectURL(_activeTtsObjectUrl);
    _activeTtsObjectUrl = null;
  }
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    try {
      if (window.speechSynthesis.speaking || window.speechSynthesis.pending) {
        window.speechSynthesis.cancel();
      }
    } catch {
      // Ignore speechSynthesis cancel errors
    }
  }
  if (_activeChunkResolve) {
    const resolveFn = _activeChunkResolve;
    _activeChunkResolve = null;
    try {
      resolveFn();
    } catch {
      // Ignore resolver errors
    }
  }
}

/**
 * Stops any in-flight or playing TTS audio chunks and browser speech synthesis.
 */
export function stopWarningAudio() {
  _activeTtsSeq += 1;
  _cleanupCurrentTtsMedia();
  if (_voiceState.isSpeaking || _voiceState.mouthOpen !== 0.25) {
    _emitVoiceState({ isSpeaking: false, mouthOpen: 0.25 });
  }
}

/**
 * Plays voice warnings using sequential <=2,000-char POST /api/tts MP3 chunks
 * (Web Audio + HTMLAudio) with seamless browser speechSynthesis fallback, streaming
 * real-time lip-sync mouthOpen amplitude (0.2 to 1.4) via getVoiceState() / subscribeVoiceState().
 */
export async function speakWarningAudio({
  text,
  language = "en",
  mode = "live",
  onStart,
  onEnd,
}) {
  const chunks = splitTextForTts(text, MAX_TTS_CHUNK_CHARS);
  if (chunks.length === 0) {
    onEnd?.();
    return;
  }

  stopWarningAudio();
  const seq = _activeTtsSeq;
  // Unlock Web Audio synchronously within user click gesture before async fetch
  const audioCtx = getUnlockedAudioContext();
  onStart?.();
  _emitVoiceState({ isSpeaking: true, mouthOpen: 0.35 });

  const finishPlayback = () => {
    _cleanupCurrentTtsMedia();
    if (seq === _activeTtsSeq) {
      _emitVoiceState({ isSpeaking: false, mouthOpen: 0.25 });
      onEnd?.();
    }
  };

  const startFallbackPulseLoop = () => {
    _stopLipSyncLoop();
    if (typeof requestAnimationFrame !== "function") return;
    const t0 = performance.now();
    const tick = (now) => {
      if (seq !== _activeTtsSeq) return;
      const elapsed = (now - t0) / 1000;
      const pulse =
        0.58 +
        0.42 * Math.abs(Math.sin(elapsed * 8.5)) +
        0.2 * Math.sin(elapsed * 14.0);
      const clamped = Math.max(0.2, Math.min(1.4, pulse));
      _emitVoiceState({ isSpeaking: true, mouthOpen: clamped });
      _activeTtsRaf = requestAnimationFrame(tick);
    };
    _activeTtsRaf = requestAnimationFrame(tick);
  };

  const playSpeechSynthesisChunk = (chunkText) =>
    new Promise((resolve) => {
      if (
        seq !== _activeTtsSeq ||
        typeof window === "undefined" ||
        !("speechSynthesis" in window)
      ) {
        resolve();
        return;
      }

      const synth = window.speechSynthesis;
      const needsCancel = synth.speaking || synth.pending;
      if (needsCancel) {
        try {
          synth.cancel();
        } catch {
          // Ignore cancel error
        }
      }

      let settled = false;
      const finishChunk = () => {
        if (settled) return;
        settled = true;
        if (_activeChunkResolve === finishChunk) {
          _activeChunkResolve = null;
        }
        _stopLipSyncLoop();
        _activeSpeechUtterance = null;
        resolve();
      };
      _activeChunkResolve = finishChunk;

      const startUtterance = () => {
        if (seq !== _activeTtsSeq || settled) {
          finishChunk();
          return;
        }
        const targetLocale = SPEECH_LOCALE_MAP[language] || "en-IN";
        const utterance = new SpeechSynthesisUtterance(chunkText);
        _activeSpeechUtterance = utterance;
        utterance.lang = targetLocale;
        const voices = synth.getVoices?.() || [];
        const matchedVoice =
          voices.find((v) => v.lang?.toLowerCase() === targetLocale.toLowerCase()) ||
          voices.find((v) => v.lang?.toLowerCase().startsWith(language.toLowerCase()));
        if (matchedVoice) {
          utterance.voice = matchedVoice;
        }
        utterance.rate = 0.96;

        let pulseLevel = 0.95;
        let lastBoundaryTime = 0;

        utterance.onboundary = () => {
          if (seq !== _activeTtsSeq || settled) return;
          lastBoundaryTime = performance.now();
          pulseLevel = 1.18 + Math.random() * 0.22;
        };

        const tickSpeechPulse = (now) => {
          if (seq !== _activeTtsSeq || settled) return;
          const sinceBoundary = lastBoundaryTime ? now - lastBoundaryTime : 9999;
          if (sinceBoundary < 260) {
            pulseLevel = Math.max(0.25, pulseLevel * 0.88);
          } else {
            const tSec = now / 1000;
            pulseLevel = 0.44 + 0.54 * Math.abs(Math.sin(tSec * 7.8));
          }
          _emitVoiceState({
            isSpeaking: true,
            mouthOpen: Math.max(0.2, Math.min(1.4, pulseLevel)),
          });
          _activeTtsRaf = requestAnimationFrame(tickSpeechPulse);
        };

        utterance.onstart = () => {
          if (seq !== _activeTtsSeq || settled) return;
          _stopLipSyncLoop();
          lastBoundaryTime = performance.now();
          pulseLevel = 1.2;
          if (typeof requestAnimationFrame === "function") {
            _activeTtsRaf = requestAnimationFrame(tickSpeechPulse);
          }
        };

        utterance.onend = finishChunk;
        utterance.onerror = finishChunk;

        if (typeof requestAnimationFrame === "function") {
          _stopLipSyncLoop();
          _activeTtsRaf = requestAnimationFrame(tickSpeechPulse);
        }

        try {
          if (synth.paused) synth.resume();
        } catch {
          // Ignore resume errors
        }
        try {
          synth.speak(utterance);
        } catch {
          finishChunk();
          return;
        }

        const safetyMs = Math.max(10000, chunkText.length * 160);
        _activeTtsTimer = setTimeout(finishChunk, safetyMs);
      };

      if (needsCancel) {
        _activeTtsTimer = setTimeout(startUtterance, 45);
      } else {
        startUtterance();
      }
    });

  const playAudioBufferChunk = async (arrayBuffer, chunkText) => {
    if (seq !== _activeTtsSeq) return;

    // 1. Primary playback via unlocked Web Audio API + AnalyserNode tap
    if (audioCtx) {
      try {
        if (audioCtx.state === "suspended") {
          await Promise.race([
            audioCtx.resume().catch(() => {}),
            new Promise((resolve) => setTimeout(resolve, 400)),
          ]);
        }
        if (seq !== _activeTtsSeq) return;
        if (audioCtx.state === "running") {
          const decodedBuffer = await audioCtx.decodeAudioData(arrayBuffer.slice(0));
          if (seq !== _activeTtsSeq) return;

          await new Promise((resolve) => {
            if (seq !== _activeTtsSeq) {
              resolve();
              return;
            }
            const sourceNode = audioCtx.createBufferSource();
            sourceNode.buffer = decodedBuffer;
            sourceNode.connect(audioCtx.destination);

            let analyser = null;
            try {
              analyser = audioCtx.createAnalyser();
              analyser.fftSize = 256;
              analyser.smoothingTimeConstant = 0.35;
              sourceNode.connect(analyser);
            } catch {
              analyser = null;
            }

            _activeTtsSourceNode = sourceNode;
            _activeTtsAnalyser = analyser;

            let done = false;
            const settle = () => {
              if (done) return;
              done = true;
              if (_activeChunkResolve === settle) {
                _activeChunkResolve = null;
              }
              _stopLipSyncLoop();
              if (_activeTtsSourceNode === sourceNode) {
                try {
                  sourceNode.disconnect();
                } catch {}
                _activeTtsSourceNode = null;
              }
              resolve();
            };
            _activeChunkResolve = settle;

            const safetyMs = Math.max(
              2000,
              Math.ceil((decodedBuffer.duration || 6) * 1000) + 1200
            );
            _activeTtsTimer = setTimeout(settle, safetyMs);
            sourceNode.onended = settle;
            sourceNode.start(0);

            if (analyser && typeof requestAnimationFrame === "function") {
              const sampleBuf = new Uint8Array(analyser.fftSize);
              const updateAnalyserMouth = () => {
                if (seq !== _activeTtsSeq || _activeTtsAnalyser !== analyser || done) {
                  return;
                }
                analyser.getByteTimeDomainData(sampleBuf);
                let sumSq = 0;
                for (let i = 0; i < sampleBuf.length; i += 1) {
                  const norm = (sampleBuf[i] - 128) / 128;
                  sumSq += norm * norm;
                }
                const rms = Math.sqrt(sumSq / sampleBuf.length);
                const mouthOpen = Math.max(0.2, Math.min(1.4, 0.2 + rms * 7.2));
                _emitVoiceState({ isSpeaking: true, mouthOpen });
                _activeTtsRaf = requestAnimationFrame(updateAnalyserMouth);
              };
              _activeTtsRaf = requestAnimationFrame(updateAnalyserMouth);
            } else {
              startFallbackPulseLoop();
            }
          });
          return;
        }
      } catch {
        _stopLipSyncLoop();
        // Fall through to HTMLAudioElement playback
      }
    }

    if (seq !== _activeTtsSeq) return;

    // 2. HTMLAudioElement MP3 fallback with cleanup & speechSynthesis backup
    const mp3Blob = new Blob([arrayBuffer], { type: "audio/mpeg" });
    const objectUrl = URL.createObjectURL(mp3Blob);
    const audio = new Audio(objectUrl);
    _activeTtsObjectUrl = objectUrl;
    _activeTtsAudio = audio;

    const htmlPlayed = await new Promise((resolve) => {
      let settled = false;
      const cleanupHtmlAudio = (succeeded) => {
        if (settled) return;
        settled = true;
        if (_activeChunkResolve === forceCancelAudio) {
          _activeChunkResolve = null;
        }
        _stopLipSyncLoop();
        if (_activeTtsAudio === audio) {
          audio.onended = null;
          audio.onerror = null;
          audio.onplaying = null;
          _activeTtsAudio = null;
        }
        if (_activeTtsObjectUrl === objectUrl) {
          URL.revokeObjectURL(objectUrl);
          _activeTtsObjectUrl = null;
        }
        resolve(succeeded);
      };
      const forceCancelAudio = () => cleanupHtmlAudio(true);
      _activeChunkResolve = forceCancelAudio;

      audio.onplaying = () => {
        if (seq === _activeTtsSeq && !settled) {
          startFallbackPulseLoop();
        }
      };
      audio.onended = () => cleanupHtmlAudio(true);
      audio.onerror = () => cleanupHtmlAudio(false);

      try {
        const playPromise = audio.play();
        if (playPromise && typeof playPromise.catch === "function") {
          playPromise.catch(() => cleanupHtmlAudio(false));
        }
      } catch {
        cleanupHtmlAudio(false);
      }
    });

    if (!htmlPlayed && seq === _activeTtsSeq) {
      await playSpeechSynthesisChunk(chunkText);
    }
  };

  let fallbackToBrowserSpeech = mode === "demo";

  for (let i = 0; i < chunks.length; i += 1) {
    if (seq !== _activeTtsSeq) return;
    const chunkText = chunks[i];

    if (fallbackToBrowserSpeech) {
      await playSpeechSynthesisChunk(chunkText);
      continue;
    }

    const controller = new AbortController();
    _activeTtsAbortController = controller;
    const fetchTimer = setTimeout(() => controller.abort(), 15000);

    try {
      const response = await fetch(`${API_BASE_URL}/api/tts`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          text: chunkText,
          language,
        }),
        signal: controller.signal,
      });
      clearTimeout(fetchTimer);
      if (_activeTtsAbortController === controller) {
        _activeTtsAbortController = null;
      }

      if (!response.ok) {
        throw new Error(`TTS HTTP ${response.status}`);
      }

      const arrayBuffer = await response.arrayBuffer();
      if (seq !== _activeTtsSeq) return;

      await playAudioBufferChunk(arrayBuffer, chunkText);
    } catch {
      clearTimeout(fetchTimer);
      if (_activeTtsAbortController === controller) {
        _activeTtsAbortController = null;
      }
      if (seq !== _activeTtsSeq) return;

      fallbackToBrowserSpeech = true;
      await playSpeechSynthesisChunk(chunkText);
    }
  }

  if (seq === _activeTtsSeq) {
    finishPlayback();
  }
}

/**
 * Multi-turn KavachAI chatbot helper calling POST /api/chat (with Demo/offline fallback).
 */
export async function sendChatMessage({
  message,
  history = [],
  language = "en",
  mode = "live",
}) {
  const cleaned = String(message || "").trim();
  if (!cleaned) {
    throw new Error("Please enter a question or paste a message.");
  }

  const buildLocalReply = () => {
    const lower = cleaned.toLowerCase();
    if (lower.includes("cbi") || lower.includes("digital arrest") || lower.includes("skype") || lower.includes("video call")) {
      return {
        reply:
          "This sounds like a Digital Arrest scam. Real Police, CBI, ED, or RBI never interrogate people on video calls or ask for money; hang up immediately and call 1930.",
        detectedRiskLevel: "HIGH_RISK",
      };
    }
    if (lower.includes(".apk")) {
      return {
        reply:
          "Never install .apk files shared via WhatsApp or SMS—they can steal bank OTPs. Use only official Play Store apps and report fraud on 1930.",
        detectedRiskLevel: "HIGH_RISK",
      };
    }
    return {
      reply:
        "Never share OTPs, UPI PINs, or click unverified links. Verify requests in official bank/utility apps, and call 1930 immediately if you suspect cyber fraud.",
      detectedRiskLevel: null,
    };
  };

  if (mode !== "live") {
    await new Promise((r) => setTimeout(r, 400));
    const local = buildLocalReply();
    return {
      ...local,
      language,
      usedGroq: false,
      source: "demo",
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 22000);
  try {
    const response = await fetch(`${API_BASE_URL}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        message: cleaned,
        history: history.slice(-8).map((m) => ({
          role: m.role,
          content: m.content,
        })),
        language,
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (!response.ok) {
      throw new Error(`Chat HTTP ${response.status}`);
    }
    const data = await response.json();
    return {
      reply: data.reply || buildLocalReply().reply,
      language: data.language || language,
      usedGroq: Boolean(data.usedGroq),
      aiModel: data.aiModel || "",
      detectedRiskLevel: data.detectedRiskLevel || null,
      source: "live",
    };
  } catch {
    clearTimeout(timer);
    const local = buildLocalReply();
    return {
      ...local,
      language,
      usedGroq: false,
      source: "fallback",
    };
  }
}

export const TRUSTED_CONTACT_STORAGE_KEY = "kavach_trusted_contact";
export const TRUSTED_FAMILY_STORAGE_KEY = "kavach_trusted_family";

export function normalizePhoneForWhatsApp(raw) {
  const digits = String(raw || "").replace(/\D/g, "");
  if (digits.length === 10) {
    return `91${digits}`;
  }
  if (digits.length === 11 && digits.startsWith("0")) {
    return `91${digits.slice(1)}`;
  }
  if (digits.length >= 11 && digits.length <= 15) {
    return digits;
  }
  return "";
}

export function formatDisplayPhone(waDigits) {
  if (!waDigits) return "";
  if (waDigits.length === 12 && waDigits.startsWith("91")) {
    return `+91 ${waDigits.slice(2)}`;
  }
  return `+${waDigits}`;
}

export function getSavedTrustedFamily() {
  if (typeof window === "undefined") {
    return { name: "", phone: "" };
  }
  try {
    const rawJson = window.localStorage.getItem(TRUSTED_FAMILY_STORAGE_KEY);
    if (rawJson) {
      const parsed = JSON.parse(rawJson);
      const normalized = normalizePhoneForWhatsApp(parsed?.phone);
      if (normalized) {
        return {
          name: String(parsed?.name || "").trim(),
          phone: normalized,
        };
      }
    }
    const legacy = window.localStorage.getItem(TRUSTED_CONTACT_STORAGE_KEY);
    if (legacy) {
      const normalized = normalizePhoneForWhatsApp(legacy);
      if (normalized) {
        return { name: "", phone: normalized };
      }
    }
  } catch {
    // Ignore storage access restrictions
  }
  return { name: "", phone: "" };
}

export function saveTrustedFamily({ name = "", phone = "" }) {
  const normalized = normalizePhoneForWhatsApp(phone);
  if (!normalized) {
    return null;
  }
  const cleanName = String(name || "").trim();
  const payload = { name: cleanName, phone: normalized };
  if (typeof window !== "undefined") {
    try {
      window.localStorage.setItem(
        TRUSTED_FAMILY_STORAGE_KEY,
        JSON.stringify(payload)
      );
      window.localStorage.setItem(TRUSTED_CONTACT_STORAGE_KEY, normalized);
      window.dispatchEvent(new CustomEvent("kavach:trusted-family-updated"));
    } catch {
      // Ignore storage access restrictions
    }
  }
  return payload;
}

export function clearTrustedFamily() {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(TRUSTED_FAMILY_STORAGE_KEY);
    window.localStorage.removeItem(TRUSTED_CONTACT_STORAGE_KEY);
    window.dispatchEvent(new CustomEvent("kavach:trusted-family-updated"));
  } catch {
    // Ignore storage access restrictions
  }
}

/**
 * Triggers POST /api/sos-alert and returns { status: "sent" | "fallback", message_sid, wa_url, detail }.
 */
export async function sendSosAlert({
  familyPhone,
  userName = "Your Family Member",
  scamType = "Suspected Cyber Scam",
  language = "en",
  mode = "live",
}) {
  const cleanDigits = normalizePhoneForWhatsApp(familyPhone);
  const safeUser = String(userName || "").trim() || "Your Family Member";
  const safeScam = String(scamType || "").trim() || "Suspected Cyber Scam";
  const fallbackMessage = `EMERGENCY SOS (KavachAI): ${safeUser} may currently be facing a ${safeScam} / Digital Arrest scam. Please call them immediately and tell them NOT to transfer any money or share OTPs. Call 1930 or cybercrime.gov.in.`;
  const fallbackWaUrl = cleanDigits
    ? `https://wa.me/${cleanDigits}?text=${encodeURIComponent(fallbackMessage)}`
    : `https://wa.me/?text=${encodeURIComponent(fallbackMessage)}`;

  if (!cleanDigits) {
    return {
      status: "fallback",
      message_sid: "",
      wa_url: fallbackWaUrl,
      detail: "Please save a valid 10-digit WhatsApp number first.",
    };
  }

  if (mode !== "live") {
    return {
      status: "fallback",
      message_sid: "",
      wa_url: fallbackWaUrl,
      detail: "Demo mode: opening pre-filled WhatsApp emergency alert.",
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(`${API_BASE_URL}/api/sos-alert`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        family_phone: cleanDigits,
        user_name: safeUser,
        scam_type: safeScam,
        language,
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);

    if (!response.ok) {
      throw new Error(`SOS HTTP ${response.status}`);
    }
    const data = await response.json();
    return {
      status: data.status === "sent" ? "sent" : "fallback",
      message_sid: data.message_sid || "",
      wa_url: data.wa_url || fallbackWaUrl,
      detail:
        data.detail ||
        (data.status === "sent"
          ? "Emergency WhatsApp SOS alert sent."
          : "Opening WhatsApp fallback link."),
    };
  } catch {
    clearTimeout(timer);
    return {
      status: "fallback",
      message_sid: "",
      wa_url: fallbackWaUrl,
      detail: "Twilio backend unreachable; opening WhatsApp fallback link.",
    };
  }
}

/**
 * Translates dynamic text (scan explanation, pasted message, or community post)
 * via POST /api/translate powered by Groq AI.
 */
export async function translateTextWithBackend({
  text,
  targetLanguage = "en",
  mode = "live",
}) {
  const cleaned = String(text || "").trim();
  if (!cleaned) {
    return {
      translatedText: "",
      targetLanguage,
      usedGroq: false,
    };
  }

  if (mode !== "live") {
    return {
      translatedText: cleaned,
      targetLanguage,
      usedGroq: false,
    };
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 18000);
  try {
    const response = await fetch(`${API_BASE_URL}/api/translate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        text: cleaned,
        target_language: targetLanguage,
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (!response.ok) {
      throw new Error(`Translate HTTP ${response.status}`);
    }
    const data = await response.json();
    return {
      translatedText: data.translatedText || cleaned,
      targetLanguage: data.targetLanguage || targetLanguage,
      usedGroq: Boolean(data.usedGroq),
      aiModel: data.aiModel || "",
    };
  } catch {
    clearTimeout(timer);
    return {
      translatedText: cleaned,
      targetLanguage,
      usedGroq: false,
    };
  }
}
