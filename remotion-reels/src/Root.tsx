import React from "react";
import { Composition } from "remotion";
import { DdwflyReel, ReelProps } from "./DdwflyReel";
import { INTRO_OFFSET, IntroVariant } from "./NetflixIntro";
import { VOICE_TIMINGS } from "./voiceTimings";

const PRESETS: Array<{ id: string; props: ReelProps }> = [
  {
    id: "Reel-PdfTools",
    props: {
      category: "PDF STUDIO",
      hook: "Jangan Bayar Fotocopy! Edit & TTD PDF Langsung di HP",
      title: "PDF Tools All-in-One",
      bullets: [
        "Gabung KTP depan-belakang jadi 1 lembar PDF",
        "Tanda tangan digital & geser pas di atas garis TTD",
        "Kompres PDF CPNS ≤ 500 KB & OCR scan ke teks",
      ],
      url: "tools.ddwfly.com/pdf-tools.html",
      accentA: "#ef4444",
      accentB: "#f59e0b",
      voiceoverFile: "vo-pdf.mp3",
    },
  },
  {
    id: "Reel-YouTubeSRT",
    props: {
      category: "MEDIA & AI",
      hook: "Malas Ngetik Ulang Video YouTube? Ubah Jadi Teks 3 Detik!",
      title: "YouTube Transkrip & SRT",
      bullets: [
        "Salin teks bersih & terjemahkan ke Indonesia / Arab",
        "Rekam suara bicara langsung jadi file .SRT CapCut",
        "Edit, konversi, & geser timing subtitle gratis",
      ],
      url: "tools.ddwfly.com/youtube-subtitle.html",
      accentA: "#8b5cf6",
      accentB: "#38bdf8",
      voiceoverFile: "vo-yt.mp3",
    },
  },
  {
    id: "Reel-StructCalc",
    props: {
      category: "ENGINEERING SNI",
      hook: "Anak Teknik Sipil Wajib Simpan! Hitung Plat & Balok 1 Klik",
      title: "StructCalc Pro SNI",
      bullets: [
        "Hitung Plat Lantai Dua Arah & kontrol lendutan",
        "Grafik D/C Ratio ala ETABS + denah CAD 2D",
        "Estimasi volume beton (m³) & besi lonjor 12 m",
      ],
      url: "tools.ddwfly.com/kalkulator-plat-lantai.html",
      accentA: "#f59e0b",
      accentB: "#0ea5e9",
      voiceoverFile: "vo-slab.mp3",
    },
  },
  {
    id: "Reel-KPR",
    props: {
      category: "FINANSIAL",
      hook: "Mau Ambil KPR Rumah? Cek Dulu Total Bunganya Biar Aman!",
      title: "Kalkulator KPR Rumah",
      bullets: [
        "Simulasi bunga fixed + floating secara akurat",
        "Hitung DP, cicilan bulanan, & total bunga lunas",
        "Estimasi gaji minimum sebelum ajukan ke bank",
      ],
      url: "tools.ddwfly.com/kalkulator-kpr.html",
      accentA: "#10b981",
      accentB: "#38bdf8",
      voiceoverFile: "vo-kpr.mp3",
    },
  },
  {
    id: "Reel-Putaran2-Top3",
    props: {
      category: "PUTARAN 2 · TOP 3",
      hook: "3 Tool Gratis Wajib Anak Kantoran & Pelamar Kerja!",
      title: "Paket Hemat Kerja & CPNS",
      bullets: [
        "1. PDF Tools: Gabung KTP & tanda tangan di HP",
        "2. Kompres Gambar: Perkecil foto ≤ 500 KB tanpa pecah",
        "3. Kalkulator PPh 21: Cek gaji bersih & pajak otomatis",
      ],
      url: "tools.ddwfly.com",
      accentA: "#ec4899",
      accentB: "#f59e0b",
      voiceoverFile: "vo-round2-top3.mp3",
    },
  },
];

const INTRO_DEMOS: Array<{ id: string; variant: IntroVariant }> = [
  { id: "Intro-1-D", variant: "D" },
  { id: "Intro-2-DDWFLY", variant: "DDWFLY" },
  { id: "Intro-3-DDWFLY-COM", variant: "DDWFLY.COM" },
];

export const RemotionRoot: React.FC = () => {
  const sampleReel = PRESETS[0];
  const sampleTiming = VOICE_TIMINGS[sampleReel.id];
  return (
    <>
      {/* Dynamic Autopilot Composition — accepts any tool/round props via CLI --props */}
      <Composition
        id="DynamicReel"
        component={DdwflyReel}
        durationInFrames={(sampleTiming?.durationInFrames ?? 600) + INTRO_OFFSET}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{ ...sampleReel.props, timing: sampleTiming, introVariant: "D" }}
        calculateMetadata={({ props }) => {
          const total = (props.timing?.durationInFrames ?? 600) + INTRO_OFFSET;
          return {
            durationInFrames: Math.max(150, total),
          };
        }}
      />

      {/* 3 Quick 5-Second Opening Previews (Netflix Intro + Dissolve into Main Reel) */}
      {INTRO_DEMOS.map((d) => (
        <Composition
          key={d.id}
          id={d.id}
          component={DdwflyReel}
          durationInFrames={150}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{ ...sampleReel.props, timing: sampleTiming, introVariant: d.variant }}
        />
      ))}

      {/* Full Reels Presets (Rotating all 3 Netflix Intro variants automatically) */}
      {PRESETS.map((p, idx) => {
        const timing = VOICE_TIMINGS[p.id];
        const introPool: IntroVariant[] = ["D", "DDWFLY", "DDWFLY.COM"];
        const introVariant = introPool[idx % introPool.length];
        return (
          <Composition
            key={p.id}
            id={p.id}
            component={DdwflyReel}
            durationInFrames={(timing?.durationInFrames ?? 600) + INTRO_OFFSET}
            fps={30}
            width={1080}
            height={1920}
            defaultProps={{ ...p.props, timing, introVariant }}
          />
        );
      })}
    </>
  );
};
