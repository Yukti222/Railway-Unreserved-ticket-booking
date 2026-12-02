import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RailSwift | Unreserved rail travel",
  description: "A clear, lightweight utility for unreserved rail journeys in India.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-IN" className="h-full antialiased">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
