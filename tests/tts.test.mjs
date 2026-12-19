import test from "node:test";
import assert from "node:assert/strict";
import { registerHooks } from "node:module";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..");

// Resolve Next.js "@/*" imports natively inside Node's test runner
registerHooks({
  resolve(specifier, context, nextResolve) {
    if (specifier.startsWith("@/")) {
      const target = path.join(repoRoot, specifier.slice(2));
      const withExt = target.endsWith(".js") ? target : `${target}.js`;
      return nextResolve(pathToFileURL(withExt).href, context);
    }
    return nextResolve(specifier, context);
  },
});

const api = await import("../lib/api.js");
const {
  MAX_TTS_CHUNK_CHARS,
  getVoiceState,
  speakWarningAudio,
  splitTextForTts,
  stopWarningAudio,
} = api;

function installBrowserAudioMocks({
  fetchImpl,
  autoCompleteAudio = true,
  autoCompleteSpeech = true,
} = {}) {
  const events = [];
  const createdUrls = [];
  const revokedUrls = [];
  const audioInstances = [];
  const spokenUtterances = [];

  globalThis.fetch = fetchImpl;

  globalThis.URL = class MockURL extends URL {
    static createObjectURL(blob) {
      const url = `blob:mock-${createdUrls.length + 1}-${blob.size}`;
      createdUrls.push(url);
      return url;
    }
    static revokeObjectURL(url) {
      revokedUrls.push(url);
    }
  };

  class MockAudio {
    constructor(src) {
      this.src = src;
      this.paused = false;
      this.onplaying = null;
      this.onended = null;
      this.onerror = null;
      audioInstances.push(this);
      events.push(`audio:new:${src}`);
    }
    play() {
      events.push(`audio:play:${this.src}`);
      this.onplaying?.();
      if (autoCompleteAudio) {
        queueMicrotask(() => {
          if (!this.paused && this.onended) {
            events.push(`audio:ended:${this.src}`);
            this.onended();
          }
        });
      }
      return Promise.resolve();
    }
    pause() {
      this.paused = true;
      events.push(`audio:pause:${this.src}`);
    }
  }
  globalThis.Audio = MockAudio;

  class MockUtterance {
    constructor(text) {
      this.text = text;
      this.lang = "";
      this.rate = 1;
      this.onstart = null;
      this.onend = null;
      this.onerror = null;
      this.onboundary = null;
    }
  }
  globalThis.SpeechSynthesisUtterance = MockUtterance;

  const speechSynthesisMock = {
    speaking: false,
    pending: false,
    paused: false,
    getVoices() {
      return [];
    },
    cancel() {
      this.speaking = false;
      this.pending = false;
      events.push("synth:cancel");
    },
    resume() {},
    speak(utterance) {
      this.speaking = true;
      spokenUtterances.push(utterance);
      events.push(`synth:speak:${utterance.lang}:${utterance.text.length}`);
      utterance.onstart?.();
      if (autoCompleteSpeech) {
        queueMicrotask(() => {
          this.speaking = false;
          events.push(`synth:end:${utterance.lang}`);
          utterance.onend?.();
        });
      }
    },
  };

  globalThis.window = {
    speechSynthesis: speechSynthesisMock,
  };

  return {
    events,
    createdUrls,
    revokedUrls,
    audioInstances,
    spokenUtterances,
    speechSynthesisMock,
  };
}

test("splitTextForTts keeps short text intact and handles empty input", () => {
  assert.deepEqual(splitTextForTts(""), []);
  assert.deepEqual(splitTextForTts("   \n\t  "), []);
  const shortText = "Stay calm. Hang up the scam call immediately and call 1930.";
  assert.deepEqual(splitTextForTts(shortText), [shortText]);
});

test("splitTextForTts keeps exact 2,000-character input as one chunk", () => {
  const exact = "a".repeat(2000);
  const chunks = splitTextForTts(exact);
  assert.equal(chunks.length, 1);
  assert.equal(chunks[0].length, MAX_TTS_CHUNK_CHARS);
  assert.equal(chunks[0], exact);
});

test("splitTextForTts splits long text > 2,000 chars on sentence and word boundaries without dropping text", () => {
  const sentences = [];
  for (let i = 1; i <= 50; i += 1) {
    sentences.push(
      `Sentence ${i}: Official agencies never ask you to transfer money on a video call or share OTPs.`
    );
  }
  const longText = sentences.join(" ");
  assert.ok(longText.length > 4200);

  const chunks = splitTextForTts(longText, 2000);
  assert.ok(chunks.length >= 3);
  for (const ch of chunks) {
    assert.ok(ch.length > 0 && ch.length <= 2000);
  }
  // Confirm zero discarded text across chunks
  assert.equal(chunks.join(" "), longText);

  // Oversized single sentence without sentence breaks splits cleanly at word boundaries
  const oneGiantSentence = Array.from({ length: 320 }, (_, i) => `word${i}`).join(" ");
  const wordChunks = splitTextForTts(oneGiantSentence, 2000);
  assert.ok(wordChunks.length >= 2);
  for (const ch of wordChunks) {
    assert.ok(ch.length <= 2000);
  }
  assert.equal(wordChunks.join(" "), oneGiantSentence);

  // Unbroken giant token > 2000 chars slices cleanly without splitting surrogate pairs
  const giantWithEmoji = `${"X".repeat(1999)}🚨${"Y".repeat(500)}`;
  const sliced = splitTextForTts(giantWithEmoji, 2000);
  assert.equal(sliced.length, 2);
  assert.ok(sliced.every((c) => c.length <= 2000));
  assert.equal(sliced.join(""), giantWithEmoji);
});

