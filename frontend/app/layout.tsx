import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Observa Corrupción',
  description: 'Plataforma de análisis de datos públicos - Perú',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="es">
      <body className="antialiased">{children}</body>
    </html>
  );
}
