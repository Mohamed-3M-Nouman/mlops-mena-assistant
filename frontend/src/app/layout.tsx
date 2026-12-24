import type { Metadata, Viewport } from "next";
import { IBM_Plex_Sans_Arabic, Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans",
  display: "swap",
});

const ibmPlexArabic = IBM_Plex_Sans_Arabic({
  subsets: ["arabic", "latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-arabic",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://mlops-mena-assistant.vercel.app"),
  title: "MLOps MENA Assistant",
  description:
    "اسأل مساعد مجتمع MLOps MENA بالعربي أو الإنجليزي عن الأكاديمية، الكورسات، خرائط التعلّم، ونادي الكتاب والأوراق البحثية. Ask about courses, roadmaps, clubs, and community policies.",
  openGraph: {
    type: "website",
    url: "https://mlops-mena-assistant.vercel.app/",
    siteName: "MLOps MENA",
    title: "MLOps MENA Assistant",
    description:
      "مساعد مجتمع MLOps MENA الذكي — اسأل بالعربي أو الإنجليزي عن الكورسات، خرائط التعلّم، ونادي الكتاب والأوراق البحثية.",
    images: [
      {
        url: "/og-image.jpg",
        width: 1200,
        height: 630,
        alt: "MLOps MENA Assistant",
        type: "image/jpeg",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "MLOps MENA Assistant",
    description:
      "مساعد مجتمع MLOps MENA الذكي — اسأل بالعربي أو الإنجليزي عن الكورسات، خرائط التعلّم، ونادي الكتاب والأوراق البحثية.",
    images: ["/og-image.jpg"],
  },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#fafbfd" },
    { media: "(prefers-color-scheme: dark)", color: "#08142e" },
  ],
};

const INIT_SCRIPT = `
(() => {
  try {
    const t = localStorage.getItem("mlops_mena_theme");
    if (t === "dark") document.documentElement.classList.add("dark");
    const l = localStorage.getItem("mlops_mena_lang");
    if (l === "ar") {
      document.documentElement.lang = "ar";
      document.documentElement.dir = "rtl";
    }
  } catch {}
})();
`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      dir="ltr"
      suppressHydrationWarning
      className={`${inter.variable} ${ibmPlexArabic.variable} ${jetbrainsMono.variable}`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: INIT_SCRIPT }} />
      </head>
      <body className="antialiased selection:bg-[#33cec0]/25 selection:text-[var(--fg)]">
        {children}
      </body>
    </html>
  );
}
