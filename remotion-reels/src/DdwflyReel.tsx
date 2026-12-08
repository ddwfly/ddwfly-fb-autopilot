import React from "react";
import {
  AbsoluteFill,
  Audio,
  interpolate,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

import { VoiceTiming } from "./voiceTimings";
import { INTRO_DURATION, INTRO_OFFSET, IntroVariant, NetflixIntro } from "./NetflixIntro";

export type ReelProps = {
  category: string;
  hook: string;
  title: string;
  bullets: string[];
  url: string;
  accentA: string;
  accentB: string;
  voiceoverFile?: string;
  timing?: VoiceTiming;
  introVariant?: IntroVariant;
};

const EmblemSvg: React.FC<{ size?: number }> = ({ size = 86 }) => (
  <svg width={size} height={size} viewBox="0 0 100 100" fill="none">
    <rect x="4" y="4" width="92" height="92" rx="22" fill="#0d1526" stroke="#38bdf8" strokeWidth="3.5" />
    {/* Gear */}
    <circle cx="43" cy="56" r="18" fill="#6366f1" />
    {[0, 45, 90, 135, 180, 225, 270, 315].map((deg) => (
      <rect
        key={deg}
        x="39"
        y="31"
        width="8"
        height="10"
        rx="2"
        fill="#6366f1"
        transform={`rotate(${deg} 43 56)`}
      />
    ))}
    <circle cx="43" cy="56" r="8.5" fill="#0d1526" />
    {/* Golden Fly Wings */}
    <polygon points="27,44 55,30 84,20 68,40 44,48" fill="#f59e0b" />
    <polygon points="41,55 66,46 82,38 67,56 48,61" fill="#fbbf24" />
    <circle cx="43" cy="56" r="4" fill="#e0f2fe" />
  </svg>
);

const MainReelContent: React.FC<ReelProps> = ({
  category,
  hook,
  title,
  bullets,
  url,
  accentA,
  accentB,
  voiceoverFile,
  timing,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames: totalCompFrames } = useVideoConfig();
  const durationInFrames = Math.max(300, totalCompFrames - INTRO_OFFSET);

  // Continuous slow floating background motion + 122 BPM beat sync
  const timeSec = frame / fps;
  const beatPhase = (timeSec * (122 / 60)) % 1;
  const beatPulse = Math.exp(-beatPhase * 5.5); // 1.0 on kick, decays cleanly
  const gridOffset = (frame * 1.45) % 60;
  const glowShiftX = Math.sin(frame / 32) * 85;
  const glowShiftY = Math.cos(frame / 38) * 70;
  const progressPct = (frame / durationInFrames) * 100;
  const cardFloatY = Math.sin(frame / 16) * 9;
  const shimmerPos = interpolate((frame - 115) % 85, [0, 50], [-40, 140], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Exact audio-synced scene boundaries (from edge-tts WordBoundary!)
  const s2Start = timing?.s2Start ?? Math.round(durationInFrames * 0.22);
  const s1End = s2Start + 3;
  const bStarts = [
    timing?.b1Start ?? s2Start + 12,
    timing?.b2Start ?? s2Start + 65,
    timing?.b3Start ?? s2Start + 120,
  ];
  const s3Start = timing?.s3Start ?? Math.round(durationInFrames * 0.68);
  const s2End = s3Start + 3;
  const s4Start = timing?.s4Start ?? Math.round(durationInFrames * 0.85);
  const s3End = s4Start + 2;

  // Energetic camera zoom punch & subtle flash on every scene cut
  const cutPoints = [s2Start, s3Start, s4Start];
  let cutFlash = 0;
  let cutZoom = 1;
  for (const cp of cutPoints) {
    const dt = frame - cp;
    if (dt >= 0 && dt <= 14) {
      cutFlash = Math.max(cutFlash, interpolate(dt, [0, 3, 14], [0, 0.22, 0]));
      cutZoom = Math.max(cutZoom, 1 + Math.sin((dt / 14) * Math.PI) * 0.032);
    }
  }

  // Active live karaoke caption synced to narrator voice
  const activeCaption = timing?.captions.find(
    (c) => frame >= c.startFrame && frame <= c.endFrame
  );
  const captionSpring = activeCaption
    ? spring({
        frame: Math.max(0, frame - activeCaption.startFrame),
        fps,
        config: { damping: 12, stiffness: 220 },
      })
    : 0;

  // Scene 1: Hook (0..s1End)
  const hookSpring = spring({ frame, fps, config: { damping: 11, stiffness: 145 } });
  const hookExit = interpolate(frame, [s1End - 12, s1End], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const hookExitScale = interpolate(frame, [s1End - 12, s1End], [1, 1.12], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const hookWords = hook.split(" ");

  // Scene 2: Feature Showcase Card (s2Start..s2End)
  const s2Frame = frame - s2Start;
  const cardIn = spring({ frame: Math.max(0, s2Frame), fps, config: { damping: 12, stiffness: 130 } });
  const cardExit = interpolate(frame, [s2End - 12, s2End], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const cardExitY = interpolate(frame, [s2End - 12, s2End], [0, -80], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Scene 3: Trust Badges (s3Start..s3End)
  const s3Frame = frame - s3Start;
  const s3Exit = interpolate(frame, [s3End - 10, s3End], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Scene 4: CTA Finale (s4Start..durationInFrames)
  const s4Frame = frame - s4Start;
  const ctaIn = spring({ frame: Math.max(0, s4Frame), fps, config: { damping: 11, stiffness: 135 } });
  const ctaPulse = 1 + beatPulse * 0.045;
  const arrowBounceY = Math.sin(Math.max(0, s4Frame) / 3.2) * 10;
  const rippleScale = interpolate(Math.max(0, s4Frame) % 28, [0, 28], [1, 1.24]);
  const rippleOpacity = interpolate(Math.max(0, s4Frame) % 28, [0, 28], [0.55, 0]);

  // 12 deterministic floating tech particles
  const particles = Array.from({ length: 12 }, (_, i) => {
    const px = ((i * 97 + 60) % 980) + 50;
    const speed = 1.2 + (i % 4) * 0.55;
    const py = 1980 - ((frame * speed + i * 175) % 2040);
    const size = 6 + (i % 3) * 5;
    const opacity = 0.22 + (i % 3) * 0.14 + beatPulse * 0.12;
    return { px, py, size, opacity, color: i % 2 === 0 ? accentA : accentB };
  });

  // 18 beat-reactive equalizer bars
  const eqBars = Array.from({ length: 18 }, (_, i) => {
    const wave = Math.abs(Math.sin(timeSec * 7.5 + i * 0.72));
    const centerWeight = 1 - Math.abs(i - 8.5) / 11;
    const h = 10 + (wave * 24 + beatPulse * 28) * centerWeight;
    return Math.max(8, Math.round(h));
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#070c18",
        fontFamily: "'Segoe UI', Roboto, Arial, sans-serif",
        color: "#f8fafc",
        overflow: "hidden",
        transform: `scale(${cutZoom})`,
      }}
    >
      {/* ================= AUDIO LAYERS (BGM + VOICEOVER + SCENE SFX) ================= */}
      <Audio
        src={staticFile("audio/bgm-tech.wav")}
        loop
        volume={(f) => {
          const fadeOutStart = Math.max(40, durationInFrames - 20);
          const duckPoint = Math.min(Math.max(20, s4Start - 5), fadeOutStart - 16);
          const boostPoint = Math.min(duckPoint + 15, fadeOutStart - 1);
          return interpolate(
            f,
            [0, 12, duckPoint, boostPoint, fadeOutStart, Math.max(fadeOutStart + 1, durationInFrames)],
            [0, 0.36, 0.36, 0.56, 0.56, 0],
            {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }
          );
        }}
      />
      {voiceoverFile ? (
        <Sequence from={6}>
          <Audio src={staticFile(`audio/${voiceoverFile}`)} volume={0.98} />
        </Sequence>
      ) : null}
      {[0, s2Start, s3Start, s4Start].map((startF) => (
        <Sequence key={`sc-${startF}`} from={startF} durationInFrames={15}>
          <Audio src={staticFile("audio/sfx-pop.wav")} volume={0.3} />
        </Sequence>
      ))}
      {bStarts.slice(1).map((bf, i) => (
        <Sequence key={`bul-${i}-${bf}`} from={bf} durationInFrames={12}>
          <Audio src={staticFile("audio/sfx-pop.wav")} volume={0.16} />
        </Sequence>
      ))}

      {/* Dynamic Beat-Reactive Ambient Neon Glows */}
      <div
        style={{
          position: "absolute",
          left: 100 + glowShiftX,
          top: 220 + glowShiftY,
          width: 640,
          height: 640,
          borderRadius: "50%",
          background: accentA,
          opacity: 0.22 + beatPulse * 0.14,
          transform: `scale(${1 + beatPulse * 0.08})`,
          filter: "blur(150px)",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: 60 - glowShiftX,
          bottom: 260 - glowShiftY,
          width: 680,
          height: 680,
          borderRadius: "50%",
          background: accentB,
          opacity: 0.2 + beatPulse * 0.12,
          transform: `scale(${1 + beatPulse * 0.07})`,
          filter: "blur(150px)",
        }}
      />

      {/* Animated CAD Blueprint Grid */}
      <div
        style={{
          position: "absolute",
          inset: -60,
          backgroundImage:
            "linear-gradient(rgba(56, 189, 248, 0.08) 1px, transparent 1px), linear-gradient(90deg, rgba(56, 189, 248, 0.08) 1px, transparent 1px)",
          backgroundSize: "60px 60px",
          transform: `translate(${gridOffset}px, ${gridOffset}px)`,
        }}
      />

      {/* Floating Ambient Tech Particles */}
      {particles.map((p, idx) => (
        <div
          key={idx}
          style={{
            position: "absolute",
            left: p.px,
            top: p.py,
            width: p.size,
            height: p.size,
            borderRadius: "50%",
            background: p.color,
            opacity: p.opacity,
            boxShadow: `0 0 ${p.size * 2.5}px ${p.color}`,
          }}
        />
      ))}

      {/* Persistent Brand Top Bar (Reels Safe-Zone: top 150px) */}
      <div
        style={{
          position: "absolute",
          top: 150,
          left: 72,
          right: 72,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
          <div style={{ transform: `scale(${1 + beatPulse * 0.06})` }}>
            <EmblemSvg size={72} />
          </div>
          <div style={{ fontSize: 38, fontWeight: 900, letterSpacing: "0.02em" }}>
            <span style={{ color: "#7dd3fc" }}>DDW</span>
            <span style={{ color: "#f59e0b" }}>FLY</span>{" "}
            <span style={{ color: "#f8fafc" }}>TOOLS</span>
          </div>
        </div>
        <div
          style={{
            padding: "10px 24px",
            borderRadius: 999,
            background: `${accentA}28`,
            border: `2px solid ${accentA}`,
            fontSize: 24,
            fontWeight: 800,
            letterSpacing: "0.05em",
            boxShadow: `0 0 ${16 + beatPulse * 18}px ${accentA}55`,
          }}
        >
          {category}
        </div>
      </div>

      {/* ================= SCENE 1: KINETIC HOOK ================= */}
      <Sequence from={0} durationInFrames={s1End + 3}>
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            padding: "0 84px",
            opacity: hookExit,
            transform: `scale(${hookExitScale})`,
          }}
        >
          <div
            style={{
              padding: "14px 32px",
              borderRadius: 999,
              background: "rgba(16, 185, 129, 0.16)",
              border: "2px solid rgba(52, 211, 153, 0.75)",
              color: "#a7f3d0",
              fontSize: 28,
              fontWeight: 800,
              marginBottom: 44,
              letterSpacing: "0.06em",
              transform: `scale(${interpolate(hookSpring, [0, 1], [0.7, 1])}) translateY(${interpolate(hookSpring, [0, 1], [-40, 0])}px)`,
              boxShadow: "0 0 28px rgba(16, 185, 129, 0.3)",
            }}
          >
            ⚡ 100% GRATIS · TANPA APLIKASI
          </div>
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "center",
              gap: "12px 20px",
              fontSize: 78,
              fontWeight: 900,
              lineHeight: 1.16,
              textAlign: "center",
            }}
          >
            {hookWords.map((word, wi) => {
              const wSp = spring({
                frame: Math.max(0, frame - 4 - wi * 4),
                fps,
                config: { damping: 11, stiffness: 180 },
              });
              const isHighlight = wi === 0 || wi === hookWords.length - 1 || word.includes("!") || word.includes("?");
              return (
                <span
                  key={wi}
                  style={{
                    display: "inline-block",
                    opacity: wSp,
                    transform: `translateY(${interpolate(wSp, [0, 1], [45, 0])}px) scale(${interpolate(wSp, [0, 1], [0.72, 1])})`,
                    color: isHighlight ? accentA : "#f8fafc",
                    textShadow: isHighlight
                      ? `0 10px 36px ${accentA}66`
                      : "0 12px 40px rgba(0,0,0,0.65)",
                  }}
                >
                  {word}
                </span>
              );
            })}
          </div>
          <div
            style={{
              marginTop: 52,
              width: interpolate(hookSpring, [0, 1], [20, 220]),
              height: 10,
              borderRadius: 999,
              background: `linear-gradient(90deg, ${accentA}, ${accentB})`,
              boxShadow: `0 0 24px ${accentA}`,
            }}
          />
        </AbsoluteFill>
      </Sequence>

      {/* ================= SCENE 2: FEATURE SHOWCASE ================= */}
      <Sequence from={s2Start} durationInFrames={s2End - s2Start + 3}>
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            padding: "0 76px",
            opacity: cardExit,
            transform: `translateY(${cardExitY}px)`,
          }}
        >
          <div
            style={{
              position: "relative",
              overflow: "hidden",
              width: "100%",
              background: "rgba(15, 23, 42, 0.84)",
              border: `2px solid ${accentA}55`,
              borderRadius: 42,
              padding: "56px 52px",
              boxShadow: `0 30px 80px rgba(0, 0, 0, 0.58), 0 0 ${24 + beatPulse * 22}px ${accentA}28`,
              transform: `translateY(${interpolate(cardIn, [0, 1], [120, 0]) + cardFloatY}px) scale(${interpolate(cardIn, [0, 1], [0.9, 1])})`,
            }}
          >
            {/* Glossy Diagonal Shimmer Sweep */}
            <div
              style={{
                position: "absolute",
                top: -120,
                bottom: -120,
                left: `${shimmerPos}%`,
                width: 180,
                background: "linear-gradient(90deg, transparent, rgba(255,255,255,0.08), transparent)",
                transform: "skewX(-22deg)",
                pointerEvents: "none",
              }}
            />

            <div
              style={{
                width: 130,
                height: 10,
                borderRadius: 999,
                background: `linear-gradient(90deg, ${accentA}, ${accentB})`,
                marginBottom: 28,
              }}
            />
            <div style={{ fontSize: 64, fontWeight: 900, lineHeight: 1.15, marginBottom: 44 }}>
              {title}
            </div>

            {bullets.map((b, idx) => {
              const bStart = bStarts[idx] ?? s2Start + 14 + idx * 45;
              const bEnd = idx < bStarts.length - 1 ? bStarts[idx + 1] : s3Start;
              const isSpoken = frame >= bStart && frame < bEnd;
              const bSpring = spring({
                frame: Math.max(0, frame - bStart),
                fps,
                config: { damping: 11, stiffness: 165 },
              });
              const checkPop = spring({
                frame: Math.max(0, frame - bStart - 3),
                fps,
                config: { damping: 8, stiffness: 220 },
              });
              return (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "flex-start",
                    gap: 22,
                    marginBottom: 24,
                    padding: "20px 22px",
                    borderRadius: 24,
                    background: isSpoken ? `${accentA}22` : "rgba(30, 41, 59, 0.35)",
                    border: isSpoken
                      ? `2px solid ${accentA}`
                      : "2px solid rgba(148, 163, 184, 0.12)",
                    boxShadow: isSpoken ? `0 0 28px ${accentA}44` : "none",
                    opacity: bSpring * (frame >= bEnd ? 0.72 : 1),
                    transform: `translateX(${interpolate(bSpring, [0, 1], [-85, 0])}px) scale(${isSpoken ? 1.03 : 1})`,
                  }}
                >
                  <div
                    style={{
                      width: 50,
                      height: 50,
                      borderRadius: 15,
                      background: `linear-gradient(135deg, ${accentA}, ${accentB})`,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 28,
                      fontWeight: 900,
                      flexShrink: 0,
                      marginTop: 2,
                      transform: `scale(${interpolate(checkPop, [0, 1], [0.35, 1]) * (isSpoken ? 1 + beatPulse * 0.08 : 1)}) rotate(${interpolate(checkPop, [0, 1], [-28, 0])}deg)`,
                      boxShadow: `0 8px 20px ${accentA}55`,
                    }}
                  >
                    ✓
                  </div>
                  <div
                    style={{
                      fontSize: 36,
                      fontWeight: isSpoken ? 800 : 600,
                      lineHeight: 1.32,
                      color: isSpoken ? "#ffffff" : "#cbd5e1",
                    }}
                  >
                    {b}
                  </div>
                </div>
              );
            })}
          </div>
        </AbsoluteFill>
      </Sequence>

      {/* ================= SCENE 3: TRUST PILLARS ================= */}
      <Sequence from={s3Start} durationInFrames={s3End - s3Start + 3}>
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            padding: "0 86px",
            gap: 32,
            opacity: s3Exit,
          }}
        >
          {[
            { icon: "🔒", t: "100% PRIVASI AMAN", sub: "Diproses lokal di browser, tanpa upload server" },
            { icon: "⚡", t: "TANPA LOGIN & ANTREAN", sub: "Langsung pakai di HP Android, iPhone & PC" },
            { icon: "🎁", t: "GRATIS SELAMANYA", sub: "Tanpa kredit, tanpa watermark paksa" },
          ].map((item, idx) => {
            const pSp = spring({
              frame: Math.max(0, s3Frame - idx * 9),
              fps,
              config: { damping: 12, stiffness: 150 },
            });
            const slideFrom = idx % 2 === 0 ? -120 : 120;
            return (
              <div
                key={idx}
                style={{
                  width: "100%",
                  background: "rgba(15, 23, 42, 0.88)",
                  border: `2px solid ${idx === 0 ? "#10b981" : idx === 1 ? "#38bdf8" : "#f59e0b"}`,
                  borderRadius: 32,
                  padding: "36px 40px",
                  display: "flex",
                  alignItems: "center",
                  gap: 28,
                  opacity: pSp,
                  transform: `translateX(${interpolate(pSp, [0, 1], [slideFrom, 0])}px) scale(${interpolate(pSp, [0, 1], [0.9, 1])})`,
                  boxShadow: "0 18px 44px rgba(0,0,0,0.45)",
                }}
              >
                <div style={{ fontSize: 64, transform: `scale(${1 + beatPulse * 0.08})` }}>{item.icon}</div>
                <div>
                  <div style={{ fontSize: 38, fontWeight: 900 }}>{item.t}</div>
                  <div style={{ fontSize: 28, color: "#cbd5e1", marginTop: 6 }}>{item.sub}</div>
                </div>
              </div>
            );
          })}
        </AbsoluteFill>
      </Sequence>

      {/* ================= SCENE 4: CTA FINALE ================= */}
      {durationInFrames > s4Start ? (
        <Sequence from={s4Start} durationInFrames={Math.max(1, durationInFrames - s4Start)}>
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            padding: "0 80px",
            transform: `scale(${interpolate(ctaIn, [0, 1], [0.82, 1])})`,
          }}
        >
          <div style={{ position: "relative", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <div
              style={{
                position: "absolute",
                width: 220,
                height: 220,
                borderRadius: "50%",
                border: `3px dashed ${accentA}88`,
                transform: `rotate(${frame * 2.5}deg) scale(${1 + beatPulse * 0.07})`,
              }}
            />
            <EmblemSvg size={170} />
          </div>
          <div style={{ fontSize: 72, fontWeight: 900, marginTop: 42, textAlign: "center" }}>
            <span style={{ color: "#7dd3fc" }}>DDW</span>
            <span style={{ color: "#f59e0b" }}>FLY</span> TOOLS
          </div>
          <div style={{ fontSize: 38, color: "#cbd5e1", marginTop: 14, textAlign: "center", display: "flex", alignItems: "center", gap: 12 }}>
            <span>Coba Gratis Sekarang</span>
            <span style={{ display: "inline-block", transform: `translateY(${arrowBounceY}px)` }}>👇</span>
          </div>
          <div style={{ position: "relative", marginTop: 48 }}>
            {/* Expanding Tap Ripple Ring */}
            <div
              style={{
                position: "absolute",
                inset: 0,
                borderRadius: 999,
                border: `4px solid ${accentA}`,
                opacity: rippleOpacity,
                transform: `scale(${rippleScale})`,
              }}
            />
            <div
              style={{
                padding: url.length > 34 ? "26px 40px" : "28px 54px",
                borderRadius: 999,
                background: "linear-gradient(135deg, #2563eb, #4f46e5)",
                border: "3px solid #7dd3fc",
                fontSize: url.length > 34 ? 30 : 36,
                fontWeight: 900,
                whiteSpace: "nowrap",
                boxShadow: `0 16px 50px rgba(37, 99, 235, 0.65)`,
                transform: `scale(${ctaPulse})`,
              }}
            >
              {url}
            </div>
          </div>
          <div style={{ fontSize: 28, color: "#94a3b8", marginTop: 30 }}>
            Link lengkap ada di komentar pertama!
          </div>
        </AbsoluteFill>
      </Sequence>
      ) : null}

      {/* Energetic Scene-Cut Subtle Flash Overlay */}
      {cutFlash > 0.01 ? (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle, ${accentA}, transparent 75%)`,
            opacity: cutFlash,
            pointerEvents: "none",
          }}
        />
      ) : null}

      {/* Live Voice-Synced Karaoke Caption Pill (CapCut Reels Style) */}
      {activeCaption ? (
        <div
          style={{
            position: "absolute",
            bottom: 345,
            left: 72,
            right: 72,
            display: "flex",
            justifyContent: "center",
            pointerEvents: "none",
          }}
        >
          <div
            style={{
              padding: "16px 34px",
              borderRadius: 24,
              background: "rgba(7, 12, 24, 0.88)",
              border: `2.5px solid ${accentA}`,
              boxShadow: `0 12px 36px rgba(0,0,0,0.65), 0 0 22px ${accentA}44`,
              fontSize: 34,
              fontWeight: 900,
              textAlign: "center",
              color: "#ffffff",
              letterSpacing: "0.01em",
              transform: `scale(${interpolate(captionSpring, [0, 1], [0.86, 1])}) translateY(${interpolate(captionSpring, [0, 1], [16, 0])}px)`,
              opacity: captionSpring,
            }}
          >
            {activeCaption.text}
          </div>
        </div>
      ) : null}

      {/* Live Beat-Synced Audio Equalizer Visualizer (above progress bar) */}
      <div
        style={{
          position: "absolute",
          bottom: 266,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          alignItems: "flex-end",
          gap: 10,
          height: 54,
        }}
      >
        {eqBars.map((h, i) => (
          <div
            key={i}
            style={{
              width: 10,
              height: h,
              borderRadius: 999,
              background: `linear-gradient(180deg, ${accentA}, ${accentB})`,
              opacity: 0.85,
              boxShadow: `0 0 12px ${accentA}88`,
            }}
          />
        ))}
      </div>

      {/* Bottom Reels Safe-Zone Progress Bar (above FB Reels caption area) */}
      <div
        style={{
          position: "absolute",
          bottom: 240,
          left: 72,
          right: 72,
          height: 8,
          borderRadius: 999,
          background: "rgba(148, 163, 184, 0.2)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: "100%",
            background: `linear-gradient(90deg, ${accentA}, ${accentB})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

export const DdwflyReel: React.FC<ReelProps> = (props) => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#03050a" }}>
      {/* Main Reel content begins at frame 50 so it smoothly emerges as Netflix intro dissolves */}
      <Sequence from={INTRO_OFFSET}>
        <MainReelContent {...props} />
      </Sequence>

      {/* Cinematic Netflix-Style Opening Bumper (0..64f, dissolves out 48..64f) */}
      <Sequence from={0} durationInFrames={INTRO_DURATION}>
        <NetflixIntro variant={props.introVariant ?? "D"} />
      </Sequence>
    </AbsoluteFill>
  );
};
