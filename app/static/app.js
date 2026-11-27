/* ==========================================================================
   BolNagar voice engine.
   Speech in, speech out, and a small state machine so the whole product can
   be driven without touching the screen.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const HAS_TTS = "speechSynthesis" in window;

  const state = {
    meta: null,
    lang: localStorage.getItem("bn.lang") || "en",
    mode: "idle",           // idle | listening | parsing | confirm | category_ask | area_ask | status_ask | filed
    transcript: "",
    fields: null,
    ticket: null,
    channel: "voice",
    handsFree: false,
    recog: null,
    listening: false,
    started: false,
    waveTimer: null,
  };

  const SAMPLES = {
    en: ["No water in Gandhi Street for three days", "Street light not working near the school"],
    ta: ["அண்ணா நகர் அருகில் மூன்று நாட்களாக தண்ணீர் இல்லை", "பள்ளி அருகில் தெரு விளக்கு எரியவில்லை"],
    hi: ["गांधी स्ट्रीट में तीन दिन से पानी नहीं है", "स्कूल के पास स्ट्रीट लाइट काम नहीं कर रही"],
    mr: ["गांधी स्ट्रीट मध्ये तीन दिवसांपासून पाणी नाही", "शाळेजवळ पथदिवा सुरू नाही"],
  };

  const YES = ["yes", "yeah", "yep", "correct", "right", "ok", "okay", "haan", "han", "ha",
    "ஆம்", "ஆமாம்", "சரி", "हाँ", "हां", "हो", "होय", "बरोबर"];
  const NO = ["no", "nope", "wrong", "change", "nahi", "nahin", "இல்லை", "வேண்டாம்", "नहीं", "नाही"];

  const CATEGORY_WORDS = {
    water: ["water", "paani", "pani", "thanni", "tap", "தண்ணீர்", "குடிநீர்", "पानी", "पाणी"],
    electricity: ["electricity", "current", "power", "bijli", "மின்சாரம்", "बिजली", "वीज"],
    streetlight: ["streetlight", "street light", "lamp", "light", "விளக்கு", "स्ट्रीट लाइट", "पथदिवा"],
    road: ["road", "pothole", "sadak", "சாலை", "सड़क", "रस्ता"],
    garbage: ["garbage", "kachra", "waste", "குப்பை", "कचरा"],
    drainage: ["drain", "drainage", "sewer", "gutter", "சாக்கடை", "नाली", "गटार"],
  };

  const el = {
    langs: $("#langs"),
    orb: $("#orb"),
    orbTitle: $("#orbTitle"),
    orbHint: $("#orbHint"),
    wave: $("#wave"),
    transcript: $("#transcriptText"),
    extract: $("#extract"),
    primary: $("#primaryBtn"),
    secondary: $("#secondaryBtn"),
    typeBtn: $("#typeBtn"),
    typePanel: $("#typePanel"),
    typeInput: $("#typeInput"),
    typeSubmit: $("#typeSubmit"),
    samples: $("#samples"),
    steps: $("#steps"),
    stepCount: $("#stepCount"),
    handsFree: $("#handsFreeBtn"),
    ticketCard: $("#ticketCard"),
    ticketRef: $("#ticketRef"),
    ticketStatus: $("#ticketStatus"),
    ticketSla: $("#ticketSla"),
    ticketCategory: $("#ticketCategory"),
    ticketArea: $("#ticketArea"),
    ticketDue: $("#ticketDue"),
    ticketSeverity: $("#ticketSeverity"),
    ticketSms: $("#ticketSms"),
    ticketSpeak: $("#ticketSpeak"),
    ticketCluster: $("#ticketCluster"),
    ticketClusterText: $("#ticketClusterText"),
    copyReceipt: $("#copyReceipt"),
    shareTicket: $("#shareTicket"),
    voiceSelect: $("#voiceSelect"),
    voiceTest: $("#voiceTest"),
    voiceHint: $("#voiceHint"),
    trackInput: $("#trackInput"),
    trackBtn: $("#trackBtn"),
    trackVoice: $("#trackVoice"),
    trackReply: $("#trackReply"),
  };

  const L = () => (state.meta ? state.meta.languages[state.lang] : { tts: ["en-IN"], asr: "en-IN" });
  const ttsCode = () => {
    const codes = Array.isArray(L().tts) ? L().tts : [L().tts];
    for (const code of codes) {
      if (voicesFor(code).length) return code;
    }
    return codes[0];
  };
  const P = (key) => {
    const phrases = (state.meta && state.meta.phrases) || {};
    return (phrases[state.lang] && phrases[state.lang][key]) || (phrases.en && phrases.en[key]) || "";
  };
  const label = (category) => {
    const labels = (state.meta && state.meta.category_labels) || {};
    return (labels[state.lang] && labels[state.lang][category]) || category || "—";
  };

  /* ------------------------------------------------------------- networking */
  async function api(path, body, method) {
    const res = await fetch(path, {
      method: method || (body ? "POST" : "GET"),
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || `Request failed (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  /* ------------------------------------------------------------------ speech */
  let voices = [];
  const VOICE_GOOD = ["natural", "neural", "google", "microsoft", "premium", "enhanced", "siri", "wavenet"];
  const VOICE_BAD = ["compact", "espeak", "festival", "pico", "robot", "novelty"];

  function loadVoices() {
    if (!HAS_TTS) return;
    voices = window.speechSynthesis.getVoices() || [];
    fillVoiceSelect();
  }
  if (HAS_TTS) {
    loadVoices();
    if (typeof window.speechSynthesis.addEventListener === "function") {
      window.speechSynthesis.addEventListener("voiceschanged", loadVoices);
    } else {
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }

  function voiceScore(voice, base) {
    const name = (voice.name || "").toLowerCase();
    let score = 0;
    if ((voice.lang || "").toLowerCase().startsWith(base)) score += 40;
    if (voice.localService) score += 5;
    VOICE_GOOD.forEach((tag, i) => { if (name.includes(tag)) score += 18 - i; });
    VOICE_BAD.forEach((tag) => { if (name.includes(tag)) score -= 30; });
    return score;
  }

  function voicesFor(langTag) {
    const base = langTag.split("-")[0].toLowerCase();
    return voices
      .filter((v) => (v.lang || "").toLowerCase().startsWith(base))
      .sort((a, b) => voiceScore(b, base) - voiceScore(a, base));
  }

  function pickVoice(langTag) {
    if (!voices.length) return null;
    const base = langTag.split("-")[0].toLowerCase();
    const saved = localStorage.getItem(`bn.voice.${base}`);
    if (saved) {
      const hit = voices.find((v) => v.name === saved);
      if (hit) return hit;
    }
    const pool = voicesFor(langTag);
    if (pool.length) return pool[0];
    // Fallback: use English voice so something always speaks
    const enPool = voicesFor("en-IN");
    return enPool.length ? enPool[0] : (voices.length ? voices[0] : null);
  }

  function fillVoiceSelect() {
    if (!el.voiceSelect) return;
    const langTag = ttsCode();
    const pool = voicesFor(langTag);
    const active = pickVoice(langTag);
    el.voiceSelect.innerHTML = "";
    if (!pool.length) {
      const opt = document.createElement("option");
      opt.textContent = "English fallback (device has no native voice)";
      el.voiceSelect.appendChild(opt);
      el.voiceSelect.disabled = true;
      if (el.voiceHint) {
        el.voiceHint.textContent =
          "No native voice for this language on this device. " +
          "The app will still speak using an English voice. " +
          "Install the language pack in Windows/Android settings for native pronunciation.";
      }
      return;
    }
    el.voiceSelect.disabled = false;
    pool.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v.name;
      opt.textContent = `${v.name} · ${v.lang}`;
      opt.selected = Boolean(active && v.name === active.name);
      el.voiceSelect.appendChild(opt);
    });
    if (el.voiceHint) {
      const info = state.meta && state.meta.languages[state.lang];
      el.voiceHint.textContent =
        `${pool.length} voice${pool.length > 1 ? "s" : ""} for ${info ? info.label : "this language"} · clearest one picked for you.`;
    }
  }

  function speechRate() {
    return ["ta", "hi", "mr"].includes(state.lang) ? 0.9 : 0.96;
  }

  function chunkSpeech(text) {
    const clean = String(text).replace(/\s+/g, " ").trim();
    if (clean.length <= 170) return [clean];
    const parts = clean.split(/(?<=[.!?।])\s+/);
    const chunks = [];
    let current = "";
    parts.forEach((part) => {
      if ((`${current} ${part}`).trim().length > 170 && current) {
        chunks.push(current.trim());
        current = part;
      } else {
        current = `${current} ${part}`.trim();
      }
    });
    if (current) chunks.push(current.trim());
    return chunks.length ? chunks : [clean];
  }

  let speakToken = 0;
  function speak(text, done) {
    if (!text) { if (done) done(); return; }
    if (!HAS_TTS) { if (done) done(); return; }
    const token = ++speakToken;
    const chunks = chunkSpeech(text);
    let index = 0;
    let ended = false;
    const finish = () => {
      if (token !== speakToken || ended) return;
      ended = true;
      if (el.orb) el.orb.classList.remove("is-speaking");
      if (done) done();
    };
    const next = () => {
      if (token !== speakToken) return;
      if (index >= chunks.length) { finish(); return; }
      const chunk = chunks[index++];
      if (el.orb && index === 1) el.orb.classList.add("is-speaking");
      const utter = new SpeechSynthesisUtterance(chunk);
      const code = ttsCode();
      utter.lang = code;
      utter.rate = speechRate();
      utter.pitch = 1;
      utter.volume = 1;
      const voice = pickVoice(code);
      if (voice) {
        utter.voice = voice;
        // If using a fallback (English) voice for non-English text, keep lang set
        // so the browser attempts proper pronunciation
      }
      let moved = false;
      let guard = 0;
      const advance = () => {
        if (moved) return;
        moved = true;
        clearTimeout(guard);
        next();
      };
      // Some builds never fire onend; move on so the conversation cannot stall.
      guard = window.setTimeout(advance, 1500 + chunk.length * 120);
      utter.onend = advance;
      utter.onerror = advance;
      try { window.speechSynthesis.speak(utter); } catch (_) { advance(); }
    };
    try { window.speechSynthesis.cancel(); } catch (_) {}
    if (el.orb) el.orb.classList.remove("is-speaking");
    // Chrome drops an utterance queued in the same tick as cancel().
    window.setTimeout(next, 90);
  }

  function buildRecog() {
    if (!SR) return null;
    const recog = new SR();
    recog.lang = L().asr;
    recog.interimResults = true;
    recog.continuous = false;
    recog.maxAlternatives = 1;

    recog.onstart = () => {
      state.listening = true;
      el.orb.classList.add("is-listening");
      startWave();
      setOrb("listening", "Listening…", "Speak naturally, then pause.");
    };

    recog.onresult = (event) => {
      let interim = "";
      let finalText = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        if (result.isFinal) finalText += result[0].transcript;
        else interim += result[0].transcript;
      }
      const shown = (finalText || interim).trim();
      if (shown) setTranscript(shown, false);
      if (finalText.trim()) {
        state.transcript = finalText.trim();
        handleUtterance(finalText.trim());
      }
    };

    recog.onerror = (event) => {
      state.listening = false;
      stopWave();
      el.orb.classList.remove("is-listening");
      if (event.error === "not-allowed" || event.error === "service-not-allowed") {
        setOrb("idle", "Microphone blocked", "Allow mic access, or use “Type instead”.");
        showTypePanel();
      } else if (event.error === "no-speech") {
        setOrb("idle", "Didn’t catch that", "Tap the mic and try again.");
      } else if (event.error !== "aborted") {
        setOrb("idle", "Voice unavailable", "Use “Type instead” — the flow still works.");
        showTypePanel();
      }
    };

    recog.onend = () => {
      state.listening = false;
      stopWave();
      el.orb.classList.remove("is-listening");
      if (state.mode === "listening") {
        setOrb("idle", "Tap to speak", "Tamil · Hindi · Marathi · English — press Space");
      }
      if (state.handsFree && state.mode === "idle") {
        setTimeout(() => { if (state.handsFree && !state.listening) startListening(); }, 700);
      }
    };
    return recog;
  }

  function startListening(mode) {
    if (!SR) {
      showTypePanel();
      setOrb("idle", "Voice not supported here", "Chrome or Edge supports speech. Use “Type instead”.");
      return;
    }
    if (state.listening) { stopListening(); return; }
    if (el.orb) el.orb.classList.remove("is-speaking");
    if (mode) state.mode = mode;
    else if (state.mode === "idle" || state.mode === "filed") state.mode = "listening";

    try {
      state.recog = buildRecog();
      state.recog.start();
      if (!state.started) {
        state.started = true;
      }
    } catch (_) {
      // start() throws if called too soon after a previous session.
      setTimeout(() => { try { state.recog.start(); } catch (e) { /* ignore */ } }, 260);
    }
  }

  function stopListening() {
    try { state.recog && state.recog.stop(); } catch (_) {}
    state.listening = false;
    stopWave();
    el.orb.classList.remove("is-listening");
  }

  /* ------------------------------------------------------------- waveform */
  const BARS = 44;
  let micStream = null;
  let audioCtx = null;
  let analyser = null;
  let micData = null;

  async function startMic() {
    if (micStream) return true;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return false;
    try {
      micStream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      const Ctx = window.AudioContext || window.webkitAudioContext;
      audioCtx = new Ctx();
      const source = audioCtx.createMediaStreamSource(micStream);
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.72;
      source.connect(analyser);
      micData = new Uint8Array(analyser.frequencyBinCount);
      return true;
    } catch (_) {
      micStream = null;
      analyser = null;
      return false;
    }
  }

  function stopMic() {
    try { if (micStream) micStream.getTracks().forEach((track) => track.stop()); } catch (_) {}
    try { if (audioCtx && audioCtx.state !== "closed") audioCtx.close(); } catch (_) {}
    micStream = null;
    audioCtx = null;
    analyser = null;
    micData = null;
  }

  function buildWave() {
    for (let i = 0; i < BARS; i += 1) {
      const bar = document.createElement("i");
      el.wave.appendChild(bar);
    }
  }

  function startWave() {
    el.wave.classList.add("is-live");
    const bars = Array.from(el.wave.children);
    stopWave(true);
    startMic();
    const tick = () => {
      if (analyser && micData) {
        analyser.getByteFrequencyData(micData);
        bars.forEach((bar, i) => {
          const center = 1 - Math.abs(i - BARS / 2) / (BARS / 2);
          const bin = Math.floor((i / BARS) * (micData.length * 0.55));
          const level = micData[bin] / 255;
          const h = 5 + level * 40 * (0.4 + center * 0.8);
          bar.style.height = `${h.toFixed(1)}px`;
        });
      } else {
        bars.forEach((bar, i) => {
          const center = 1 - Math.abs(i - BARS / 2) / (BARS / 2);
          const h = 6 + Math.random() * 30 * (0.35 + center * 0.9);
          bar.style.height = `${h.toFixed(1)}px`;
        });
      }
      state.waveTimer = window.setTimeout(tick, 80);
    };
    tick();
  }

  function stopWave(keepMic) {
    if (state.waveTimer) { clearTimeout(state.waveTimer); state.waveTimer = null; }
    el.wave.classList.remove("is-live");
    Array.from(el.wave.children).forEach((bar) => { bar.style.height = "4px"; });
    if (!keepMic) stopMic();
  }

  /* -------------------------------------------------------------------- UI */
  function setOrb(mode, title, hint) {
    if (title) el.orbTitle.textContent = title;
    if (hint) el.orbHint.textContent = hint;
    el.orb.setAttribute("aria-label", title || "Start speaking");
    if (mode === "listening") el.orb.classList.add("is-listening");
  }

  function setTranscript(text, empty) {
    el.transcript.textContent = text;
    el.transcript.classList.toggle("is-empty", !!empty);
  }

  function setHint(text) { el.orbHint.textContent = text; }

  function markStep(n) {
    $$("#steps li").forEach((li, i) => {
      li.classList.toggle("is-done", i < n - 1);
      li.classList.toggle("is-active", i === n - 1);
    });
    el.stepCount.textContent = `${n} / 4`;
  }

  function renderExtract(fields) {
    if (!fields) { el.extract.hidden = true; return; }
    el.extract.hidden = false;
    const duration = fields.duration_hours == null
      ? "not stated"
      : fields.duration_hours < 24
        ? `${fields.duration_hours} hours`
        : `${Math.ceil(fields.duration_hours / 24)} days`;
    const facts = [
      { k: "Issue", v: fields.category ? label(fields.category) : "say the issue", missing: !fields.category },
      { k: "Area", v: fields.area || "say the area", missing: !fields.area },
      { k: "Since", v: duration, missing: fields.duration_hours == null },
      { k: "Priority", v: fields.severity === "urgent" ? "Urgent" : "Normal", urgent: fields.severity === "urgent" },
    ];
    const pct = Math.round((fields.confidence || 0) * 100);
    el.extract.innerHTML = `
      <div class="extract-grid">
        ${facts.map((f) => `<span class="fact ${f.missing ? "is-missing" : ""} ${f.urgent ? "is-urgent" : ""}">
          ${f.k}: <b>${escapeHtml(f.v)}</b></span>`).join("")}
      </div>
      <div class="confidence">
        <span>Confidence</span>
        <span class="confidence-bar"><i style="width:${pct}%"></i></span>
        <span>${pct}%</span>
      </div>`;
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }

  function statusClass(status) {
    if (status === "resolved") return "is-resolved";
    if (status === "assigned" || status === "in_progress") return "is-progress";
    return "";
  }

  function renderTicket(ticket, sms, cluster) {
    if (!ticket) return;
    state.ticket = ticket;
    el.ticketCard.hidden = false;
    el.ticketRef.textContent = ticket.ref;
    el.ticketStatus.textContent = ticket.status_label || ticket.status;
    el.ticketStatus.className = `status-chip ${statusClass(ticket.status)}`;
    el.ticketCategory.textContent = ticket.category_label || ticket.category;
    el.ticketArea.textContent = ticket.area;
    el.ticketDue.textContent = (ticket.due_at || "").slice(0, 10);
    el.ticketSeverity.textContent = ticket.severity === "urgent" ? "Urgent" : "Normal";
    if (sms) el.ticketSms.textContent = sms;
    if (el.shareTicket) {
      const text = `BolNagar complaint ${ticket.ref} — ${ticket.category_label || ticket.category}, ${ticket.area}. Status: ${ticket.status_label || ticket.status}. Due: ${(ticket.due_at || "").slice(0, 10)}.`;
      el.shareTicket.href = `https://wa.me/?text=${encodeURIComponent(text)}`;
    }
    if (cluster) {
      el.ticketCluster.hidden = false;
      el.ticketClusterText.textContent = cluster;
    } else if (cluster === null) {
      el.ticketCluster.hidden = true;
    }
    updateSla();
    el.ticketCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function updateSla() {
    if (!state.ticket || !state.ticket.due_at) return;
    const due = new Date(state.ticket.due_at).getTime();
    const diff = due - Date.now();
    const hours = Math.abs(diff) / 36e5;
    let text;
    if (state.ticket.status === "resolved") {
      text = "Resolved. Say this number any time to hear the record.";
    } else if (diff < 0) {
      text = `SLA overdue by ${hours < 24 ? `${Math.round(hours)}h` : `${Math.round(hours / 24)}d`} — say this number to escalate.`;
    } else if (hours < 1) {
      text = `Due in ${Math.max(1, Math.round(hours * 60))} minutes · say this number for status.`;
    } else if (hours < 48) {
      text = `Due in ${Math.round(hours)} hours · say this number for status.`;
    } else {
      text = `Due in ${Math.round(hours / 24)} days · say this number for status.`;
    }
    el.ticketSla.textContent = text;
    el.ticketSla.classList.toggle("is-late", diff < 0 && state.ticket.status !== "resolved");
  }

  /* ---------------------------------------------------------------- intents */
  function detectIntent(text) {
    const t = text.toLowerCase().trim();
    const words = t.split(/\s+/);
    const short = words.length <= 6;

    if (/(^|\s)(tamil|தமிழ்)(\s|$)/.test(t)) return { type: "lang", lang: "ta" };
    if (/(^|\s)(hindi|हिंदी)(\s|$)/.test(t)) return { type: "lang", lang: "hi" };
    if (/(^|\s)(marathi|मराठी)(\s|$)/.test(t)) return { type: "lang", lang: "mr" };
    if (/(^|\s)(english)(\s|$)/.test(t)) return { type: "lang", lang: "en" };

    if (/(admin|dashboard)/.test(t)) return { type: "admin" };
    if (short && /(status|track|check|நிலை|स्थिति|स्थिती)/.test(t)) return { type: "status" };
    if (short && /(cancel|stop|reset|वेगळे|रद्द|வேண்டாம்)/.test(t)) return { type: "cancel" };
    if (short && /(file|new complaint|complaint|report|புகார்|शिकायत|तक्रार)/.test(t)) return { type: "file" };
    return { type: "complaint" };
  }

  function guessCategory(text) {
    const t = text.toLowerCase();
    let best = null;
    let bestScore = 0;
    Object.entries(CATEGORY_WORDS).forEach(([cat, words]) => {
      let score = 0;
      words.forEach((w) => { if (t.includes(w)) score += w.length; });
      if (score > bestScore) { bestScore = score; best = cat; }
    });
    return best;
  }

  /* ------------------------------------------------------------ main router */
  async function handleUtterance(text) {
    setTranscript(text, false);

    if (state.mode === "confirm") return handleConfirm(text);
    if (state.mode === "status_ask") return handleStatus(text);
    if (state.mode === "category_ask") return handleCategoryAnswer(text);
    if (state.mode === "area_ask") return handleAreaAnswer(text);

    const intent = detectIntent(text);
    if (intent.type === "lang") return setLanguage(intent.lang, true);
    if (intent.type === "admin") { speak("Opening the admin dashboard."); setTimeout(() => { window.location.href = "/admin"; }, 700); return; }
    if (intent.type === "cancel") {
      resetFlow();
      speak(P("cancelled"));
      return;
    }
    if (intent.type === "status") {
      state.mode = "status_ask";
      markStep(4);
      speak(P("ask_ref"), () => { if (!state.handsFree) startListening("status_ask"); });
      if (state.handsFree) setTimeout(() => startListening("status_ask"), 900);
      return;
    }
    if (intent.type === "file") {
      setOrb("idle", "Tell me the problem", "Speak freely — area, issue and how long.");
      speak(P("greeting"), () => { startListening("listening"); });
      return;
    }
    return runParse(text);
  }

  async function runParse(text) {
    state.mode = "parsing";
    state.transcript = text;
    state.channel = "voice";
    setOrb("idle", "Understanding…", "Reading the issue, area and duration.");
    try {
      const res = await api("/api/parse", { transcript: text, language: state.lang });
      state.fields = res.fields;
      renderExtract(res.fields);

      if (res.fields.category && res.fields.area) {
        state.mode = "confirm";
        markStep(2);
        el.primary.disabled = false;
        el.primary.innerHTML = "&#10003;&nbsp; Confirm &amp; file";
        setOrb("idle", "Does this look right?", "Say “yes”, or tap Confirm & file.");
        speak(res.reply + " " + P("yes_no"), () => {
          if (state.handsFree) startListening("confirm");
        });
        if (state.handsFree) setTimeout(() => startListening("confirm"), 400);
      } else if (!res.fields.category) {
        state.mode = "category_ask";
        el.primary.disabled = true;
        setOrb("idle", "Which issue is it?", "Water · electricity · streetlight · road · garbage · drainage");
        speak(res.reply, () => { if (state.handsFree) startListening("category_ask"); });
        if (state.handsFree) setTimeout(() => startListening("category_ask"), 400);
      } else {
        state.mode = "area_ask";
        el.primary.disabled = true;
        setOrb("idle", "Which area?", "Say the street, ward or nearest landmark.");
        speak(res.reply, () => { if (state.handsFree) startListening("area_ask"); });
        if (state.handsFree) setTimeout(() => startListening("area_ask"), 400);
      }
    } catch (err) {
      state.mode = "idle";
      setOrb("idle", "Could not reach the server", "Check the app is running, then try again.");
    }
  }

  async function handleCategoryAnswer(text) {
    const cat = guessCategory(text);
    if (!cat) {
      speak(P("ask_category") || "Water, electricity, streetlight, road, garbage or drainage?");
      if (state.handsFree) setTimeout(() => startListening("category_ask"), 500);
      return;
    }
    const merged = `${state.transcript} ${cat}`;
    state.transcript = merged;
    state.mode = "parsing";
    await runParse(merged);
  }

  async function handleAreaAnswer(text) {
    const area = text.replace(/^(it is|it's|in|at|near)\s+/i, "").trim();
    const merged = `${state.transcript} in ${area}`;
    state.transcript = merged;
    state.mode = "parsing";
    await runParse(merged);
  }

  function handleConfirm(text) {
    const t = text.toLowerCase();
    if (YES.some((w) => t.includes(w))) { return fileComplaint(); }
    if (NO.some((w) => t.includes(w))) {
      state.mode = "listening";
      state.fields = null;
      renderExtract(null);
      el.primary.disabled = true;
      setOrb("idle", "Speak again", "Say the complaint once more.");
      speak(P("greeting"), () => startListening("listening"));
      return;
    }
    speak(P("yes_no"), () => { if (state.handsFree) startListening("confirm"); });
  }

  async function fileComplaint() {
    if (!state.fields || !state.fields.category || !state.fields.area) return;
    state.mode = "filing";
    el.primary.disabled = true;
    setOrb("idle", "Filing your ticket…", "Creating the reference and the SMS.");
    const body = {
      transcript: state.transcript,
      language: state.lang,
      category: state.fields.category,
      area: state.fields.area,
      duration_hours: state.fields.duration_hours,
      severity: state.fields.severity,
      channel: state.channel,
    };
    try {
      const res = await api("/api/complaints", body);
      renderTicket(res.ticket, res.sms, res.cluster);
      markStep(3);
      state.mode = "filed";
      setOrb("idle", `Filed ${res.ticket.ref}`, "Say “status” any time to hear an update.");
      el.primary.disabled = true;
      el.primary.innerHTML = "&#10003;&nbsp; Filed";
      el.secondary.textContent = "File another";
      speak(res.reply + (state.handsFree ? " " + P("filed_followup") : ""), () => {
        if (state.handsFree) setTimeout(() => startListening("idle"), 400);
      });
      el.trackInput.value = res.ticket.ref;
    } catch (err) {
      queueOffline(body);
      state.mode = "idle";
      setOrb("idle", "Saved offline", "No network. It will be sent when you’re back online.");
      speak(P("offline"));
    }
  }

  function queueOffline(body) {
    try {
      const queue = JSON.parse(localStorage.getItem("bn.queue") || "[]");
      queue.push(body);
      localStorage.setItem("bn.queue", JSON.stringify(queue));
    } catch (_) {}
  }

  async function flushQueue() {
    let queue = [];
    try { queue = JSON.parse(localStorage.getItem("bn.queue") || "[]"); } catch (_) { return; }
    if (!queue.length) return;
    const remaining = [];
    for (const body of queue) {
      try { await api("/api/complaints", body); } catch (_) { remaining.push(body); }
    }
    localStorage.setItem("bn.queue", JSON.stringify(remaining));
  }

  /* ----------------------------------------------------------------- status */
  async function handleStatus(text) {
    const q = text.trim();
    if (!q) return;
    await lookup(q);
  }

  async function lookup(q) {
    el.trackReply.textContent = "Looking up…";
    el.trackReply.classList.remove("is-error");
    try {
      const res = await api(`/api/lookup?q=${encodeURIComponent(q)}&language=${state.lang}`);
      if (res.ticket) {
        renderTicket(res.ticket, null, null);
        markStep(4);
        state.mode = "filed";
        el.trackReply.textContent = res.reply;
        el.trackInput.value = res.ticket.ref;
        speak(res.reply);
      } else {
        el.trackReply.textContent = res.reply || P("no_match");
        speak(res.reply || P("no_match"));
      }
    } catch (err) {
      el.trackReply.textContent = err.message;
      el.trackReply.classList.add("is-error");
      speak(err.status === 404 ? P("no_match") : "I could not reach the server.");
    }
  }

  /* ------------------------------------------------------------------ reset */
  function resetFlow() {
    state.mode = "idle";
    state.fields = null;
    state.transcript = "";
    state.channel = "voice";
    renderExtract(null);
    setTranscript("", true);
    el.primary.disabled = true;
    el.primary.innerHTML = "&#10003;&nbsp; Confirm &amp; file";
    el.secondary.textContent = "Speak again";
    el.ticketCluster.hidden = true;
    el.ticketSla.textContent = "Say this number any time to hear the status.";
    markStep(1);
    setOrb("idle", "Tap to speak", "Tamil · Hindi · Marathi · English — press Space");
    el.trackReply.textContent = "";
  }

  /* -------------------------------------------------------------- language */
  function setLanguage(lang, announce) {
    if (!state.meta || !state.meta.languages[lang]) return;
    state.lang = lang;
    localStorage.setItem("bn.lang", lang);
    $$(".lang").forEach((b) => b.classList.toggle("is-active", b.dataset.lang === lang));
    if (state.recog) { try { state.recog.abort(); } catch (_) {} }
    renderSamples();
    fillVoiceSelect();
    if (announce) speak(P("switch") || "Language changed.");
  }

  function renderLangs() {
    el.langs.innerHTML = "";
    Object.entries(state.meta.languages).forEach(([code, info]) => {
      const btn = document.createElement("button");
      btn.className = "lang" + (code === state.lang ? " is-active" : "");
      btn.dataset.lang = code;
      btn.type = "button";
      btn.textContent = info.native;
      btn.title = info.label;
      btn.addEventListener("click", () => setLanguage(code, true));
      el.langs.appendChild(btn);
    });
  }

  function renderSamples() {
    el.samples.innerHTML = "";
    (SAMPLES[state.lang] || SAMPLES.en).forEach((text) => {
      const btn = document.createElement("button");
      btn.className = "sample";
      btn.type = "button";
      btn.textContent = `“${text}”`;
      btn.addEventListener("click", () => {
        state.channel = "text";
        setTranscript(text, false);
        runParse(text);
      });
      el.samples.appendChild(btn);
    });
  }

  function showTypePanel() {
    el.typePanel.hidden = false;
    el.typeInput.focus();
  }

  /* ------------------------------------------------------------------ boot */
  async function boot() {
    buildWave();
    stopWave();
    try {
      state.meta = await api("/api/meta");
    } catch (_) {
      state.meta = {
        languages: { en: { label: "English", native: "English", tts: "en-IN", asr: "en-IN" } },
        category_labels: { en: {} },
        phrases: { en: {} },
      };
    }
    renderLangs();
    renderSamples();
    markStep(1);

    el.orb.addEventListener("click", () => {
      if (state.listening) { stopListening(); return; }
      if (!state.started) { speak(P("greeting")); }
      state.mode = "listening";
      startListening("listening");
    });

    el.primary.addEventListener("click", () => fileComplaint());

    el.secondary.addEventListener("click", () => {
      const wasFiled = state.mode === "filed";
      resetFlow();
      if (wasFiled) setOrb("idle", "Tap to speak", "Tell me the next complaint.");
      setTimeout(() => { state.mode = "listening"; startListening("listening"); }, 120);
    });

    el.typeBtn.addEventListener("click", () => {
      el.typePanel.hidden = !el.typePanel.hidden;
      if (!el.typePanel.hidden) el.typeInput.focus();
    });

    el.typeSubmit.addEventListener("click", () => {
      const text = el.typeInput.value.trim();
      if (!text) return;
      state.channel = "text";
      setTranscript(text, false);
      runParse(text);
    });

    el.handsFree.addEventListener("click", () => {
      state.handsFree = !state.handsFree;
      el.handsFree.setAttribute("aria-pressed", String(state.handsFree));
      el.handsFree.innerHTML = `<span class="chip-dot"></span> Hands-free: ${state.handsFree ? "on" : "off"}`;
      if (state.handsFree) {
        speak(P("greeting"), () => startListening("listening"));
      } else {
        stopListening();
        setOrb("idle", "Tap to speak", "Hands-free is off.");
      }
    });

    el.trackBtn.addEventListener("click", () => {
      const q = el.trackInput.value.trim();
      if (q) lookup(q);
    });
    el.trackInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") { const q = el.trackInput.value.trim(); if (q) lookup(q); }
    });

    el.trackVoice.addEventListener("click", () => {
      state.mode = "status_ask";
      markStep(4);
      speak(P("ask_ref"), () => startListening("status_ask"));
    });

    el.ticketSpeak.addEventListener("click", () => {
      if (state.ticket) {
        speak(`${state.ticket.category_label}, ${state.ticket.area}. Status ${state.ticket.status_label}. Reference ${state.ticket.ref}.`);
      }
    });

    el.copyReceipt.addEventListener("click", copyReceipt);
    el.voiceTest.addEventListener("click", () => speak(P("voice_sample")));
    el.voiceSelect.addEventListener("change", () => {
      const base = L().tts.split("-")[0].toLowerCase();
      localStorage.setItem(`bn.voice.${base}`, el.voiceSelect.value);
      speak(P("voice_sample"));
    });
    loadVoices();
    window.setTimeout(loadVoices, 500);
    window.setTimeout(loadVoices, 1600);
    initTilt();
    initHeroParallax();
    setInterval(updateSla, 30000);
    window.addEventListener("pagehide", stopMic);

    document.addEventListener("keydown", (e) => {
      const tag = (e.target.tagName || "").toLowerCase();
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (e.code === "Space") {
        e.preventDefault();
        if (state.listening) stopListening();
        else { state.mode = "listening"; startListening("listening"); }
      }
      if (e.key === "Escape") { stopListening(); resetFlow(); }
    });

    window.addEventListener("online", flushQueue);
    flushQueue();

    if (!SR) {
      setHint("This browser has no speech recognition — use “Type instead”.");
    }
  }

  /* ------------------------------------------------------------------ depth */
  function initTilt() {
    if (window.matchMedia && window.matchMedia("(hover: none)").matches) return;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    $$("[data-tilt]").forEach((card) => {
      const strength = Number(card.dataset.tilt) || 3;
      card.addEventListener("pointermove", (event) => {
        const rect = card.getBoundingClientRect();
        const px = (event.clientX - rect.left) / rect.width - 0.5;
        const py = (event.clientY - rect.top) / rect.height - 0.5;
        card.classList.add("is-tilting");
        card.style.transform =
          `perspective(1200px) rotateX(${(-py * strength).toFixed(2)}deg) ` +
          `rotateY(${(px * strength).toFixed(2)}deg) translateZ(0)`;
      });
      card.addEventListener("pointerleave", () => {
        card.classList.remove("is-tilting");
        card.style.transform = "";
      });
    });
  }

  function initHeroParallax() {
    const visual = $("#heroVisual");
    const stack = $("#paperStack");
    if (!visual || !stack) return;
    if (window.matchMedia && window.matchMedia("(hover: none)").matches) return;
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    visual.addEventListener("pointermove", (event) => {
      const rect = visual.getBoundingClientRect();
      const px = (event.clientX - rect.left) / rect.width - 0.5;
      const py = (event.clientY - rect.top) / rect.height - 0.5;
      stack.style.transform =
        `rotateX(${(-py * 8).toFixed(2)}deg) rotateY(${(px * 10).toFixed(2)}deg)`;
    });
    visual.addEventListener("pointerleave", () => { stack.style.transform = ""; });
  }

  async function copyReceipt() {
    if (!state.ticket) return;
    const t = state.ticket;
    const text = [
      `BolNagar complaint ${t.ref}`,
      `Issue: ${t.category_label || t.category}`,
      `Area: ${t.area}`,
      `Priority: ${t.severity === "urgent" ? "Urgent" : "Normal"}`,
      `Filed: ${(t.created_at || "").slice(0, 10)}`,
      `Due: ${(t.due_at || "").slice(0, 10)}`,
      `Status: ${t.status_label || t.status}`,
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
    } catch (_) {
      const area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      try { document.execCommand("copy"); } catch (e) { /* ignore */ }
      area.remove();
    }
    const original = el.copyReceipt.innerHTML;
    el.copyReceipt.textContent = "Copied ✓";
    setTimeout(() => { el.copyReceipt.innerHTML = original; }, 1600);
  }

  document.addEventListener("DOMContentLoaded", boot);
})();
