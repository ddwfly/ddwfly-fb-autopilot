import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type IntroVariant = "D" | "DDWFLY" | "DDWFLY.COM";

export const INTRO_DURATION = 64; // ~2.13s full cinema bumper
export const INTRO_OFFSET = 50; // Main Reel fades in at frame 50 (14-frame crossfade)

// Luxury DDWFLY palette: Deep Sapphire, Ice Cyan, Champagne Gold, Royal Indigo
const SILK_BACK_COLORS = [
  "#1e3a8a",
  "#0369a1",
  "#b45309",
  "#3730a3",
  "#0284c7",
  "#d97706",
  "#1d4ed8",
  "#0e7490",
  "#92400e",
  "#312e81",
];

const SILK_MID_COLORS = [
  "#38bdf8",
  "#60a5fa",
  "#fbbf24",
  "#818cf8",
  "#7dd3fc",
  "#f59e0b",
  "#3b82f6",
  "#fde68a",
];

const FILAMENT_COLORS = ["#7dd3fc", "#fcd34d", "#93c5fd", "#fef08a"];

export const NetflixIntro: React.FC<{ variant?: IntroVariant }> = ({
  variant = "D",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Phase 1 (0..18): Smooth luxury entrance
  const slam = spring({
    frame,
    fps,
    config: { damping: 16, stiffness: 135, mass: 0.9 },
  });

  // Phase 2 (16..56): Silky cubic ease-out ribbon expansion + gentle camera glide
  const burstProgress = interpolate(frame, [16, 56], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const maxZoom = variant === "D" ? 2.55 : variant === "DDWFLY" ? 1.75 : 1.55;
  const zoomScale =
    interpolate(slam, [0, 1], [0.76, 1.0]) *
    interpolate(frame, [18, 56], [1.0, maxZoom], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    });

  // Refined cinema letter-spacing compression
  const tracking =
    variant === "DDWFLY"
      ? interpolate(frame, [2, 28], [0.3, 0.09], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.out(Easing.cubic),
        })
      : interpolate(frame, [2, 28], [0.22, 0.06], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.out(Easing.cubic),
        });

  // Delicate anamorphic horizontal lens-glint across center
  const anamorphicScaleX = interpolate(frame, [6, 22, 46], [0.05, 1.15, 0.3], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const anamorphicOpacity = interpolate(frame, [6, 16, 40, 54], [0, 0.72, 0.32, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Glossy soft shimmer sweep across letters
  const flareX = interpolate(frame, [10, 30], [-460, 460], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.quad),
  });
  const flareOpacity = interpolate(frame, [10, 19, 30], [0, 0.6, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const textOpacity = interpolate(frame, [0, 7, 38, 53], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Silky dissolve into main Reel
  const masterOpacity = interpolate(frame, [47, INTRO_DURATION], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.quad),
  });

  // LAYER 1: 10 Wide Velvet Atmospheric Silk Curtains (deep blur, smooth H.264 compression)
  const backSilk = Array.from({ length: 10 }, (_, i) => {
    const norm = (i - 4.5) / 4.5; // -1..1
    const spreadX = norm * 140 + norm * burstProgress * 460;
    const width = 120 + (i % 3) * 45 + burstProgress * 90;
    const height = interpolate(burstProgress, [0, 0.4, 1], [650, 1750, 2300]);
    const op = interpolate(burstProgress, [0, 0.25, 0.75, 1], [0, 0.44, 0.38, 0]);
    return { spreadX, width, height, op, color: SILK_BACK_COLORS[i % SILK_BACK_COLORS.length] };
  });

  // LAYER 2: 16 Staggered Luminous Silk Beams (rippling outward from center)
  const midSilk = Array.from({ length: 16 }, (_, i) => {
    const norm = (i - 7.5) / 7.5; // -1..1
    const distFromCenter = Math.abs(norm);
    const localP = interpolate(frame, [16 + distFromCenter * 8, 54], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    const spreadX = norm * (variant === "D" ? 75 : 175) + norm * localP * 480;
    const width = (22 + (i % 4) * 14) * (1 + localP * 1.15);
    const height = interpolate(localP, [0, 0.35, 1], [220, 1550, 2200]);
    const op = interpolate(localP, [0, 0.22, 0.72, 1], [0, 0.52, 0.42, 0]);
    return { spreadX, width, height, op, color: SILK_MID_COLORS[i % SILK_MID_COLORS.length] };
  });

  // LAYER 3: 12 Ultra-Fine Champagne Gold & Ice Cyan Light Filaments (luxury cinema detail)
  const filaments = Array.from({ length: 12 }, (_, i) => {
    const norm = (i - 5.5) / 5.5;
    const dist = Math.abs(norm);
    const localP = interpolate(frame, [18 + dist * 7, 55], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.quad),
    });
    const spreadX = norm * 120 + norm * localP * 540;
    const width = 2.5 + (i % 2) * 2;
    const height = interpolate(localP, [0, 0.3, 1], [120, 1300, 2100]);
    const op = interpolate(localP, [0, 0.25, 0.75, 1], [0, 0.75, 0.5, 0]);
    return { spreadX, width, height, op, color: FILAMENT_COLORS[i % FILAMENT_COLORS.length] };
  });

  const bloomOpacity = interpolate(frame, [0, 14, 36, 58], [0, 0.48, 0.72, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        background: "radial-gradient(circle at 50% 48%, #091326 0%, #03060f 65%, #010205 100%)",
        justifyContent: "center",
        alignItems: "center",
        opacity: masterOpacity,
        overflow: "hidden",
      }}
    >
      {/* Signature Original Cinema Intro Sound ("Ta-Dum!") */}
      <Audio src={staticFile("audio/sfx-intro.wav")} volume={0.92} />

      {/* Warm + Cool Luxury Ambient Aura */}
      <div
        style={{
          position: "absolute",
          width: 980,
          height: 980,
          borderRadius: "50%",
          background:
            "radial-gradient(circle, rgba(56,189,248,0.34) 0%, rgba(245,158,11,0.22) 42%, rgba(3,6,15,0) 74%)",
          opacity: bloomOpacity,
          transform: `scale(${0.8 + burstProgress * 0.85})`,
          filter: "blur(60px)",
        }}
      />

      {/* LAYER 1: Velvet Atmospheric Silk Curtains */}
      {backSilk.map((r, idx) => (
        <div
          key={`bk-${idx}`}
          style={{
            position: "absolute",
            left: `calc(50% + ${r.spreadX}px)`,
            top: "50%",
            width: r.width,
            height: r.height,
            transform: "translate(-50%, -50%)",
            background: `linear-gradient(180deg, transparent 0%, ${r.color} 32%, ${r.color} 68%, transparent 100%)`,
            opacity: r.op,
            filter: "blur(28px)",
          }}
        />
      ))}

      {/* LAYER 2: Staggered Luminous Silk Beams */}
      {midSilk.map((r, idx) => (
        <div
          key={`md-${idx}`}
          style={{
            position: "absolute",
            left: `calc(50% + ${r.spreadX}px)`,
            top: "50%",
            width: r.width,
            height: r.height,
            transform: "translate(-50%, -50%)",
            background: `linear-gradient(180deg, transparent 0%, ${r.color}44 20%, ${r.color}dd 50%, ${r.color}44 80%, transparent 100%)`,
            opacity: r.op,
            filter: "blur(8px)",
          }}
        />
      ))}

      {/* LAYER 3: Fine Luxury Champagne Gold & Ice Cyan Filaments */}
      {filaments.map((r, idx) => (
        <div
          key={`fl-${idx}`}
          style={{
            position: "absolute",
            left: `calc(50% + ${r.spreadX}px)`,
            top: "50%",
            width: r.width,
            height: r.height,
            transform: "translate(-50%, -50%)",
            background: `linear-gradient(180deg, transparent 0%, ${r.color} 35%, #ffffff 50%, ${r.color} 65%, transparent 100%)`,
            opacity: r.op,
            filter: "blur(1px)",
          }}
        />
      ))}

      {/* Elegant Cinema Anamorphic Horizontal Lens Glint */}
      <div
        style={{
          position: "absolute",
          width: 920,
          height: 5,
          borderRadius: 999,
          background:
            "linear-gradient(90deg, transparent 0%, #38bdf8 25%, #fef08a 50%, #f59e0b 75%, transparent 100%)",
          opacity: anamorphicOpacity,
          transform: `scaleX(${anamorphicScaleX})`,
          filter: "blur(2px)",
          boxShadow: "0 0 28px rgba(125, 211, 252, 0.7)",
        }}
      />

      {/* Main Typography / Monogram Layer */}
      <div
        style={{
          position: "relative",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          transform: `scale(${zoomScale})`,
          opacity: textOpacity,
        }}
      >
        {variant === "D" ? (
          <div style={{ position: "relative", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <svg width={440} height={520} viewBox="0 0 220 260" fill="none">
              <defs>
                <linearGradient id="dLeftBar" x1="0" y1="0" x2="0" y2="260" gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stopColor="#bae6fd" />
                  <stop offset="45%" stopColor="#38bdf8" />
                  <stop offset="100%" stopColor="#1d4ed8" />
                </linearGradient>
                <linearGradient id="dCurve" x1="40" y1="15" x2="205" y2="245" gradientUnits="userSpaceOnUse">
                  <stop offset="0%" stopColor="#fef08a" />
                  <stop offset="50%" stopColor="#f59e0b" />
                  <stop offset="100%" stopColor="#b45309" />
                </linearGradient>
                <filter id="dShadow" x="-20%" y="-20%" width="140%" height="140%">
                  <feDropShadow dx="0" dy="14" stdDeviation="16" floodColor="#38bdf8" floodOpacity="0.38" />
                </filter>
              </defs>
              <path
                d="M52 24 H112 C172 24 202 66 202 130 C202 194 172 236 112 236 H52 V190 H106 C140 190 156 168 156 130 C156 92 140 70 106 70 H52 Z"
                fill="url(#dCurve)"
                filter="url(#dShadow)"
              />
              <rect x="66" y="24" width="18" height="212" fill="rgba(0,0,0,0.45)" />
              <rect x="26" y="24" width="46" height="212" rx="4" fill="url(#dLeftBar)" />
            </svg>
          </div>
        ) : variant === "DDWFLY" ? (
          <div
            style={{
              fontSize: 162,
              fontWeight: 900,
              fontFamily: "'Segoe UI', Impact, 'Arial Black', sans-serif",
              letterSpacing: `${tracking}em`,
              whiteSpace: "nowrap",
              textShadow:
                "0 12px 44px rgba(56,189,248,0.42), 0 4px 0 rgba(3,6,15,0.95)",
            }}
          >
            <span style={{ color: "#7dd3fc" }}>DDW</span>
            <span style={{ color: "#fbbf24" }}>FLY</span>
          </div>
        ) : (
          <div
            style={{
              fontSize: 112,
              fontWeight: 900,
              fontFamily: "'Segoe UI', Impact, 'Arial Black', sans-serif",
              letterSpacing: `${tracking}em`,
              whiteSpace: "nowrap",
              textShadow:
                "0 12px 44px rgba(56,189,248,0.42), 0 4px 0 rgba(3,6,15,0.95)",
            }}
          >
            <span style={{ color: "#7dd3fc" }}>DDW</span>
            <span style={{ color: "#fbbf24" }}>FLY</span>
            <span style={{ color: "#f8fafc", fontSize: 92, fontWeight: 700 }}>.COM</span>
          </div>
        )}

        {/* Soft Cinema Shimmer Sweep */}
        <div
          style={{
            position: "absolute",
            top: -80,
            bottom: -80,
            left: `calc(50% + ${flareX}px)`,
            width: 120,
            background:
              "linear-gradient(90deg, transparent, rgba(255,255,255,0.48), transparent)",
            transform: "skewX(-24deg)",
            opacity: flareOpacity,
            pointerEvents: "none",
          }}
        />
      </div>

      {/* Subtle Cinema Vignette for Premium Contrast */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(circle at 50% 50%, transparent 45%, rgba(1,2,6,0.78) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
