import type { Metadata } from "next";
import { Instrument_Sans } from "next/font/google";

import "@/app/globals.css";
import { ToastProvider } from "@/components/ui/toast";

const instrumentSans = Instrument_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "docsrag",
  description: "Grounded question answering over technical documentation.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={instrumentSans.variable}>
        <ToastProvider>{children}</ToastProvider>
      </body>
    </html>
  );
}
