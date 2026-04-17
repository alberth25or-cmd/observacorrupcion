'use client';

import Link from 'next/link';

export default function ReportesPage() {
  return (
    <div className="min-h-screen">
      <header className="border-b border-stone-700 px-6 py-4 flex items-center gap-4">
        <Link href="/" className="text-stone-400 hover:text-stone-100">← Inicio</Link>
        <h1 className="text-xl font-semibold">Reportes y exportación</h1>
      </header>
      <div className="max-w-2xl mx-auto p-6 space-y-6">
        <section>
          <h2 className="text-lg font-medium text-amber-400 mb-2">Reporte ejecutivo</h2>
          <p className="text-stone-400 text-sm mb-2">
            Generado por el pipeline (PDF). Descarga desde la API.
          </p>
          <a href="/api/reports/executive" target="_blank" rel="noreferrer" className="text-amber-400 hover:underline">
            /api/reports/executive
          </a>
        </section>
        <section>
          <h2 className="text-lg font-medium text-amber-400 mb-2">Exportar datos</h2>
          <ul className="text-stone-400 text-sm space-y-1">
            <li>• Grafo (JSON): <a href="/api/graph/export" className="text-amber-400 hover:underline">/api/graph/export</a></li>
            <li>• CSV: implementar en backend según dataset (contratos, donaciones).</li>
          </ul>
        </section>
      </div>
    </div>
  );
}
