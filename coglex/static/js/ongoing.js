/**
 * ongoing.js — Triolingo Realtime Voice Call Handler
 * Connects to the Gemini Live Audio proxy via WebSocket and manages
 * microphone capture, audio playback, UI state, and call lifecycle.
 *
 * iOS notes:
 *  - Mic permission is pre-warmed on the previous page (syllabus.js) inside
 *    the "Start Lesson" tap, so getUserMedia resolves instantly here.
 *  - AudioContext is unlocked on the first natural touchstart (mute tap etc.)
 *    because iOS suspends any context created outside a user gesture.
 *  - Mic tracks are explicitly stopped on hangup / pagehide so iOS clears
 *    the red mic indicator and doesn't block future permission prompts.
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

  // ─── State ────────────────────────────────────────────────────────────────

  let ws            = null;
  let isMuted       = false;   // mic starts ON (unmuted) once connected
  let callEnded     = false;
  let timerInterval = null;
  let timerSeconds  = 0;

  // Pending scores from toolCall — applied when server actually closes
  let pendingExperience = null;
  let pendingCompletion = null;

  // Audio
  let inputAudioContext  = null;
  let outputAudioContext = null;
  let mediaStream        = null;
  let audioProcessor     = null;
  let activeSources      = [];
  let nextPlayTime       = 0;

  // Avatar pulse
  let analyser    = null;  // reads actual rendered audio from the output graph
  let pulseRafId  = null;
  let smoothedRms = 0;   // exponentially smoothed display value (0–1)
  let targetRms   = 0;   // instant signal fed from each incoming PCM chunk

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

  muteBtn.addEventListener("click", () => {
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

    // Color the completion stat
    completionSpan.classList.remove("text-danger", "text-success");
    completionSpan.classList.add(isSuccess ? "text-success" : "text-danger");

    // Style the continue button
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

    // Pre-allocate the analyser buffer once for this loop's lifetime
    const analyserBuf = analyser ? new Uint8Array(analyser.fftSize) : null;

    function tick() {
      pulseRafId = requestAnimationFrame(tick);

      // ─ Signal 1: AnalyserNode — reflects audio that is ACTUALLY rendering ──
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

      // ─ Signal 2: targetRms — instant reaction from incoming PCM chunks ────
      // Decay between chunk arrivals so it doesn't ghost
      targetRms *= 0.82;

      // Merge: take whichever source is louder each frame
      const effectiveRms = Math.max(analyserRms, targetRms);

      // Smooth toward effective value
      smoothedRms += 0.55 * (effectiveRms - smoothedRms);

      // Self-terminate when silent and nothing is queued
      if (smoothedRms < 0.001 && effectiveRms < 0.001 && activeSources.length === 0) {
        stopPulse();
        return;
      }

      // Map RMS → scale (1.0 – 1.20)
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
    if (avatarSpan) {
      avatarSpan.style.transform = "";
    }
  }

  // ─── Audio Capture ────────────────────────────────────────────────────────

  async function setupAudio() {
    if (!outputAudioContext) {
      outputAudioContext = new (window.AudioContext || window.webkitAudioContext)(
        { sampleRate: OUTPUT_SAMPLE_RATE }
      );

      // AnalyserNode sits between sources and the speaker.
      // It reads what the audio engine is ACTUALLY rendering, so the pulse
      // stays alive for the full buffer duration even after chunks stop arriving.
      analyser = outputAudioContext.createAnalyser();
      analyser.fftSize               = 512;  // larger window = smoother amplitude
      analyser.smoothingTimeConstant = 0;    // we do our own smoothing in JS
      analyser.connect(outputAudioContext.destination);
    }
    if (outputAudioContext.state === "suspended") await outputAudioContext.resume();

    if (!inputAudioContext) {
      inputAudioContext = new (window.AudioContext || window.webkitAudioContext)(
        { sampleRate: INPUT_SAMPLE_RATE }
      );
    }
    if (inputAudioContext.state === "suspended") await inputAudioContext.resume();

    if (mediaStream) return;

    try {
      // Note: sampleRate is intentionally omitted from getUserMedia constraints.
      // iOS Safari can silently reject or ignore it, causing the call to fail.
      // The inputAudioContext is already created at INPUT_SAMPLE_RATE so the
      // browser resamples automatically.
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true },
      });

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
      console.error("Microphone setup failed:", err);
    }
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

    // ── Drive avatar pulse from raw PCM amplitude (before scheduling) ───────
    // Compute RMS of this chunk directly — no AnalyserNode timing issues.
    let sumSq = 0;
    for (let i = 0; i < float32.length; i++) sumSq += float32[i] * float32[i];
    const chunkRms = Math.sqrt(sumSq / float32.length);
    if (chunkRms > targetRms) targetRms = chunkRms; // fast-attack: take loudest
    startPulse(); // idempotent — noop if loop already running

    const source = outputAudioContext.createBufferSource();
    source.buffer = buffer;
    // Route through the analyser → destination so amplitude is always measurable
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

      // Setup handshake acknowledgement
      if (data.setupComplete !== undefined) {
        console.log("Session setup complete.");
        return;
      }

      // Tool call — store scores but do NOT close the socket.
      // The server will finish speaking and close the connection itself.
      if (data.toolCall && Array.isArray(data.toolCall.functionCalls)) {
        data.toolCall.functionCalls.forEach((fn) => {
          if (fn.name === "submit_scores") {
            pendingExperience = fn.args?.experience ?? null;
            pendingCompletion = fn.args?.completion ?? null;
          }
        });
        return;
      }

      // Realtime server content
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

      // Use scores from toolCall if we got them, otherwise show failure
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
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => t.stop());
    }

    stopAudio();
    showAfterCall(experience, completion);
  }

  // ─── iOS AudioContext Unlock ───────────────────────────────────────────────
  // iOS suspends any AudioContext created outside a direct user gesture.
  // ws.onopen is a network callback, not a gesture, so both contexts may start
  // suspended. The first natural tap on the page (mute button, anywhere)
  // triggers this and resumes them silently. No UX change on Android/desktop.

  function unlockAudioContexts() {
    const toResume = [outputAudioContext, inputAudioContext].filter(
      (ctx) => ctx && ctx.state === "suspended"
    );
    if (!toResume.length) {
      document.body.removeEventListener("touchstart", unlockAudioContexts);
      return;
    }
    Promise.all(toResume.map((ctx) => ctx.resume())).then(() => {
      document.body.removeEventListener("touchstart", unlockAudioContexts);
    });
  }
  document.body.addEventListener("touchstart", unlockAudioContexts, { passive: true });

  // ─── Mic Track Cleanup ────────────────────────────────────────────────────
  // Explicitly stop mic tracks when leaving the page so iOS clears the red
  // microphone indicator in the status bar and doesn't block future prompts.
  // Covers both the hang-up button (click) and any other navigation (pagehide).

  function stopMicTracks() {
    if (mediaStream) mediaStream.getTracks().forEach((t) => t.stop());
  }

  document.querySelector('a[href*="/syllabus/"]')
    ?.addEventListener("click", stopMicTracks);

  window.addEventListener("pagehide", stopMicTracks);

  // ─── Boot ─────────────────────────────────────────────────────────────────

  // Set initial mic icon (muted=false so show mic-on)
  updateMuteButton();

  connect();

})();