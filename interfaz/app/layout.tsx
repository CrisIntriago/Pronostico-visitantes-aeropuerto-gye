import type { Metadata } from "next";
import "./estilos.css";

export const metadata: Metadata = { title: "Pronóstico de entradas GYE" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
