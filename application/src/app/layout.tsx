import type { Metadata } from "next";
import "./globals.css";
import Layout from "@/components/layout/Layout";

export const metadata: Metadata = {
  title: "Whoop Pledge - Fitness Commitment Platform",
  description: "A platform for creating and tracking fitness pledges with Whoop device integration",
  icons: {
    icon: '/whoop/Puck/WHOOP Puck Black.png',
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">
        <Layout>
          {children}
        </Layout>
      </body>
    </html>
  );
}
