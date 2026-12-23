import type { Metadata } from "next";
import Link from "next/link";
import { ThemeToggle } from "@/components/ThemeToggle";
import "./globals.css";

export const metadata: Metadata = {
  title: "llm-regression-testing",
  description: "Run history and quality gates for the banking RAG suite",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <header className="border-b border-slate-200 dark:border-line">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
            <div>
              <Link href="/" className="text-lg font-semibold tracking-tight">
                llm-regression-testing
              </Link>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Banking RAG quality history
              </p>
            </div>
            <nav className="flex items-center gap-4 text-sm">
              <Link href="/">Runs</Link>
              <Link href="/compare/">Compare</Link>
              <ThemeToggle />
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
