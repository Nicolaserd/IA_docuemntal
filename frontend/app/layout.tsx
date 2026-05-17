import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "UdeC Planeación QA",
  description:
    "Chat con la IA entrenada sobre los documentos de Gestión de Planeación Institucional de la Universidad de Cundinamarca.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es">
      <body className="min-h-full">{children}</body>
    </html>
  );
}
