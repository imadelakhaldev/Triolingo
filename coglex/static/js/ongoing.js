/**
 * ongoing.js — Triolingo Realtime Voice Call Handler
 * Connects to the Gemini Live Audio proxy via WebSocket and manages
 * microphone capture, audio playback, UI state, and call lifecycle.
 *
 * iOS strategy:
 *  - getUserMedia and AudioContext.resume() must be called inside a real user
 *    gesture. ws.onopen is a network callback — iOS silently rejects both.
 *  - On iOS we start muted and gate the entire connection behind the mute
 *    button tap. That tap IS a genuine gesture, so permission + audio context
 *    priming happen reliably there before the WebSocket is even opened.
 *  - On all other platforms the existing behaviour is preserved: connect
 *    immediately on page load, mic live from the start.
 *
 * TODO: add speech/transcript visualisation for incoming AI speech
 */

(function () {
  "use strict";

  // ─── SVG Icons ────────────────────────────────────────────────────────────

  const SVG_MIC_ON = `<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" fill="none" stroke-linecap="round" stroke-linejoin="round" class="icon icon-tabler icon-tabler-microphone m-0">
    <path stroke="none" d="M0 0h24v24H0z" fill="none"></path>
    <path d="M9 2m0 3a3 3 0 0 1 3 -3h0a3 3 0 0 1 3 3v5a3 3 0 0 1 -3 3h0a3 3 0 0 1 -3 -3z"></path>
    <path d="M5 10a7 7 0 0 0 14 0"></path>
    <path d="M8 21l8 0"></path>
    <path d="M12 17l0 4"></path>
  </svg>`;

  const SVG_MIC_OFF = `<svg xmlns="http://www.w3.org/2000/svg" width="1em" height="1em" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" fill="none" stroke-linecap="round" stroke-linejoin="round" class="icon icon-tabler icon-tabler-microphone-off m-0">
    <path stroke="none" d="M0 0h24v24H0z" fill="none"></path>
    <path d="M3 3l18 18"></path>
    <path d="M9 5a3 3 0 0 1 6 0v5a3 3 0 0 1 -.13 .874m-2 2a3 3 0 0 1 -3.87 -2.872v-1"></path>
    <path d="M5 10a7 7 0 0 0 10.846 5.85m2 -2a6.967 6.967 0 0 0 1.152 -3.85"></path>
    <path d="M8 21l8 0"></path>
    <path d="M12 17l0 4"></path>
  </svg>`;

  // ─── DOM References ───────────────────────────────────────────────────────

  const mainDiv        = document.getElementById("main-div");
  const aftercallDiv   = document.getElementById("aftercall-div");
  const statusSpan     = document.getElementById("status-span");
  const timerSpan      = document.getElementById("timer-span");
  const muteBtn        = document.getElementById("mute-btn");
  const avatarSpan     = document.getElementById("avatar-span");
  const failureSection = document.getElementById("failure-section");
  const successSection = document.getElementById("success-section");
  const experienceSpan = document.getElementById("experience-span");
  const completionSpan = document.getElementById("completion-span");
  const iosMicHint     = document.getElementById("ios-mic-hint");

  // ─── State ────────────────────────────────────────────────────────────────

  // Covers iPhone, iPod, pre-iOS-13 iPad, and iOS-13+ iPad (which lies and
  // reports itself as MacIntel but has maxTouchPoints > 1).
  // 'ontouchend' in document is the key differentiator: true on iOS Safari,
  // false on macOS Safari even with a Magic Trackpad (which also has
  // maxTouchPoints > 1, causing false positives without this extra check).
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
                (navigator.platform === "MacIntel" &&
                 navigator.maxTouchPoints > 1 &&
                 "ontouchend" in document);

  // On iOS the call only starts when the user taps the mute button (a real
  // user gesture). iosReady flips to true at that point.
  let iosReady = !isIOS;

  let isMuted       = isIOS;  // iOS: start muted (tap-to-start); others: live
  let callEnded     = false;
  let timerInterval = null;
  let timerSeconds  = 0;

  // Pending scores from toolCall — applied when server actually closes
  let pendingExperience = null;
  let pendingCompletion = null;

  // WebSocket
  let ws = null;

  // Audio
  let inputAudioContext  = null;
  let outputAudioContext = null;
  let mediaStream        = null;
  let audioProcessor     = null;
  let activeSources      = [];
  let nextPlayTime       = 0;

  // Worklet wiring guard — wireWorklet() is idempotent, safe to call from
  // both ws.onopen and the iOS mute-button tap path.
  let micWired = false;

  // Avatar pulse
  let analyser    = null;
  let pulseRafId  = null;
  let smoothedRms = 0;
  let targetRms   = 0;

  const CHUNK_MS           = 40;
  const INPUT_SAMPLE_RATE  = 16000;
  const OUTPUT_SAMPLE_RATE = 24000;

  // ─── WebSocket URL ────────────────────────────────────────────────────────

  /**
   * Derive the WebSocket stream URL from the current page URL.
   * Page:   http://localhost:5000/platform/<level>/<unit>/<lesson>/
   * Socket: ws://localhost:5000/stream/<level>/<unit>/<lesson>
   */
  function buildWsUrl() {
    const loc      = window.location;
    const protocol = loc.protocol === "https:" ? "wss:" : "ws:";
    const match    = loc.pathname.match(/\/platform\/([^/]+)\/([^/]+)\/([^/]+)/);
    if (!match) {
      console.error("Could not parse level/unit/lesson from URL:", loc.pathname);
      return null;
    }
    const [, level, unit, lesson] = match;
    return `${protocol}//${loc.host}/stream/${level}/${unit}/${lesson}/`;
  }

  // ─── Status Badge ─────────────────────────────────────────────────────────

  const STATUS = { CONNECTING: 0, CONNECTED: 1, DISCONNECTED: 2 };

  function setStatus(state) {
    const spans = statusSpan.querySelectorAll("span");
    spans.forEach((s, i) => s.classList.toggle("d-none", i !== state));

    statusSpan.classList.remove("status-warning", "status-green", "status-red");
    if (state === STATUS.CONNECTING)   statusSpan.classList.add("status-warning");
    if (state === STATUS.CONNECTED)    statusSpan.classList.add("status-green");
    if (state === STATUS.DISCONNECTED) statusSpan.classList.add("status-red");
  }

  // ─── Timer (countdown) ────────────────────────────────────────────────────

  /** Read the MM:SS value already rendered in the DOM, e.g. "05:00" → 300 */
  function readInitialSeconds() {
    const parts = timerSpan.textContent.trim().split(":");
    if (parts.length === 2) {
      return parseInt(parts[0], 10) * 60 + parseInt(parts[1], 10);
    }
    return 300; // fallback: 5 minutes
  }

  function startTimer() {
    timerSeconds = readInitialSeconds();
    timerInterval = setInterval(() => {
      timerSeconds--;
      // Clamp display at 00:00 but let the call keep running past zero
      const display = Math.max(0, timerSeconds);
      const m = String(Math.floor(display / 60)).padStart(2, "0");
      const s = String(display % 60).padStart(2, "0");
      timerSpan.textContent = `${m}:${s}`;
    }, 1000);
  }

  function stopTimer() {
    if (timerInterval) {
      clearInterval(timerInterval);
      timerInterval = null;
    }
  }

  // ─── Mute Button ──────────────────────────────────────────────────────────

  function updateMuteButton() {
    muteBtn.innerHTML = isMuted ? SVG_MIC_OFF : SVG_MIC_ON;
    muteBtn.setAttribute("title", isMuted ? "Unmute microphone" : "Mute microphone");
  }

  muteBtn.addEventListener("click", async () => {
    if (!iosReady) {
      // ── iOS first tap: prime the entire audio pipeline ──────────────────
      // We are guaranteed to be inside a real user gesture here, so both
      // AudioContext.resume() and getUserMedia() will work on iOS.

      if (iosMicHint) iosMicHint.classList.add("d-none");

      createAudioContexts();
      await resumeAudioContexts();

      try {
        mediaStream = await navigator.mediaDevices.getUserMedia({
          audio: { channelCount: 1, echoCancellation: true },
        });
      } catch (err) {
        // Permission denied or hardware unavailable — put the hint back so
        // the user can try again (e.g. after granting permission in Settings).
        console.error("Microphone permission denied:", err.name);
        if (iosMicHint) iosMicHint.classList.remove("d-none");
        return;
      }

      iosReady = true;
      // Connect now — ws.onopen will call setupAudio() which will find
      // mediaStream already set and jump straight to wireWorklet().
      connect();
      // Do not toggle isMuted here; ws.onopen sets isMuted=false on connect.
      return;
    }

    // ── Normal mute toggle ────────────────────────────────────────────────
    isMuted = !isMuted;
    updateMuteButton();
  });

  // ─── After-Call Screen ────────────────────────────────────────────────────

  function showAfterCall(experience, completion) {
    stopTimer();

    const isSuccess = (completion ?? 0) >= 50;

    failureSection.classList.toggle("d-none", isSuccess);
    successSection.classList.toggle("d-none", !isSuccess);

    const expEl = experienceSpan.querySelector("span");
    if (expEl) expEl.textContent = experience ?? "—";

    const compEl = completionSpan.querySelector("span");
    if (compEl) compEl.textContent = (completion != null) ? `${completion}%` : "—";

    completionSpan.classList.remove("text-danger", "text-success");
    completionSpan.classList.add(isSuccess ? "text-success" : "text-danger");

    const continueBtn = document.getElementById("continue-btn");
    if (continueBtn) {
      continueBtn.classList.remove("btn-secondary", "btn-success");
      continueBtn.classList.add(isSuccess ? "btn-success" : "btn-secondary");
    }

    mainDiv.classList.add("d-none");
    aftercallDiv.classList.remove("d-none");
  }

  // ─── Avatar Pulse ─────────────────────────────────────────────────────────

  function startPulse() {
    if (pulseRafId || !avatarSpan) return;

    const analyserBuf = analyser ? new Uint8Array(analyser.fftSize) : null;

    function tick() {
      pulseRafId = requestAnimationFrame(tick);

      let analyserRms = 0;
      if (analyser && analyserBuf) {
        analyser.getByteTimeDomainData(analyserBuf);
        let sum = 0;
        for (let i = 0; i < analyserBuf.length; i++) {
          const v = (analyserBuf[i] - 128) / 128;
          sum += v * v;
        }
        analyserRms = Math.sqrt(sum / analyserBuf.length);
      }

      targetRms *= 0.82;

      const effectiveRms = Math.max(analyserRms, targetRms);
      smoothedRms += 0.55 * (effectiveRms - smoothedRms);

      if (smoothedRms < 0.001 && effectiveRms < 0.001 && activeSources.length === 0) {
        stopPulse();
        return;
      }

      const scale = 1 + smoothedRms * 0.20;
      avatarSpan.style.transform = `scale(${scale.toFixed(4)})`;
    }

    tick();
  }

  function stopPulse() {
    if (pulseRafId) {
      cancelAnimationFrame(pulseRafId);
      pulseRafId = null;
    }
    smoothedRms = 0;
    targetRms   = 0;
    if (avatarSpan) avatarSpan.style.transform = "";
  }

  // ─── Audio Context Helpers ────────────────────────────────────────────────

  /** Create output + input AudioContexts if not already created. */
  function createAudioContexts() {
    if (!outputAudioContext) {
      outputAudioContext = new (window.AudioContext || window.webkitAudioContext)(
        { sampleRate: OUTPUT_SAMPLE_RATE }
      );
      analyser = outputAudioContext.createAnalyser();
      analyser.fftSize               = 512;
      analyser.smoothingTimeConstant = 0;
      analyser.connect(outputAudioContext.destination);
    }
    if (!inputAudioContext) {
      inputAudioContext = new (window.AudioContext || window.webkitAudioContext)(
        { sampleRate: INPUT_SAMPLE_RATE }
      );
    }
  }

  /** Resume any suspended AudioContexts. */
  async function resumeAudioContexts() {
    const toResume = [outputAudioContext, inputAudioContext].filter(
      (ctx) => ctx && ctx.state === "suspended"
    );
    if (toResume.length) {
      await Promise.all(toResume.map((ctx) => ctx.resume()));
    }
  }

  /**
   * Wire mediaStream into the AudioWorklet.
   * Idempotent — guarded by micWired, safe to call from multiple paths.
   */
  async function wireWorklet() {
    if (micWired || !mediaStream || !inputAudioContext) return;
    micWired = true;

    try {
      const source = inputAudioContext.createMediaStreamSource(mediaStream);

      const workletCode = `
        class PCMProcessor extends AudioWorkletProcessor {
          constructor(options) {
            super();
            this.bufferSize = options.processorOptions.chunkSize || 640;
            this.buffer = new Int16Array(this.bufferSize);
            this.offset = 0;
            this.port.onmessage = (e) => {
              if (e.data.chunkSize) {
                this.bufferSize = e.data.chunkSize;
                this.buffer = new Int16Array(this.bufferSize);
                this.offset = 0;
              }
            };
          }
          process(inputs) {
            const channel = inputs[0] && inputs[0][0];
            if (channel) {
              for (let i = 0; i < channel.length; i++) {
                const s = Math.max(-1, Math.min(1, channel[i]));
                this.buffer[this.offset++] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                if (this.offset >= this.bufferSize) {
                  this.port.postMessage(this.buffer.slice().buffer);
                  this.offset = 0;
                }
              }
            }
            return true;
          }
        }
        registerProcessor("pcm-processor", PCMProcessor);
      `;

      const blob    = new Blob([workletCode], { type: "application/javascript" });
      const blobUrl = URL.createObjectURL(blob);
      await inputAudioContext.audioWorklet.addModule(blobUrl);
      URL.revokeObjectURL(blobUrl);

      const initialFrames = Math.floor(CHUNK_MS * (INPUT_SAMPLE_RATE / 1000));

      audioProcessor = new AudioWorkletNode(inputAudioContext, "pcm-processor", {
        processorOptions: { chunkSize: initialFrames },
      });

      audioProcessor.port.onmessage = (e) => {
        if (isMuted || !ws || ws.readyState !== WebSocket.OPEN) return;

        const bytes = new Uint8Array(e.data);
        let binary = "";
        for (let i = 0; i < bytes.byteLength; i++) binary += String.fromCharCode(bytes[i]);
        const base64 = window.btoa(binary);

        ws.send(JSON.stringify({
          realtimeInput: {
            audio: { mimeType: `audio/pcm;rate=${INPUT_SAMPLE_RATE}`, data: base64 },
          },
        }));
      };

      source.connect(audioProcessor);
    } catch (err) {
      micWired = false; // allow retry
      console.error("Worklet wiring failed:", err);
    }
  }

  // ─── Audio Setup (called from ws.onopen) ──────────────────────────────────

  /**
   * Called from ws.onopen. On non-iOS this does the full setup. On iOS,
   * createAudioContexts/resumeAudioContexts/getUserMedia have already been
   * called inside the mute-button tap gesture, so this just wires the worklet.
   */
  async function setupAudio() {
    createAudioContexts();
    await resumeAudioContexts();

    if (!mediaStream) {
      try {
        // sampleRate intentionally omitted — iOS ignores/rejects it.
        // inputAudioContext is already at INPUT_SAMPLE_RATE; browser resamples.
        mediaStream = await navigator.mediaDevices.getUserMedia({
          audio: { channelCount: 1, echoCancellation: true },
        });
      } catch (err) {
        console.error("Microphone setup failed:", err);
        return;
      }
    }

    await wireWorklet();
  }

  // ─── Audio Playback ───────────────────────────────────────────────────────

  function playAudio(base64Data) {
    if (!outputAudioContext) return;

    const binary = window.atob(base64Data);
    const bytes  = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);

    const int16   = new Int16Array(bytes.buffer);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768;

    const buffer = outputAudioContext.createBuffer(1, float32.length, OUTPUT_SAMPLE_RATE);
    buffer.getChannelData(0).set(float32);

    // Drive avatar pulse from raw PCM amplitude (before scheduling)
    let sumSq = 0;
    for (let i = 0; i < float32.length; i++) sumSq += float32[i] * float32[i];
    const chunkRms = Math.sqrt(sumSq / float32.length);
    if (chunkRms > targetRms) targetRms = chunkRms;
    startPulse();

    const source = outputAudioContext.createBufferSource();
    source.buffer = buffer;
    source.connect(analyser);

    const now = outputAudioContext.currentTime;
    if (nextPlayTime < now) nextPlayTime = now;

    source.start(nextPlayTime);
    nextPlayTime += buffer.duration;

    activeSources.push(source);
    source.onended = () => {
      activeSources = activeSources.filter((s) => s !== source);
    };
  }

  function stopAudio() {
    activeSources.forEach((s) => { try { s.stop(); } catch (_) {} });
    activeSources = [];
    if (outputAudioContext) nextPlayTime = outputAudioContext.currentTime;
    stopPulse();
  }

  // ─── WebSocket ────────────────────────────────────────────────────────────

  function connect() {
    const url = buildWsUrl();
    if (!url) return;

    setStatus(STATUS.CONNECTING);

    ws = new WebSocket(url);

    ws.onopen = async () => {
      setStatus(STATUS.CONNECTED);
      startTimer();
      isMuted = false;
      updateMuteButton();
      await setupAudio();
    };

    ws.onmessage = (event) => {
      let data;
      try {
        data = JSON.parse(event.data);
      } catch (e) {
        console.warn("Non-JSON WS frame received:", event.data);
        return;
      }

      if (data.setupComplete !== undefined) {
        console.log("Session setup complete.");
        return;
      }

      // Tool call — store scores, let server close the connection itself.
      if (data.toolCall && Array.isArray(data.toolCall.functionCalls)) {
        data.toolCall.functionCalls.forEach((fn) => {
          if (fn.name === "submit_scores") {
            pendingExperience = fn.args?.experience ?? null;
            pendingCompletion = fn.args?.completion ?? null;
          }
        });
        return;
      }

      if (data.serverContent) {
        const sc = data.serverContent;

        if (sc.interrupted) {
          stopAudio();
          return;
        }

        if (sc.modelTurn && Array.isArray(sc.modelTurn.parts)) {
          sc.modelTurn.parts.forEach((part) => {
            if (
              part.inlineData &&
              part.inlineData.mimeType &&
              part.inlineData.mimeType.startsWith("audio/pcm") &&
              part.inlineData.data
            ) {
              playAudio(part.inlineData.data);
            }
          });
        }
      }
    };

    ws.onclose = () => {
      setStatus(STATUS.DISCONNECTED);
      stopTimer();
      stopAudio();
      ws = null;
      handleCallEnd(pendingExperience, pendingCompletion);
    };

    ws.onerror = (err) => {
      console.error("WebSocket error:", err);
    };
  }

  // ─── Call End ─────────────────────────────────────────────────────────────

  function handleCallEnd(experience, completion) {
    if (callEnded) return;
    callEnded = true;

    isMuted = true;
    stopMicTracks();
    stopAudio();
    showAfterCall(experience, completion);
  }

  // ─── Mic Track Cleanup ────────────────────────────────────────────────────
  // Stop tracks on hangup or any page exit so iOS clears the red mic indicator
  // and doesn't block future permission prompts.

  function stopMicTracks() {
    if (mediaStream) mediaStream.getTracks().forEach((t) => t.stop());
  }

  document.querySelector('a[href*="/syllabus/"]')
    ?.addEventListener("click", stopMicTracks);

  window.addEventListener("pagehide", stopMicTracks);

  // ─── Boot ─────────────────────────────────────────────────────────────────

  updateMuteButton();

  if (isIOS && iosMicHint) {
    iosMicHint.classList.remove("d-none");
  }

  if (!isIOS) {
    connect(); // non-iOS: connect immediately, mic live from ws.onopen
  }
  // iOS: connection is deferred until the mute button tap above.

})();