import "./globals.css";

export const metadata = {
  title: "GrowKaro | Adaptive Ad & AI Inference Optimization Platform",
  description:
    "GrowKaro platform combining Multi-Armed Bandit ad optimization, GrowScore analytics, rank-weighted budget allocation, and self-optimizing adaptive AI routing.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
