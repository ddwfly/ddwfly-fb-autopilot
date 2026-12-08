export interface CaptionCue {
  startFrame: number;
  endFrame: number;
  text: string;
}

export interface VoiceTiming {
  durationInFrames: number;
  s2Start: number;
  b1Start: number;
  b2Start: number;
  b3Start: number;
  s3Start: number;
  s4Start: number;
  captions: CaptionCue[];
}

export const VOICE_TIMINGS: Record<string, VoiceTiming> = {
  "Reel-PdfTools": {
    "durationInFrames": 940,
    "s2Start": 204,
    "b1Start": 209,
    "b2Start": 335,
    "b3Start": 447,
    "s3Start": 580,
    "s4Start": 737,
    "captions": [
      {
        "startFrame": 9,
        "endFrame": 98,
        "text": "Jangan bayar fotocopy Sekarang"
      },
      {
        "startFrame": 94,
        "endFrame": 132,
        "text": "edit dan tanda tangan"
      },
      {
        "startFrame": 128,
        "endFrame": 177,
        "text": "PDF bisa langsung di"
      },
      {
        "startFrame": 172,
        "endFrame": 249,
        "text": "HP Gabung KTP depan"
      },
      {
        "startFrame": 245,
        "endFrame": 293,
        "text": "belakang jadi satu lembar"
      },
      {
        "startFrame": 289,
        "endFrame": 370,
        "text": "PDF Geser tanda tangan"
      },
      {
        "startFrame": 366,
        "endFrame": 411,
        "text": "digital pas di atas"
      },
      {
        "startFrame": 406,
        "endFrame": 499,
        "text": "garis Kompres berkas CPNS"
      },
      {
        "startFrame": 494,
        "endFrame": 537,
        "text": "dan OCR scan teks"
      },
      {
        "startFrame": 533,
        "endFrame": 625,
        "text": "otomatis Seratus persen privasi"
      },
      {
        "startFrame": 621,
        "endFrame": 690,
        "text": "aman tanpa login dan"
      },
      {
        "startFrame": 685,
        "endFrame": 769,
        "text": "gratis selamanya Coba sekarang"
      },
      {
        "startFrame": 765,
        "endFrame": 817,
        "text": "di tools dot ddwfly"
      },
      {
        "startFrame": 813,
        "endFrame": 831,
        "text": "dot com."
      },
      {
        "startFrame": 826,
        "endFrame": 865,
        "text": "Link ada di komentar"
      },
      {
        "startFrame": 861,
        "endFrame": 884,
        "text": "pertama"
      }
    ]
  },
  "Reel-YouTubeSRT": {
    "durationInFrames": 946,
    "s2Start": 173,
    "b1Start": 178,
    "b2Start": 300,
    "b3Start": 434,
    "s3Start": 577,
    "s4Start": 743,
    "captions": [
      {
        "startFrame": 9,
        "endFrame": 53,
        "text": "Malas ngetik ulang video"
      },
      {
        "startFrame": 49,
        "endFrame": 119,
        "text": "YouTube Ubah jadi teks"
      },
      {
        "startFrame": 115,
        "endFrame": 160,
        "text": "bersih hanya tiga detik"
      },
      {
        "startFrame": 178,
        "endFrame": 218,
        "text": "Salin teks bersih dan"
      },
      {
        "startFrame": 214,
        "endFrame": 271,
        "text": "terjemahkan ke Indonesia atau"
      },
      {
        "startFrame": 267,
        "endFrame": 337,
        "text": "Arab Rekam suara bicara"
      },
      {
        "startFrame": 333,
        "endFrame": 395,
        "text": "langsung jadi subtitle SRT"
      },
      {
        "startFrame": 391,
        "endFrame": 484,
        "text": "buat CapCut Edit konversi"
      },
      {
        "startFrame": 490,
        "endFrame": 539,
        "text": "dan geser timing subtitle"
      },
      {
        "startFrame": 535,
        "endFrame": 610,
        "text": "dengan mudah Seratus persen"
      },
      {
        "startFrame": 606,
        "endFrame": 682,
        "text": "privasi aman tanpa aplikasi"
      },
      {
        "startFrame": 686,
        "endFrame": 761,
        "text": "dan gratis selamanya Coba"
      },
      {
        "startFrame": 757,
        "endFrame": 796,
        "text": "sekarang di tools dot"
      },
      {
        "startFrame": 791,
        "endFrame": 837,
        "text": "ddwfly dot com."
      },
      {
        "startFrame": 832,
        "endFrame": 872,
        "text": "Link ada di komentar"
      },
      {
        "startFrame": 867,
        "endFrame": 890,
        "text": "pertama"
      }
    ]
  },
  "Reel-StructCalc": {
    "durationInFrames": 974,
    "s2Start": 186,
    "b1Start": 191,
    "b2Start": 323,
    "b3Start": 479,
    "s3Start": 618,
    "s4Start": 770,
    "captions": [
      {
        "startFrame": 9,
        "endFrame": 58,
        "text": "Anak Teknik Sipil wajib"
      },
      {
        "startFrame": 54,
        "endFrame": 129,
        "text": "simpan Hitung plat lantai"
      },
      {
        "startFrame": 125,
        "endFrame": 164,
        "text": "dan balok beton satu"
      },
      {
        "startFrame": 160,
        "endFrame": 224,
        "text": "klik Hitung plat lantai"
      },
      {
        "startFrame": 220,
        "endFrame": 266,
        "text": "dua arah lengkap kontrol"
      },
      {
        "startFrame": 262,
        "endFrame": 349,
        "text": "lendutan SNI Lihat grafik"
      },
      {
        "startFrame": 344,
        "endFrame": 399,
        "text": "rasio keamanan ala ETABS"
      },
      {
        "startFrame": 395,
        "endFrame": 440,
        "text": "dan denah CAD dua"
      },
      {
        "startFrame": 436,
        "endFrame": 521,
        "text": "dimensi Otomatis hitung volume"
      },
      {
        "startFrame": 517,
        "endFrame": 561,
        "text": "beton dan kebutuhan besi"
      },
      {
        "startFrame": 557,
        "endFrame": 606,
        "text": "lonjor dua belas meter"
      },
      {
        "startFrame": 623,
        "endFrame": 675,
        "text": "Diproses lokal di browser"
      },
      {
        "startFrame": 679,
        "endFrame": 736,
        "text": "tanpa login dan gratis"
      },
      {
        "startFrame": 732,
        "endFrame": 805,
        "text": "selamanya Coba sekarang di"
      },
      {
        "startFrame": 801,
        "endFrame": 857,
        "text": "tools dot ddwfly dot"
      },
      {
        "startFrame": 853,
        "endFrame": 864,
        "text": "com."
      },
      {
        "startFrame": 860,
        "endFrame": 899,
        "text": "Link ada di komentar"
      },
      {
        "startFrame": 895,
        "endFrame": 918,
        "text": "pertama"
      }
    ]
  },
  "Reel-KPR": {
    "durationInFrames": 915,
    "s2Start": 166,
    "b1Start": 171,
    "b2Start": 285,
    "b3Start": 441,
    "s3Start": 554,
    "s4Start": 711,
    "captions": [
      {
        "startFrame": 9,
        "endFrame": 61,
        "text": "Mau ambil KPR rumah"
      },
      {
        "startFrame": 79,
        "endFrame": 124,
        "text": "Cek dulu total bunganya"
      },
      {
        "startFrame": 119,
        "endFrame": 197,
        "text": "biar tidak kaget Simulasikan"
      },
      {
        "startFrame": 193,
        "endFrame": 240,
        "text": "bunga fixed dan floating"
      },
      {
        "startFrame": 235,
        "endFrame": 309,
        "text": "secara akurat Hitung uang"
      },
      {
        "startFrame": 305,
        "endFrame": 382,
        "text": "muka cicilan bulanan sampai"
      },
      {
        "startFrame": 378,
        "endFrame": 452,
        "text": "total bunga lunas Cek"
      },
      {
        "startFrame": 448,
        "endFrame": 508,
        "text": "estimasi gaji minimum sebelum"
      },
      {
        "startFrame": 504,
        "endFrame": 578,
        "text": "ajukan ke bank Seratus"
      },
      {
        "startFrame": 574,
        "endFrame": 634,
        "text": "persen privasi aman tanpa"
      },
      {
        "startFrame": 630,
        "endFrame": 698,
        "text": "daftar dan gratis selamanya"
      },
      {
        "startFrame": 716,
        "endFrame": 758,
        "text": "Coba sekarang di tools"
      },
      {
        "startFrame": 754,
        "endFrame": 805,
        "text": "dot ddwfly dot com."
      },
      {
        "startFrame": 801,
        "endFrame": 840,
        "text": "Link ada di komentar"
      },
      {
        "startFrame": 836,
        "endFrame": 858,
        "text": "pertama"
      }
    ]
  },
  "Reel-Putaran2-Top3": {
    "durationInFrames": 996,
    "s2Start": 131,
    "b1Start": 136,
    "b2Start": 295,
    "b3Start": 430,
    "s3Start": 597,
    "s4Start": 761,
    "captions": [
      {
        "startFrame": 9,
        "endFrame": 57,
        "text": "Tiga tool gratis wajib"
      },
      {
        "startFrame": 52,
        "endFrame": 94,
        "text": "buat anak kantoran dan"
      },
      {
        "startFrame": 90,
        "endFrame": 189,
        "text": "pelamar kerja Pertama PDF"
      },
      {
        "startFrame": 184,
        "endFrame": 231,
        "text": "Tools untuk gabung KTP"
      },
      {
        "startFrame": 227,
        "endFrame": 261,
        "text": "dan tanda tangan di"
      },
      {
        "startFrame": 257,
        "endFrame": 353,
        "text": "HP Kedua Kompres Gambar"
      },
      {
        "startFrame": 349,
        "endFrame": 397,
        "text": "untuk perkecil foto tanpa"
      },
      {
        "startFrame": 393,
        "endFrame": 495,
        "text": "pecah Ketiga Kalkulator PPh"
      },
      {
        "startFrame": 490,
        "endFrame": 531,
        "text": "dua satu untuk cek"
      },
      {
        "startFrame": 526,
        "endFrame": 619,
        "text": "gaji bersih otomatis Semua"
      },
      {
        "startFrame": 615,
        "endFrame": 666,
        "text": "diproses lokal di browser"
      },
      {
        "startFrame": 670,
        "endFrame": 727,
        "text": "tanpa login dan gratis"
      },
      {
        "startFrame": 723,
        "endFrame": 798,
        "text": "selamanya Buka tools dot"
      },
      {
        "startFrame": 793,
        "endFrame": 860,
        "text": "ddwfly dot com sekarang"
      },
      {
        "startFrame": 878,
        "endFrame": 920,
        "text": "Link ada di komentar"
      },
      {
        "startFrame": 915,
        "endFrame": 940,
        "text": "pertama"
      }
    ]
  }
};
