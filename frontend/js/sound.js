// Web Audio API Synthesizer for crisp UI & Quiz feedback sounds (no external audio assets needed)

class SoundEngine {
  constructor() {
    this.muted = false;
    this.ctx = null;
  }

  _ensureCtx() {
    if (this.muted) return null;
    if (!this.ctx && typeof window !== "undefined") {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) this.ctx = new AudioCtx();
    }
    if (this.ctx && this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  setMuted(muted) {
    this.muted = Boolean(muted);
  }

  _tone(freq, duration = 0.14, type = "sine", volume = 0.08, delay = 0) {
    const ctx = this._ensureCtx();
    if (!ctx) return;
    const now = ctx.currentTime + delay;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, now);
    gain.gain.setValueAtTime(volume, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    osc.connect(gain);
    gain.connect(ctx.destination);
    osc.start(now);
    osc.stop(now + duration);
  }

  playCorrect() {
    this._tone(523.25, 0.12, "triangle", 0.09, 0);
    this._tone(659.25, 0.16, "triangle", 0.09, 0.08);
  }

  playWrong() {
    this._tone(210, 0.16, "sawtooth", 0.06, 0);
    this._tone(165, 0.22, "sawtooth", 0.05, 0.1);
  }

  playLifeline() {
    this._tone(440, 0.09, "sine", 0.07, 0);
    this._tone(587.33, 0.12, "sine", 0.07, 0.07);
  }

  playTick() {
    this._tone(880, 0.04, "square", 0.025, 0);
  }

  playFanfare() {
    [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => {
      this._tone(f, 0.22, "triangle", 0.09, i * 0.09);
    });
  }
}

export const sound = new SoundEngine();
