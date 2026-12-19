"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  ShieldCheck,
  FileText,
  Image as ImageIcon,
  Mic,
  Smartphone,
  ClipboardPaste,
  Upload,
  Trash2,
  Sparkles,
  AlertCircle,
  Square,
  PhoneCall,
  Mail,
  Lock,
  ShieldAlert,
  Siren,
  Bug,
  PhoneOff,
  CreditCard,
  KeyRound,
  Eye,
  EyeOff,
  X,
} from "lucide-react";
import CyberScrollExperience from "@/components/CyberScrollExperience";
import AppLoader from "@/components/AppLoader";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import ScanResultCard from "@/components/scanner/ScanResultCard";
import DarkWebResultCard from "@/components/scanner/DarkWebResultCard";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import {
  analyzeSubmission,
  scanDarkWebEmail,
  stopWarningAudio,
  validateUploadFile,
} from "@/lib/api";
import { SAMPLE_SCAM_INPUTS } from "@/data/mockData";

const EMERGENCY_CATEGORY_TABS = [
  "cybercrime_attack",
  "spam_call",
  "bank_otp",
];

export default function HomeScannerPage() {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();

  const scannerRef = useRef(null);

  const [activeTab, setActiveTab] = useState("text"); // text | screenshot | audio | apk | darkweb | digital_arrest | cybercrime_attack | spam_call | bank_otp
  const [textInput, setTextInput] = useState("");
  const [apkInput, setApkInput] = useState("");
  const [darkwebMode, setDarkwebMode] = useState("email"); // email | password
  const [darkwebEmail, setDarkwebEmail] = useState("");
  const [darkwebPassword, setDarkwebPassword] = useState("");
  const [showDarkwebPassword, setShowDarkwebPassword] = useState(false);
  const [categoryInputs, setCategoryInputs] = useState({
    cybercrime_attack: "",
    spam_call: "",
    bank_otp: "",
  });
  const [spamPhone, setSpamPhone] = useState("");
  const [bankSenderHeader, setBankSenderHeader] = useState("");

  // Screenshot upload state
  const [screenshotFile, setScreenshotFile] = useState(null);
  const [screenshotPreview, setScreenshotPreview] = useState(null);
  const [isDraggingImage, setIsDraggingImage] = useState(false);

  // Audio upload / real microphone MediaRecorder state
  const [audioFile, setAudioFile] = useState(null);
  const [audioUrl, setAudioUrl] = useState(null);
  const [isRequestingMic, setIsRequestingMic] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const [recordedReady, setRecordedReady] = useState(false);

  // APK optional file state
  const [apkFile, setApkFile] = useState(null);

  // Submission, file processing & validation state (concurrent-safe)
  const [errorMsg, setErrorMsg] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isProcessingFile, setIsProcessingFile] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [darkwebResult, setDarkwebResult] = useState(null);

  const scanCountRef = useRef(0);
  const scanSeqRef = useRef(0);
  const fileCountRef = useRef(0);
  const fileTimersRef = useRef([]);
  const lastScanPayloadRef = useRef(null);
  const lastDarkwebPayloadRef = useRef(null);
  const lastLangSyncKeyRef = useRef("");

  const imageInputRef = useRef(null);
  const audioInputRef = useRef(null);
  const apkInputRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioChunksRef = useRef([]);
  const recordingCancelledRef = useRef(false);

  const stopMicStream = () => {
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => {
        try {
          track.stop();
        } catch {}
      });
      mediaStreamRef.current = null;
    }
  };

  useEffect(() => {
    const timers = fileTimersRef.current;
    return () => {
      timers.forEach(clearTimeout);
      recordingCancelledRef.current = true;
      if (
        mediaRecorderRef.current &&
        mediaRecorderRef.current.state !== "inactive"
      ) {
        try {
          mediaRecorderRef.current.stop();
        } catch {}
      }
      stopMicStream();
    };
  }, []);

  useEffect(() => {
    return () => {
      if (screenshotPreview) URL.revokeObjectURL(screenshotPreview);
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [screenshotPreview, audioUrl]);

  useEffect(() => {
    if (!isRecording) return;
    const interval = setInterval(() => {
      setRecordSeconds((prev) => prev + 1);
    }, 1000);
    return () => clearInterval(interval);
  }, [isRecording]);

  useEffect(() => {
    stopWarningAudio();
  }, [lang]);

  useEffect(() => {
    if (activeTab === "darkweb") {
      if (
        !darkwebResult ||
        !darkwebResult.language ||
        darkwebResult.language === lang ||
        !lastDarkwebPayloadRef.current
      ) {
        return;
      }
      const syncKey = `dw:${darkwebResult.analyzedAt}:${lang}`;
      if (lastLangSyncKeyRef.current === syncKey) return;
      lastLangSyncKeyRef.current = syncKey;

      const seq = ++scanSeqRef.current;
      scanCountRef.current += 1;
      setIsAnalyzing(true);
      scanDarkWebEmail({
        ...lastDarkwebPayloadRef.current,
        mode,
        language: lang,
      })
        .then((response) => {
          if (seq === scanSeqRef.current) {
            setDarkwebResult(response);
          }
        })
        .catch(() => {})
        .finally(() => {
          scanCountRef.current = Math.max(0, scanCountRef.current - 1);
          if (scanCountRef.current === 0) {
            setIsAnalyzing(false);
          }
        });
      return;
    }

    if (
      !scanResult ||
      !scanResult.language ||
      scanResult.language === lang ||
      !lastScanPayloadRef.current
    ) {
      return;
    }
    const syncKey = `scan:${scanResult.analyzedAt}:${lang}`;
    if (lastLangSyncKeyRef.current === syncKey) return;
    lastLangSyncKeyRef.current = syncKey;

    const seq = ++scanSeqRef.current;
    scanCountRef.current += 1;
    setIsAnalyzing(true);
    analyzeSubmission({
      ...lastScanPayloadRef.current,
      mode,
      language: lang,
    })
      .then((response) => {
        if (seq === scanSeqRef.current) {
          setScanResult(response);
        }
      })
      .catch(() => {})
      .finally(() => {
        scanCountRef.current = Math.max(0, scanCountRef.current - 1);
        if (scanCountRef.current === 0) {
          setIsAnalyzing(false);
        }
      });
  }, [lang, mode, activeTab, scanResult, darkwebResult]);

  const scrollToScanner = () => {
    if (!scannerRef.current) return;
    const targetY =
      scannerRef.current.getBoundingClientRect().top + window.scrollY - 78;
    window.scrollTo({ top: targetY, behavior: "smooth" });
  };

  const tabs = [
    { id: "text", label: t.scanner.tabs.text, Icon: FileText },
    { id: "screenshot", label: t.scanner.tabs.screenshot, Icon: ImageIcon },
    { id: "audio", label: t.scanner.tabs.audio, Icon: Mic },
    { id: "apk", label: t.scanner.tabs.apk, Icon: Smartphone },
    { id: "darkweb", label: t.scanner.tabs.darkweb, Icon: ShieldAlert },
    {
      id: "cybercrime_attack",
      label: t.scanner.tabs.cybercrime_attack || "CYBERCRIME ATTACK",
      Icon: Bug,
    },
    {
      id: "spam_call",
      label: t.scanner.tabs.spam_call || "SPAM / FRAUD CALL",
      Icon: PhoneOff,
    },
    {
      id: "bank_otp",
      label: t.scanner.tabs.bank_otp || "BANK ALERT / FAKE OTP",
      Icon: CreditCard,
    },
  ];

  const handleTabChange = (id) => {
    setActiveTab(id);
    setErrorMsg("");
  };

  const handlePasteClipboard = async () => {
    setErrorMsg("");
    try {
      if (!navigator.clipboard || !navigator.clipboard.readText) {
        setErrorMsg(t.scanner.clipboardEmpty);
        return;
      }
      const clipText = await navigator.clipboard.readText();
      if (!clipText.trim()) {
        setErrorMsg(t.scanner.clipboardEmpty);
        return;
      }
      if (EMERGENCY_CATEGORY_TABS.includes(activeTab)) {
        setCategoryInputs((prev) => ({ ...prev, [activeTab]: clipText }));
      } else {
        setTextInput(clipText);
      }
    } catch {
      setErrorMsg(t.scanner.clipboardEmpty);
    }
  };

  const runWithFileProcessing = (applyFn) => {
    fileCountRef.current += 1;
    setIsProcessingFile(true);
    const id = setTimeout(() => {
      applyFn();
      fileCountRef.current = Math.max(0, fileCountRef.current - 1);
      if (fileCountRef.current === 0) {
        setIsProcessingFile(false);
      }
    }, 320);
    fileTimersRef.current.push(id);
  };

  const handleScreenshotSelect = (file) => {
    setErrorMsg("");
    const check = validateUploadFile(file, "screenshot");
    if (!check.valid) {
      setErrorMsg(check.error);
      return;
    }
    runWithFileProcessing(() => {
      if (screenshotPreview) URL.revokeObjectURL(screenshotPreview);
      setScreenshotFile(file);
      setScreenshotPreview(URL.createObjectURL(file));
    });
  };

  const clearScreenshot = () => {
    if (screenshotPreview) URL.revokeObjectURL(screenshotPreview);
    setScreenshotFile(null);
    setScreenshotPreview(null);
    if (imageInputRef.current) imageInputRef.current.value = "";
  };

  const handleAudioSelect = (file) => {
    setErrorMsg("");
    const check = validateUploadFile(file, "audio");
    if (!check.valid) {
      setErrorMsg(check.error);
      return;
    }
    runWithFileProcessing(() => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
      setAudioFile(file);
      setAudioUrl(URL.createObjectURL(file));
      setRecordedReady(false);
      setIsRecording(false);
    });
  };

  const clearAudio = () => {
    recordingCancelledRef.current = true;
    if (
      mediaRecorderRef.current &&
      mediaRecorderRef.current.state !== "inactive"
    ) {
      try {
        mediaRecorderRef.current.stop();
      } catch {}
    }
    stopMicStream();
    setIsRecording(false);
    setIsRequestingMic(false);
    audioChunksRef.current = [];
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    setAudioFile(null);
    setAudioUrl(null);
    setRecordedReady(false);
    setRecordSeconds(0);
    if (audioInputRef.current) audioInputRef.current.value = "";
  };

  const pickRecordingMimeOption = () => {
    if (typeof MediaRecorder === "undefined") return null;
    const candidates = [
      { mimeType: "audio/webm;codecs=opus", baseMime: "audio/webm", ext: "webm" },
      { mimeType: "audio/webm", baseMime: "audio/webm", ext: "webm" },
      { mimeType: "audio/ogg;codecs=opus", baseMime: "audio/ogg", ext: "ogg" },
      { mimeType: "audio/ogg", baseMime: "audio/ogg", ext: "ogg" },
      { mimeType: "audio/mp4", baseMime: "audio/mp4", ext: "m4a" },
    ];
    if (typeof MediaRecorder.isTypeSupported !== "function") {
      return candidates[1];
    }
    return candidates.find((c) => MediaRecorder.isTypeSupported(c.mimeType)) || null;
  };

  const handleCancelRecording = () => {
    setErrorMsg("");
    clearAudio();
  };

  const handleToggleRecording = async () => {
    setErrorMsg("");
    if (isRequestingMic) return;

    if (isRecording) {
      recordingCancelledRef.current = false;
      if (
        mediaRecorderRef.current &&
        mediaRecorderRef.current.state !== "inactive"
      ) {
        try {
          mediaRecorderRef.current.stop();
        } catch {
          stopMicStream();
          setIsRecording(false);
          setErrorMsg("Could not finalize microphone recording cleanly. Please try again.");
        }
      } else {
        stopMicStream();
        setIsRecording(false);
      }
      return;
    }

    if (
      typeof window === "undefined" ||
      !navigator?.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === "undefined"
    ) {
      setErrorMsg(
        "Live microphone recording is not supported in this browser. Please upload an MP3, WAV, M4A, OGG, or WebM audio file instead."
      );
      return;
    }

    clearAudio();
    setIsRequestingMic(true);
    recordingCancelledRef.current = false;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaStreamRef.current = stream;

      const selectedFormat = pickRecordingMimeOption();
      const recorder = selectedFormat
        ? new MediaRecorder(stream, { mimeType: selectedFormat.mimeType })
        : new MediaRecorder(stream);

      mediaRecorderRef.current = recorder;
      audioChunksRef.current = [];

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      recorder.onerror = () => {
        recordingCancelledRef.current = true;
        stopMicStream();
        mediaRecorderRef.current = null;
        setIsRecording(false);
        setRecordedReady(false);
        setErrorMsg(
          "An error occurred while recording microphone audio. Please try again or upload a file."
        );
      };

      recorder.onstop = () => {
        stopMicStream();
        mediaRecorderRef.current = null;
        setIsRecording(false);

        const chunks = audioChunksRef.current;
        audioChunksRef.current = [];

        if (recordingCancelledRef.current) {
          setRecordedReady(false);
          setRecordSeconds(0);
          return;
        }

        const rawRecorderMime =
          selectedFormat?.baseMime ||
          (recorder.mimeType || "audio/webm").split(";")[0].trim().toLowerCase();
        const ext =
          selectedFormat?.ext ||
          (rawRecorderMime.includes("ogg")
            ? "ogg"
            : rawRecorderMime.includes("mp4") || rawRecorderMime.includes("m4a")
            ? "m4a"
            : rawRecorderMime.includes("wav")
            ? "wav"
            : "webm");

        const blob = new Blob(chunks, { type: rawRecorderMime });
        if (!chunks.length || blob.size <= 0) {
          setRecordedReady(false);
          setErrorMsg(
            "No audio was captured from your microphone. Please check your mic and try again."
          );
          return;
        }

        const recordedFile = new File(
          [blob],
          `mic-recording-${Date.now()}.${ext}`,
          { type: rawRecorderMime }
        );
        const check = validateUploadFile(recordedFile, "audio");
        if (!check.valid) {
          setRecordedReady(false);
          setErrorMsg(check.error);
          return;
        }

        setAudioFile(recordedFile);
        setAudioUrl(URL.createObjectURL(recordedFile));
        setRecordedReady(true);
      };

      recorder.start(500);
      setIsRecording(true);
    } catch (err) {
      stopMicStream();
      setIsRecording(false);
      setRecordedReady(false);
      const errName = err?.name || "";
      if (errName === "NotAllowedError" || errName === "PermissionDeniedError") {
        setErrorMsg(
          "Microphone permission was denied. Allow mic access in your browser settings or upload an audio file."
        );
      } else if (errName === "NotFoundError" || errName === "DevicesNotFoundError") {
        setErrorMsg("No microphone device was detected. Please connect a mic or upload an audio file.");
      } else if (errName === "NotReadableError" || errName === "TrackStartError") {
        setErrorMsg("Microphone is currently busy in another application.");
      } else {
        setErrorMsg(
          "Unable to start microphone recording. Please check mic permissions or upload an audio file."
        );
      }
    } finally {
      setIsRequestingMic(false);
    }
  };

  const handleApkFileSelect = (file) => {
    setErrorMsg("");
    const check = validateUploadFile(file, "apk");
    if (!check.valid) {
      setErrorMsg(check.error);
      return;
    }
    runWithFileProcessing(() => {
      setApkFile(file);
      if (!apkInput.trim()) {
        setApkInput(file.name);
      }
    });
  };

  const clearApkFile = () => {
    setApkFile(null);
    if (apkInputRef.current) apkInputRef.current.value = "";
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setErrorMsg("");

    if (activeTab === "text" && !textInput.trim()) {
      setErrorMsg(t.scanner.validationRequired);
      return;
    }
    if (activeTab === "screenshot" && !screenshotFile) {
      setErrorMsg(t.scanner.validationRequired);
      return;
    }
    if (activeTab === "audio" && isRecording) {
      setErrorMsg("Please stop or cancel your microphone recording before analyzing.");
      return;
    }
    if (activeTab === "audio" && !audioFile) {
      setErrorMsg(t.scanner.validationRequired);
      return;
    }
    if (activeTab === "apk" && !apkInput.trim() && !apkFile) {
      setErrorMsg(t.scanner.validationRequired);
      return;
    }
    if (
      activeTab === "spam_call" &&
      !spamPhone.trim() &&
      !categoryInputs.spam_call.trim()
    ) {
      setErrorMsg(
        t.scanner.emergencyInputs?.spamValidationRequired ||
          t.scanner.validationRequired
      );
      return;
    }
    if (
      EMERGENCY_CATEGORY_TABS.includes(activeTab) &&
      activeTab !== "spam_call" &&
      !categoryInputs[activeTab]?.trim()
    ) {
      setErrorMsg(t.scanner.validationRequired);
      return;
    }
    if (activeTab === "darkweb") {
      if (darkwebMode === "password") {
        if (!darkwebPassword) {
          setErrorMsg(
            t.scanner.invalidPassword || "Please enter a password to check."
          );
          return;
        }
      } else {
        const cleanedEmail = darkwebEmail.trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cleanedEmail)) {
          setErrorMsg(t.scanner.invalidEmail);
          return;
        }
      }
    }

    const seq = ++scanSeqRef.current;
    scanCountRef.current += 1;
    setIsAnalyzing(true);

    if (activeTab === "darkweb") {
      const dwPayload =
        darkwebMode === "password"
          ? { checkType: "password", password: darkwebPassword }
          : { checkType: "email", email: darkwebEmail.trim() };
      lastDarkwebPayloadRef.current = dwPayload;
      try {
        const response = await scanDarkWebEmail({
          ...dwPayload,
          mode,
          language: lang,
        });
        if (seq === scanSeqRef.current) {
          setDarkwebResult(response);
        }
      } catch (err) {
        if (seq === scanSeqRef.current) {
          setErrorMsg(
            err?.message ||
              "Unable to reach /api/darkweb-check. Make sure the FastAPI server is running."
          );
        }
      } finally {
        scanCountRef.current = Math.max(0, scanCountRef.current - 1);
        if (scanCountRef.current === 0) {
          setIsAnalyzing(false);
        }
      }
      return;
    }

    const activeFile =
      activeTab === "screenshot"
        ? screenshotFile
        : activeTab === "audio"
        ? audioFile
        : activeTab === "apk"
        ? apkFile
        : null;

    const resolvedTextInput =
      activeTab === "spam_call"
        ? [
            spamPhone.trim()
              ? `Caller Phone Number: ${spamPhone.trim()}`
              : "",
            categoryInputs.spam_call.trim(),
          ]
            .filter(Boolean)
            .join("\n")
        : EMERGENCY_CATEGORY_TABS.includes(activeTab)
        ? categoryInputs[activeTab] || ""
        : textInput;

    const submissionPayload = {
      tab: activeTab,
      textInput: resolvedTextInput,
      phoneNumber: activeTab === "spam_call" ? spamPhone.trim() : "",
      senderHeader: activeTab === "bank_otp" ? bankSenderHeader.trim() : "",
      apkInput,
      file: activeFile,
    };
    lastScanPayloadRef.current = submissionPayload;

    try {
      const response = await analyzeSubmission({
        ...submissionPayload,
        mode,
        language: lang,
      });

      if (seq === scanSeqRef.current) {
        setScanResult(response);
      }
    } catch (err) {
      if (seq === scanSeqRef.current) {
        setErrorMsg(
          err?.message || "Analysis request failed. Please check your input."
        );
      }
    } finally {
      scanCountRef.current = Math.max(0, scanCountRef.current - 1);
      if (scanCountRef.current === 0) {
        setIsAnalyzing(false);
      }
    }
  };

  const handleResetAll = () => {
    lastScanPayloadRef.current = null;
    lastDarkwebPayloadRef.current = null;
    lastLangSyncKeyRef.current = "";
    setScanResult(null);
    setDarkwebResult(null);
    setErrorMsg("");
  };

  return (
    <div className="relative">
      {/* Scroll-Driven Particle & Briefing Experience */}
      <CyberScrollExperience
        brand={t.brand.name}
        tagline={t.hero.title}
        onDemo={scrollToScanner}
        onStart={scrollToScanner}
      />

      {/* Interactive Scam Scanner Workspace */}
      <section
        id="scanner-workspace"
        ref={scannerRef}
        className="relative z-10 mx-auto max-w-6xl px-4 py-14 sm:px-6 sm:py-20 space-y-8"
      >
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div className="space-y-2 max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-300 bg-emerald-50 px-3.5 py-1 text-[11px] font-semibold uppercase tracking-[0.2em] text-emerald-800 dark:border-emerald-400/40 dark:bg-emerald-500/10 dark:text-[#35f2a0]">
              <Sparkles className="h-3.5 w-3.5" />
              <span>{t.hero.badge}</span>
            </span>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
              {t.hero.title}
            </h2>
            <p className="text-sm sm:text-base text-slate-700 dark:text-slate-300 leading-relaxed">
              {t.hero.subtitle}
            </p>
          </div>

          <a
            href="tel:1930"
            className="inline-flex items-center gap-2 self-start rounded-full border border-red-300 bg-red-50 px-4 py-2 text-xs font-semibold uppercase tracking-wider text-red-800 hover:bg-red-100 dark:border-red-400/50 dark:bg-red-600/20 dark:text-red-200 dark:hover:bg-red-600/35 transition-all duration-300"
          >
            <PhoneCall className="h-4 w-4" />
            <span>{t.hero.helplineNote}</span>
          </a>
        </div>

        {/* 9-Tab Tactile Switcher Card */}
        <Card3D className="p-5 sm:p-8">
          <div
            role="tablist"
            aria-label="Scam scan input methods"
            className="grid grid-cols-1 gap-2.5 md:grid-cols-2 lg:grid-cols-3"
          >
            {tabs.map((tab) => {
              const Icon = tab.Icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={isActive}
                  onClick={() => handleTabChange(tab.id)}
                  className={`flex items-center justify-center gap-2 rounded-full border px-4 py-3 text-xs sm:text-sm font-semibold tracking-wider uppercase transition-all duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                    isActive
                      ? "bg-emerald-600 text-white border-emerald-700 shadow-sm -translate-y-0.5 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-[#35f2a0] dark:shadow-[0_0_22px_rgba(53,242,160,0.3)]"
                      : "bg-slate-50 text-slate-800 border-slate-200 hover:border-emerald-600 hover:text-slate-950 dark:bg-slate-950/75 dark:text-slate-300 dark:border-slate-700 dark:hover:border-emerald-400/60 dark:hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{tab.label}</span>
                </button>
              );
            })}
          </div>

          <form onSubmit={handleAnalyze} className="mt-6 space-y-5">
            {/* TAB 1: Paste Text / URL */}
            {activeTab === "text" && (
              <div key="tab-text" className="space-y-3 animate-kv-enter">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Button3D
                    variant="secondary"
                    size="sm"
                    onClick={handlePasteClipboard}
                  >
                    <ClipboardPaste className="h-4 w-4 text-[#35f2a0]" />
                    <span>{t.scanner.pasteClipboard}</span>
                  </Button3D>

                  <Button3D
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setErrorMsg("");
                      setTextInput(SAMPLE_SCAM_INPUTS.text);
                    }}
                  >
                    <Sparkles className="h-4 w-4 text-[#a6f04a]" />
                    <span>{t.scanner.sampleLoad}</span>
                  </Button3D>
                </div>

                <textarea
                  rows={5}
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder={t.scanner.textPlaceholder}
                  className="w-full rounded-2xl border border-slate-300 bg-slate-50 p-4 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                />
              </div>
            )}

            {/* TAB 2: Upload Screenshot */}
            {activeTab === "screenshot" && (
              <div key="tab-screenshot" className="space-y-4 animate-kv-enter">
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setIsDraggingImage(true);
                  }}
                  onDragLeave={() => setIsDraggingImage(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setIsDraggingImage(false);
                    const file = e.dataTransfer.files?.[0];
                    if (file) handleScreenshotSelect(file);
                  }}
                  className={`flex flex-col items-center justify-center rounded-2xl border border-dashed p-8 text-center transition-all duration-300 ${
                    isDraggingImage
                      ? "border-emerald-600 bg-emerald-50 dark:border-[#35f2a0] dark:bg-[rgba(53,242,160,0.12)]"
                      : "border-slate-300 bg-slate-50 hover:border-emerald-600 dark:border-slate-700 dark:bg-slate-950/75 dark:hover:border-[#35f2a0]"
                  }`}
                >
                  <Upload className="h-10 w-10 text-emerald-600 dark:text-[#35f2a0] mb-3" />
                  <p className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100">
                    {t.scanner.screenshotDropTitle}
                  </p>
                  <p className="mt-1 text-xs sm:text-sm text-slate-600 dark:text-slate-400">
                    {t.scanner.screenshotDropSub}
                  </p>

                  <input
                    ref={imageInputRef}
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) handleScreenshotSelect(file);
                    }}
                  />

                  <Button3D
                    variant="secondary"
                    size="sm"
                    className="mt-4"
                    onClick={() => imageInputRef.current?.click()}
                  >
                    <ImageIcon className="h-4 w-4 text-[#35f2a0]" />
                    <span>{t.scanner.chooseImage}</span>
                  </Button3D>
                </div>

                {screenshotFile && screenshotPreview && (
                  <div className="flex flex-col sm:flex-row items-center gap-4 rounded-2xl border border-slate-200 bg-slate-50 p-4 animate-kv-enter dark:border-slate-700 dark:bg-slate-950/80">
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={screenshotPreview}
                      alt="Uploaded screenshot preview"
                      className="h-24 w-24 rounded-xl object-cover border border-slate-300 dark:border-slate-700 shrink-0"
                    />
                    <div className="flex-1 min-w-0 text-center sm:text-left">
                      <p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                        {screenshotFile.name}
                      </p>
                      <p className="text-xs text-slate-600 dark:text-slate-400">
                        {(screenshotFile.size / 1024).toFixed(1)} KB •{" "}
                        {screenshotFile.type || "image"}
                      </p>
                    </div>
                    <Button3D
                      variant="ghost"
                      size="sm"
                      onClick={clearScreenshot}
                    >
                      <Trash2 className="h-4 w-4 text-red-400" />
                      <span>{t.scanner.removeFile}</span>
                    </Button3D>
                  </div>
                )}
              </div>
            )}

            {/* TAB 3: Upload Audio / Record Voice */}
            {activeTab === "audio" && (
              <div key="tab-audio" className="space-y-4 animate-kv-enter">
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center dark:border-slate-700 dark:bg-slate-950/75">
                    <Upload className="h-8 w-8 text-emerald-600 dark:text-[#35f2a0] mb-2" />
                    <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      {t.scanner.audioDropTitle}
                    </p>
                    <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                      {t.scanner.audioDropSub}
                    </p>
                    <input
                      ref={audioInputRef}
                      type="file"
                      accept=".mp3,.wav,.m4a,.ogg,.webm,audio/*"
                      className="hidden"
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (file) handleAudioSelect(file);
                      }}
                    />
                    <Button3D
                      variant="secondary"
                      size="sm"
                      className="mt-4"
                      onClick={() => audioInputRef.current?.click()}
                    >
                      <Upload className="h-4 w-4 text-emerald-600 dark:text-[#35f2a0]" />
                      <span>{t.scanner.chooseAudio}</span>
                    </Button3D>
                  </div>

                  <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 p-6 text-center dark:border-slate-700 dark:bg-slate-950/75">
                    <div
                      className={`mb-3 flex h-14 w-14 items-center justify-center rounded-full border transition-all duration-300 ${
                        isRecording
                          ? "border-red-500 bg-red-100 text-red-700 animate-pulse dark:border-red-400 dark:bg-red-500/20 dark:text-red-400"
                          : "border-emerald-300 bg-emerald-100 text-emerald-700 dark:border-emerald-400/50 dark:bg-emerald-500/15 dark:text-[#35f2a0]"
                      }`}
                    >
                      <Mic className="h-7 w-7" />
                    </div>

                    {isRequestingMic ? (
                      <p className="text-sm font-semibold text-amber-700 dark:text-amber-300">
                        Requesting microphone permission...
                      </p>
                    ) : isRecording ? (
                      <p className="text-sm font-semibold text-red-700 dark:text-red-300">
                        {t.scanner.recordingActive} ({recordSeconds}s)
                      </p>
                    ) : recordedReady && audioFile ? (
                      <p className="text-sm font-semibold text-emerald-700 dark:text-[#35f2a0]">
                        ✓ {t.scanner.recordedReady} ({recordSeconds}s)
                      </p>
                    ) : (
                      <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300">
                        Record real microphone audio or upload a suspicious call clip safely.
                      </p>
                    )}

                    <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
                      <Button3D
                        variant={isRecording ? "danger" : "primary"}
                        size="sm"
                        disabled={isRequestingMic}
                        onClick={handleToggleRecording}
                      >
                        {isRecording ? (
                          <>
                            <Square className="h-4 w-4 fill-current" />
                            <span>{t.scanner.stopRecording}</span>
                          </>
                        ) : (
                          <>
                            <Mic className="h-4 w-4" />
                            <span>{t.scanner.startRecording}</span>
                          </>
                        )}
                      </Button3D>

                      {isRecording && (
                        <Button3D
                          variant="secondary"
                          size="sm"
                          onClick={handleCancelRecording}
                        >
                          <X className="h-4 w-4" />
                          <span>{t.scanner.cancelRecording || "Cancel"}</span>
                        </Button3D>
                      )}
                    </div>
                  </div>
                </div>

                {audioFile && audioUrl && (
                  <div className="flex flex-col sm:flex-row items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-slate-50 p-4 animate-kv-enter dark:border-slate-700 dark:bg-slate-950/80">
                    <div className="min-w-0 flex-1 w-full">
                      <p className="truncate text-sm font-semibold text-slate-900 dark:text-slate-100">
                        {audioFile.name}
                      </p>
                      <audio controls src={audioUrl} className="mt-2 w-full h-9" />
                    </div>
                    <Button3D variant="ghost" size="sm" onClick={clearAudio}>
                      <Trash2 className="h-4 w-4 text-red-400" />
                      <span>{t.scanner.removeFile}</span>
                    </Button3D>
                  </div>
                )}
              </div>
            )}

            {/* TAB 4: APK / App Safety Check */}
            {activeTab === "apk" && (
              <div key="tab-apk" className="space-y-4 animate-kv-enter">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label
                    htmlFor="apk-input"
                    className="text-sm font-semibold text-slate-800 dark:text-slate-200"
                  >
                    {t.scanner.apkLabel}
                  </label>
                  <Button3D
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      setErrorMsg("");
                      setApkInput(SAMPLE_SCAM_INPUTS.apk);
                    }}
                  >
                    <Sparkles className="h-4 w-4 text-emerald-600 dark:text-[#a6f04a]" />
                    <span>{t.scanner.sampleLoad}</span>
                  </Button3D>
                </div>

                <input
                  id="apk-input"
                  type="text"
                  value={apkInput}
                  onChange={(e) => setApkInput(e.target.value)}
                  placeholder={t.scanner.apkPlaceholder}
                  className="w-full rounded-2xl border border-slate-300 bg-slate-50 px-4 py-3.5 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                />

                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-4 dark:border-slate-700 dark:bg-slate-950/75">
                  <div className="text-xs sm:text-sm text-slate-700 dark:text-slate-300">
                    {apkFile ? (
                      <span className="font-semibold text-emerald-700 dark:text-[#35f2a0]">
                        Selected: {apkFile.name} (
                        {(apkFile.size / (1024 * 1024)).toFixed(2)} MB)
                      </span>
                    ) : (
                      <span>{t.scanner.apkDropSub}</span>
                    )}
                  </div>

                  <input
                    ref={apkInputRef}
                    type="file"
                    accept=".apk"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) handleApkFileSelect(file);
                    }}
                  />

                  <div className="flex items-center gap-2">
                    <Button3D
                      variant="secondary"
                      size="sm"
                      onClick={() => apkInputRef.current?.click()}
                    >
                      <Smartphone className="h-4 w-4 text-[#35f2a0]" />
                      <span>{t.scanner.chooseApk}</span>
                    </Button3D>
                    {apkFile && (
                      <Button3D variant="ghost" size="sm" onClick={clearApkFile}>
                        <Trash2 className="h-4 w-4 text-red-400" />
                      </Button3D>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: Dark Web Check (Email via XposedOrNot + Password via HIBP k-Anonymity) */}
            {activeTab === "darkweb" && (
              <div key="tab-darkweb" className="space-y-4 animate-kv-enter">
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    data-testid="darkweb-mode-email"
                    onClick={() => {
                      setDarkwebMode("email");
                      setErrorMsg("");
                    }}
                    className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs sm:text-sm font-semibold transition-all duration-300 ${
                      darkwebMode === "email"
                        ? "bg-emerald-600 text-white border-emerald-700 shadow-sm dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-[#35f2a0]"
                        : "bg-slate-50 text-slate-800 border-slate-200 hover:border-emerald-600 dark:bg-slate-950/75 dark:text-slate-300 dark:border-slate-700"
                    }`}
                  >
                    <Mail className="h-4 w-4" />
                    <span>{t.scanner.checkEmailMode || "Check Email Exposure"}</span>
                  </button>

                  <button
                    type="button"
                    data-testid="darkweb-mode-password"
                    onClick={() => {
                      setDarkwebMode("password");
                      setErrorMsg("");
                    }}
                    className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs sm:text-sm font-semibold transition-all duration-300 ${
                      darkwebMode === "password"
                        ? "bg-emerald-600 text-white border-emerald-700 shadow-sm dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-[#35f2a0]"
                        : "bg-slate-50 text-slate-800 border-slate-200 hover:border-emerald-600 dark:bg-slate-950/75 dark:text-slate-300 dark:border-slate-700"
                    }`}
                  >
                    <KeyRound className="h-4 w-4" />
                    <span>{t.scanner.checkPasswordMode || "Check Password Safety"}</span>
                  </button>
                </div>

                {darkwebMode === "email" ? (
                  <>
                    <label
                      htmlFor="darkweb-email-input"
                      className="block text-sm font-semibold text-slate-800 dark:text-slate-200"
                    >
                      {t.scanner.darkwebLabel}
                    </label>

                    <div className="relative">
                      <Mail className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-emerald-600 dark:text-[#35f2a0]" />
                      <input
                        id="darkweb-email-input"
                        type="email"
                        value={darkwebEmail}
                        onChange={(e) => setDarkwebEmail(e.target.value)}
                        placeholder={t.scanner.darkwebPlaceholder}
                        className="w-full rounded-2xl border border-slate-300 bg-slate-50 py-3.5 pl-12 pr-4 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                      />
                    </div>

                    <div className="flex items-start gap-2.5 rounded-2xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs sm:text-sm text-slate-700 dark:border-emerald-500/25 dark:bg-slate-950/75 dark:text-slate-300">
                      <Lock className="h-4 w-4 shrink-0 text-emerald-700 dark:text-[#35f2a0] mt-0.5" />
                      <span>{t.scanner.darkwebPrivacyNote}</span>
                    </div>
                  </>
                ) : (
                  <>
                    <label
                      htmlFor="darkweb-password-input"
                      className="block text-sm font-semibold text-slate-800 dark:text-slate-200"
                    >
                      {t.scanner.passwordLabel ||
                        "Password to check privately against known data breaches"}
                    </label>

                    <div className="relative">
                      <KeyRound className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-emerald-600 dark:text-[#35f2a0]" />
                      <input
                        id="darkweb-password-input"
                        type={showDarkwebPassword ? "text" : "password"}
                        value={darkwebPassword}
                        onChange={(e) => setDarkwebPassword(e.target.value)}
                        placeholder={
                          t.scanner.passwordPlaceholder ||
                          "Enter any password to check"
                        }
                        autoComplete="off"
                        className="w-full rounded-2xl border border-slate-300 bg-slate-50 py-3.5 pl-12 pr-12 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                      />
                      <button
                        type="button"
                        aria-label={showDarkwebPassword ? "Hide password" : "Show password"}
                        onClick={() => setShowDarkwebPassword((prev) => !prev)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full p-1.5 text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                      >
                        {showDarkwebPassword ? (
                          <EyeOff className="h-4 w-4" />
                        ) : (
                          <Eye className="h-4 w-4" />
                        )}
                      </button>
                    </div>

                    <div className="flex items-start gap-2.5 rounded-2xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-xs sm:text-sm text-slate-700 dark:border-emerald-500/25 dark:bg-slate-950/75 dark:text-slate-300">
                      <Lock className="h-4 w-4 shrink-0 text-emerald-700 dark:text-[#35f2a0] mt-0.5" />
                      <span>
                        {t.scanner.passwordPrivacyNote ||
                          "Zero-Knowledge Privacy: Your password is hashed locally with SHA-1 and only the first 5 characters leave our server."}
                      </span>
                    </div>
                  </>
                )}
              </div>
            )}

            {/* TABS 6-9: Tailored Emergency & Threat-Check Inputs */}
            {EMERGENCY_CATEGORY_TABS.includes(activeTab) && (() => {
              const catMeta = t.scanner.emergencyInputs?.[activeTab] || {};
              const loadCategorySample = () => {
                setErrorMsg("");
                if (activeTab === "spam_call") {
                  setSpamPhone(SAMPLE_SCAM_INPUTS.spam_call_number);
                  setCategoryInputs((prev) => ({
                    ...prev,
                    spam_call: SAMPLE_SCAM_INPUTS.spam_call_script,
                  }));
                  return;
                }
                if (activeTab === "bank_otp") {
                  setBankSenderHeader(SAMPLE_SCAM_INPUTS.bank_otp_sender);
                }
                setCategoryInputs((prev) => ({
                  ...prev,
                  [activeTab]: SAMPLE_SCAM_INPUTS[activeTab] || "",
                }));
              };

              const loadGenuineBankSample = () => {
                setErrorMsg("");
                setBankSenderHeader(SAMPLE_SCAM_INPUTS.bank_otp_genuine_sender);
                setCategoryInputs((prev) => ({
                  ...prev,
                  bank_otp: SAMPLE_SCAM_INPUTS.bank_otp_genuine,
                }));
              };

              return (
                <div key={`tab-${activeTab}`} className="space-y-4 animate-kv-enter">
                  <div className="space-y-1">
                    <label
                      htmlFor={`emergency-input-${activeTab}`}
                      className="block text-sm font-semibold text-slate-900 dark:text-slate-100"
                    >
                      {activeTab === "spam_call" ? catMeta.scriptLabel : catMeta.label}
                    </label>
                    {catMeta.helper && (
                      <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
                        {catMeta.helper}
                      </p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Button3D
                      variant="secondary"
                      size="sm"
                      onClick={handlePasteClipboard}
                    >
                      <ClipboardPaste className="h-4 w-4 text-[#35f2a0]" />
                      <span>{t.scanner.pasteClipboard}</span>
                    </Button3D>

                    <div className="flex flex-wrap items-center gap-2">
                      {activeTab === "bank_otp" && (
                        <Button3D
                          variant="secondary"
                          size="sm"
                          data-testid="sample-btn-bank-genuine"
                          onClick={loadGenuineBankSample}
                        >
                          <ShieldCheck className="h-4 w-4 text-[#35f2a0]" />
                          <span>
                            {catMeta.genuineSampleBtn || "Try Real Bank DLT Sample"}
                          </span>
                        </Button3D>
                      )}
                      <Button3D
                        variant="ghost"
                        size="sm"
                        data-testid={`sample-btn-${activeTab}`}
                        onClick={loadCategorySample}
                      >
                        <Sparkles className="h-4 w-4 text-emerald-600 dark:text-[#a6f04a]" />
                        <span>{catMeta.sampleBtn || t.scanner.sampleLoad}</span>
                      </Button3D>
                    </div>
                  </div>

                  {activeTab === "spam_call" && (
                    <div className="space-y-1.5">
                      <label
                        htmlFor="spam-phone-input"
                        className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300"
                      >
                        {catMeta.phoneLabel || "Caller Phone Number"}
                      </label>
                      <div className="relative">
                        <PhoneOff className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-emerald-600 dark:text-[#35f2a0]" />
                        <input
                          id="spam-phone-input"
                          type="tel"
                          value={spamPhone}
                          onChange={(e) => setSpamPhone(e.target.value)}
                          placeholder={catMeta.phonePlaceholder || "+91 98450-11223"}
                          className="w-full rounded-2xl border border-slate-300 bg-slate-50 py-3 pl-11 pr-4 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                        />
                      </div>
                    </div>
                  )}

                  {activeTab === "bank_otp" && (
                    <div className="space-y-1.5">
                      <label
                        htmlFor="bank-sender-input"
                        className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300"
                      >
                        {catMeta.senderLabel || "SMS Sender Header or Number"}
                      </label>
                      <div className="relative">
                        <CreditCard className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-emerald-600 dark:text-[#35f2a0]" />
                        <input
                          id="bank-sender-input"
                          type="text"
                          value={bankSenderHeader}
                          onChange={(e) => setBankSenderHeader(e.target.value)}
                          placeholder={
                            catMeta.senderPlaceholder ||
                            "e.g., AD-HDFCBK, VM-SBIINB, or +91 98450-11223"
                          }
                          className="w-full rounded-2xl border border-slate-300 bg-slate-50 py-3 pl-11 pr-4 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                        />
                      </div>
                    </div>
                  )}

                  <textarea
                    id={`emergency-input-${activeTab}`}
                    rows={4}
                    value={categoryInputs[activeTab] || ""}
                    onChange={(e) =>
                      setCategoryInputs((prev) => ({
                        ...prev,
                        [activeTab]: e.target.value,
                      }))
                    }
                    placeholder={catMeta.placeholder || t.scanner.textPlaceholder}
                    className="w-full rounded-2xl border border-slate-300 bg-slate-50 p-4 text-sm sm:text-base text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500/25 dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0] dark:focus:bg-slate-950 dark:focus:ring-[rgba(53,242,160,0.28)] transition-all duration-300"
                  />
                </div>
              );
            })()}

            {errorMsg && (
              <div
                role="alert"
                className="flex items-center gap-2 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm font-medium text-red-900 animate-kv-enter dark:border-red-400/55 dark:bg-red-950/60 dark:text-red-200"
              >
                <AlertCircle className="h-4 w-4 shrink-0 text-red-600 dark:text-red-400" />
                <span>{errorMsg}</span>
              </div>
            )}

            {isProcessingFile && (
              <AppLoader
                variant="section"
                scene="glitch"
                label="Validating & Preparing File..."
                sublabel="Checking file format, size & local preview"
              />
            )}

            <div className="flex justify-end pt-2">
              <Button3D
                type="submit"
                variant="primary"
                size="lg"
                disabled={isAnalyzing || isProcessingFile}
                className="w-full sm:w-auto min-w-[230px]"
              >
                {isAnalyzing ? (
                  <>
                    <AppLoader
                      variant="inline"
                      scene="scan"
                      label={
                        activeTab === "darkweb"
                          ? t.scanner.scanningDarkWebBtn
                          : t.scanner.analyzingBtn
                      }
                    />
                    <span>
                      {activeTab === "darkweb"
                        ? t.scanner.scanningDarkWebBtn
                        : t.scanner.analyzingBtn}
                    </span>
                  </>
                ) : (
                  <>
                    {activeTab === "darkweb" ? (
                      <ShieldAlert className="h-5 w-5" />
                    ) : (
                      <ShieldCheck className="h-5 w-5" />
                    )}
                    <span>
                      {activeTab === "darkweb"
                        ? t.scanner.scanDarkWebBtn
                        : t.scanner.analyzeBtn}
                    </span>
                  </>
                )}
              </Button3D>
            </div>
          </form>
        </Card3D>

        {isAnalyzing && (
          <AppLoader
            variant="section"
            scene="scan"
            label={
              activeTab === "darkweb"
                ? t.scanner.scanningDarkWebBtn
                : t.scanner.analyzingBtn
            }
            sublabel={
              activeTab === "darkweb"
                ? "Checking public breach records & generating smart recovery guidance"
                : "Inspecting phishing domains, linguistic urgency & threat signatures"
            }
          />
        )}

        {!isAnalyzing && activeTab === "darkweb" && darkwebResult && (
          <DarkWebResultCard
            result={darkwebResult}
            t={t}
            onReset={handleResetAll}
          />
        )}

        {!isAnalyzing && activeTab !== "darkweb" && scanResult && (
          <ScanResultCard
            result={scanResult}
            t={t}
            onReset={handleResetAll}
          />
        )}
      </section>
    </div>
  );
}
