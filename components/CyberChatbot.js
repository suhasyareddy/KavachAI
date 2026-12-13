"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  MessageSquareText,
  X,
  Send,
  Sparkles,
  Trash2,
  Volume2,
  Square,
  ShieldAlert,
  Bot,
} from "lucide-react";
import VoiceMascot from "@/components/VoiceMascot";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import {
  sendChatMessage,
  speakWarningAudio,
  stopWarningAudio,
} from "@/lib/api";

export default function CyberChatbot() {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking } = useVoiceAssistant();
  const cb = t.chatbot;

  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState([]);
  const [isSending, setIsSending] = useState(false);
  const [speakingId, setSpeakingId] = useState(null);

  const listEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      listEndRef.current?.scrollIntoView({ behavior: "smooth" });
      inputRef.current?.focus();
    }
  }, [isOpen, messages, isSending]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === "Escape" && isOpen) {
        setIsOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen]);

  useEffect(() => {
    stopWarningAudio();
    setSpeakingId(null);
  }, [lang]);

  useEffect(() => {
    if (!globalIsSpeaking && speakingId) {
      setSpeakingId(null);
    }
  }, [globalIsSpeaking, speakingId]);

  const handleSend = async (overrideText) => {
    const textToSend = (
      typeof overrideText === "string" ? overrideText : input
    ).trim();
    if (!textToSend || isSending) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      role: "user",
      content: textToSend,
    };

    const nextHistory = [...messages, userMsg];
    setMessages(nextHistory);
    if (typeof overrideText !== "string") {
      setInput("");
    }
    setIsSending(true);

    try {
      const res = await sendChatMessage({
        message: textToSend,
        history: messages.map(({ role, content }) => ({ role, content })),
        language: lang,
        mode,
      });

      const assistantMsg = {
        id: `a-${Date.now()}`,
        role: "assistant",
        content: res.reply,
        language: res.language || lang,
        usedGroq: res.usedGroq,
        detectedRiskLevel: res.detectedRiskLevel,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } finally {
      setIsSending(false);
    }
  };

  const handleToggleSpeak = (msg) => {
    if (speakingId === msg.id) {
      stopWarningAudio();
      setSpeakingId(null);
      return;
    }

    speakWarningAudio({
      text: msg.content,
      language: lang || msg.language || "en",
      mode,
      onStart: () => setSpeakingId(msg.id),
      onEnd: () => setSpeakingId(null),
    });
  };

  const handleClear = () => {
    stopWarningAudio();
    setSpeakingId(null);
    setMessages([]);
  };

  return (
    <div className="pointer-events-none fixed bottom-4 right-4 sm:bottom-5 sm:right-5 z-40 flex flex-col items-end gap-3">
      {/* Expandable Chat Window */}
      {isOpen && (
        <section
          role="dialog"
          aria-label={cb.title}
          data-testid="chatbot-dialog"
          className="pointer-events-auto w-[calc(100vw-2rem)] max-w-[390px] overflow-hidden rounded-3xl border border-slate-200 bg-white text-slate-900 shadow-2xl backdrop-blur-xl transition-all duration-300 animate-kv-enter dark:border-emerald-500/35 dark:bg-slate-900 dark:text-slate-100 dark:shadow-[0_12px_44px_rgba(0,0,0,0.75)]"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3.5 dark:border-slate-800 dark:bg-slate-950/90">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-emerald-300 bg-emerald-100 text-emerald-700 dark:border-emerald-400/50 dark:bg-emerald-500/20 dark:text-[#35f2a0]">
                <Bot className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <h2 className="truncate text-sm font-bold text-slate-900 dark:text-slate-100">
                  {cb.title}
                </h2>
                <p className="truncate text-[11px] text-slate-600 dark:text-slate-400">
                  {cb.subtitle}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5 shrink-0">
              {messages.length > 0 && (
                <button
                  type="button"
                  onClick={handleClear}
                  title={cb.clearBtn}
                  className="rounded-full border border-slate-200 bg-white p-1.5 text-slate-600 hover:border-red-300 hover:text-red-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-400 dark:hover:text-red-300 transition-colors"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Close assistant"
                className="rounded-full border border-slate-200 bg-white p-1.5 text-slate-700 hover:border-emerald-600 hover:text-slate-950 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-emerald-400 dark:hover:text-white transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Message History */}
          <div className="max-h-[340px] min-h-[240px] overflow-y-auto px-4 py-4 space-y-3 bg-slate-50/70 dark:bg-slate-950/60">
            {/* Initial Greeting */}
            <div className="flex items-start gap-2.5">
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-[#35f2a0]">
                <Sparkles className="h-3.5 w-3.5" />
              </div>
              <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-3.5 py-2.5 text-xs sm:text-sm leading-relaxed text-slate-800 shadow-sm dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100">
                {cb.greeting}
              </div>
            </div>

            {/* Quick Prompt Chips when empty */}
            {messages.length === 0 && cb.prompts?.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pl-9">
                {cb.prompts.map((promptText, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => handleSend(promptText)}
                    className="rounded-xl border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-left text-xs font-medium text-emerald-900 hover:bg-emerald-100 dark:border-emerald-500/35 dark:bg-emerald-500/10 dark:text-emerald-200 dark:hover:bg-emerald-500/20 transition-colors"
                  >
                    {promptText}
                  </button>
                ))}
              </div>
            )}

            {/* Dynamic Conversation Turns */}
            {messages.map((msg) => {
              const isUser = msg.role === "user";
              const isSpeaking = speakingId === msg.id;
              return (
                <div
                  key={msg.id}
                  className={`flex flex-col ${
                    isUser ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-xs sm:text-sm leading-relaxed shadow-sm ${
                      isUser
                        ? "rounded-tr-sm bg-emerald-600 text-white dark:bg-emerald-500/25 dark:text-slate-100 dark:border dark:border-emerald-400/50"
                        : "rounded-tl-sm border border-slate-200 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                    }`}
                  >
                    {!isUser && msg.detectedRiskLevel && (
                      <div className="mb-1.5 inline-flex items-center gap-1 rounded-full border border-red-300 bg-red-100 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-red-900 dark:border-red-400/60 dark:bg-red-500/20 dark:text-red-200">
                        <ShieldAlert className="h-3 w-3" />
                        <span>
                          {msg.detectedRiskLevel === "HIGH_RISK"
                            ? t.result.highRisk
                            : t.result.caution}
                        </span>
                      </div>
                    )}
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                    {!isUser && (
                      <div className="mt-2 flex items-center justify-between gap-2 border-t border-slate-100 pt-1.5 dark:border-slate-800">
                        <span className="text-[10px] font-medium text-slate-500 dark:text-slate-400">
                          {msg.usedGroq ? "Veer AI" : "Kavach Shield"}
                        </span>
                        <button
                          type="button"
                          onClick={() => handleToggleSpeak(msg)}
                          className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] font-semibold text-slate-800 hover:border-emerald-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:border-emerald-400 transition-colors"
                        >
                          {isSpeaking ? (
                            <>
                              <Square className="h-2.5 w-2.5 fill-current text-amber-600 dark:text-amber-300" />
                              <span>{cb.stopReply}</span>
                            </>
                          ) : (
                            <>
                              <Volume2 className="h-3 w-3 text-emerald-600 dark:text-[#35f2a0]" />
                              <span>{cb.listenReply}</span>
                            </>
                          )}
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}

            {isSending && (
              <div className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-400 pl-2">
                <span className="h-2 w-2 rounded-full bg-emerald-600 dark:bg-[#35f2a0] animate-ping" />
                <span>{cb.thinking}</span>
              </div>
            )}
            <div ref={listEndRef} />
          </div>

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="flex items-center gap-2 border-t border-slate-200 bg-white px-3 py-3 dark:border-slate-800 dark:bg-slate-900"
          >
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={cb.placeholder}
              data-testid="chatbot-input"
              className="flex-1 rounded-full border border-slate-300 bg-slate-50 px-4 py-2 text-xs sm:text-sm text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0]"
            />
            <button
              type="submit"
              disabled={!input.trim() || isSending}
              aria-label={cb.sendBtn}
              data-testid="chatbot-send-btn"
              className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-white shadow-sm hover:bg-emerald-700 disabled:opacity-45 dark:bg-[#35f2a0] dark:text-slate-950 dark:hover:bg-emerald-300 transition-colors"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>
      )}

      {/* Floating Bottom-Right Voice Guide & Chatbot Launcher Row */}
      <div className="pointer-events-none flex flex-wrap items-center justify-end gap-2.5 sm:gap-3">
        <VoiceMascot />

        <button
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          data-testid="chatbot-launcher-btn"
          aria-expanded={isOpen}
          aria-label={cb.launcherLabel}
          className="pointer-events-auto inline-flex items-center gap-2 rounded-full border border-emerald-700 bg-emerald-600 px-4 py-3 text-xs sm:text-sm font-semibold tracking-wider uppercase text-white shadow-lg transition-all duration-300 hover:-translate-y-0.5 hover:bg-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-500 dark:border-emerald-400 dark:bg-slate-900 dark:text-[#35f2a0] dark:shadow-[0_0_24px_rgba(53,242,160,0.35)] dark:hover:bg-slate-800"
        >
          {isOpen ? (
            <X className="h-4 w-4" />
          ) : (
            <MessageSquareText className="h-4 w-4" />
          )}
          <span>{cb.launcherLabel}</span>
        </button>
      </div>
    </div>
  );
}