test("splitTextForTts supports multilingual EN/KN/HI/TE scripts including Devanagari danda", () => {
  const samples = {
    en: Array.from({ length: 85 }, (_, i) => `Warning ${i}: Do not share OTP or PIN.`).join(" "),
    kn: Array.from(
      { length: 40 },
      (_, i) => `ಎಚ್ಚರಿಕೆ ${i}: ವಂಚಕರಿಗೆ ಯಾವುದೇ OTP ಅಥವಾ ಹಣವನ್ನು ಕಳುಹಿಸಬೇಡಿ.`
    ).join(" "),
    hi: Array.from(
      { length: 40 },
      (_, i) => `सावधानी ${i}: किसी भी अनजान वीडियो कॉल पर पैसे न भेजें।`
    ).join(" "),
    te: Array.from(
      { length: 40 },
      (_, i) => `జాగ్రత్త ${i}: మోసగాళ్లకు ఎటువంటి OTP లేదా డబ్బు పంపకండి.`
    ).join(" "),
  };

  for (const [lang, txt] of Object.entries(samples)) {
    assert.ok(txt.length > 2000, `${lang} sample should exceed 2,000 chars`);
    const chunks = splitTextForTts(txt, 2000);
    assert.ok(chunks.length >= 2, `${lang} should produce >=2 chunks`);
    assert.ok(chunks.every((c) => c.length <= 2000));
    assert.equal(chunks.join(" "), txt, `${lang} text must not drop words`);
  }
});

test("speakWarningAudio plays multi-chunk /api/tts sequentially within 2000-char limits and cleans up resources", async () => {
  const fetchCalls = [];
  const env = installBrowserAudioMocks({
    fetchImpl: async (_url, init) => {
      const payload = JSON.parse(init.body);
      fetchCalls.push(payload);
      return {
        ok: true,
        status: 200,
        arrayBuffer: async () => new Uint8Array([73, 68, 51, fetchCalls.length]).buffer,
      };
    },
  });

  const longKn = Array.from(
    { length: 36 },
    (_, i) => `ಎಚ್ಚರಿಕೆ ${i + 1}: ಪೊಲೀಸ್ ಅಥವಾ CBI ಹೆಸರಿನಲ್ಲಿ ಬರುವ ನಕಲಿ ಕರೆಗಳನ್ನು ನಂಬಬೇಡಿ.`
  ).join(" ");
  assert.ok(longKn.length > 2100);

  let starts = 0;
  let ends = 0;
  await speakWarningAudio({
    text: longKn,
    language: "kn",
    mode: "live",
    onStart: () => {
      starts += 1;
    },
    onEnd: () => {
      ends += 1;
    },
  });

  assert.equal(starts, 1);
  assert.equal(ends, 1);
  assert.equal(fetchCalls.length, 2);
  assert.ok(fetchCalls.every((c) => c.language === "kn" && c.text.length <= 2000));
  assert.equal(fetchCalls.map((c) => c.text).join(" "), longKn);

  // Confirm sequential non-overlapping playback: chunk 1 ends & revokes before chunk 2 starts
  assert.equal(env.createdUrls.length, 2);
  assert.deepEqual(env.revokedUrls, env.createdUrls);
  const firstEndIdx = env.events.indexOf(`audio:ended:${env.createdUrls[0]}`);
  const secondNewIdx = env.events.indexOf(`audio:new:${env.createdUrls[1]}`);
  assert.ok(firstEndIdx > -1 && secondNewIdx > firstEndIdx);
  assert.equal(getVoiceState().isSpeaking, false);
});

test("speakWarningAudio falls back to browser speechSynthesis cleanly across all chunks on API failure", async () => {
  const env = installBrowserAudioMocks({
    fetchImpl: async () => ({
      ok: false,
      status: 500,
    }),
  });

  const longHi = Array.from(
    { length: 42 },
    (_, i) => `चेतावनी ${i + 1}: डिजिटल अरेस्ट कानून में मौजूद नहीं है।`
  ).join(" ");

  let ended = 0;
  await speakWarningAudio({
    text: longHi,
    language: "hi",
    mode: "live",
    onEnd: () => {
      ended += 1;
    },
  });

  assert.equal(ended, 1);
  assert.equal(env.spokenUtterances.length, 2);
  assert.ok(env.spokenUtterances.every((u) => u.lang === "hi-IN"));
  assert.equal(env.spokenUtterances.map((u) => u.text).join(" "), longHi);
  assert.equal(getVoiceState().isSpeaking, false);
});

test("stopWarningAudio cancels mid-queue playback immediately and prevents overlap", async () => {
  const fetchCalls = [];
  const env = installBrowserAudioMocks({
    autoCompleteAudio: false,
    fetchImpl: async (_url, init) => {
      fetchCalls.push(JSON.parse(init.body));
      return {
        ok: true,
        status: 200,
        arrayBuffer: async () => new Uint8Array([73, 68, 51, 1]).buffer,
      };
    },
  });

  const longTe = Array.from(
    { length: 42 },
    (_, i) => `జాగ్రత్త ${i + 1}: మీ OTP లేదా UPI పిన్ ఎవరితోనూ పంచుకోకండి.`
  ).join(" ");

  let endCount = 0;
  const playPromise = speakWarningAudio({
    text: longTe,
    language: "te",
    mode: "live",
    onEnd: () => {
      endCount += 1;
    },
  });

  // Let chunk 1 start playing before interrupting
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(getVoiceState().isSpeaking, true);
  assert.equal(fetchCalls.length, 1);

  stopWarningAudio();
  await playPromise;

  assert.equal(fetchCalls.length, 1, "Cancelled session must not fetch remaining chunks");
  assert.equal(endCount, 0);
  assert.equal(env.audioInstances[0].paused, true);
  assert.deepEqual(env.revokedUrls, env.createdUrls);
  assert.equal(getVoiceState().isSpeaking, false);
});
