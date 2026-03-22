import type { Metadata } from "next";
import { Inter } from "next/font/google";
import CopilotProvider from "./CopilotProvider";
import "@copilotkit/react-ui/styles.css";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Codebase Agent",
  description: "AI-powered codebase investigation assistant",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} bg-gray-950 text-gray-100 antialiased`}>
        <CopilotProvider>
          {children}
        </CopilotProvider>
      </body>
    </html>
  );
}
