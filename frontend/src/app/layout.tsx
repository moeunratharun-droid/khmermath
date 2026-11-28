import type { Metadata, Viewport } from "next";
import { Inter, Kantumruy_Pro } from "next/font/google";
import "katex/dist/katex.min.css";
import "./globals.css";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  display: "swap",
});

const kantumruyPro = Kantumruy_Pro({
  variable: "--font-kantumruy-pro",
  subsets: ["khmer", "latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "KhmerMath — កម្មវិធីដោះស្រាយគណិតវិទ្យា",
  description:
    "Mobile-first math solver for the Cambodian MoEYS curriculum with SymPy-verified formal Khmer exam solutions.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: dark)", color: "#000000" },
    { media: "(prefers-color-scheme: light)", color: "#F8FAFC" },
  ],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="km"
      suppressHydrationWarning
      className={`${inter.variable} ${kantumruyPro.variable} dark h-full antialiased`}
    >
      <body className="min-h-full bg-[#F8FAFC] text-[#0F172A] dark:bg-[#000000] dark:text-[#FAFAFA] flex flex-col transition-colors duration-150">
        {children}
      </body>
    </html>
  );
}
