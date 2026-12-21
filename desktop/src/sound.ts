// Original procedural Web Audio synthesizer for ITACHI (zero copyrighted audio).

let audioCtx: AudioContext | null = null;

function getCtx(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  if (!Ctx) return null;
  if (!audioCtx) audioCtx = new Ctx();
  if (audioCtx.state === "suspended") {
    void audioCtx.resume();
  }
  return audioCtx;
}

function playTone(
  freqStart: number,
  freqEnd: number,
  durationMs: number,
  volume: number,
  type: OscillatorType = "sine",
  delayMs = 0
): void {
  const ctx = getCtx();
  if (!ctx || volume <= 0) return;
  const start = ctx.currentTime + delayMs / 1000;
  const dur = durationMs / 1000;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freqStart, start);
  osc.frequency.exponentialRampToValueAtTime(Math.max(20, freqEnd), start + dur);

  gain.gain.setValueAtTime(0.0001, start);
  gain.gain.linearRampToValueAtTime(volume * 0.12, start + 0.015);
  gain.gain.exponentialRampToValueAtTime(0.0001, start + dur);

  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(start);
  osc.stop(start + dur + 0.02);
}

export type SoundCue = "startup" | "shift" | "success" | "warning" | "error" | "dismiss";

export function playCue(cue: SoundCue, volume: number, muted: boolean): void {
  if (muted || volume <= 0) return;
  switch (cue) {
    case "startup":
      playTone(110, 146.83, 380, volume, "triangle", 0);
      playTone(220, 440, 260, volume * 0.6, "sine", 140);
      playTone(587.33, 659.25, 220, volume * 0.4, "sine", 260);
      break;
    case "shift":
      playTone(180, 92, 220, volume * 0.9, "sawtooth", 0);
      playTone(320, 520, 180, volume * 0.5, "sine", 60);
      break;
    case "success":
      playTone(523.25, 523.25, 110, volume * 0.7, "sine", 0);
      playTone(659.25, 783.99, 170, volume * 0.7, "sine", 80);
      break;
    case "warning":
      playTone(330, 293.66, 180, volume * 0.8, "triangle", 0);
      break;
    case "error":
      playTone(190, 120, 260, volume * 0.9, "sawtooth", 0);
      break;
    case "dismiss":
      playTone(420, 180, 120, volume * 0.5, "sine", 0);
      break;
  }
}
