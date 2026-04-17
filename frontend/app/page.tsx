'use client';

import Link from 'next/link';

export default function Home() {
  return (
    <main className="min-h-screen bg-stone-950 text-stone-100 font-sans">
      <header className="border-b border-stone-700 px-6 py-4">
        <h1 className="text-2xl font-semibold">Observa Corrupción</h1>
        <p className="text-stone-400 text-sm mt-1">
          Análisis de datos públicos para detectar posibles irregularidades en la gestión pública
        </p>
      </header>
      <div className="max-w-4xl mx-auto px-6 py-12">
        <section className="grid gap-6 md:grid-cols-2">
          <Link
            href="/dashboard"
            className="block p-6 rounded-lg border border-stone-700 hover:border-amber-600/50 hover:bg-stone-900/50 transition"
          >
            <h2 className="text-lg font-medium text-amber-400">Dashboard</h2>
            <p className="text-stone-400 text-sm mt-2">
              Indicadores y resumen de patrones detectados
            </p>
          </Link>
          <Link
            href="/grafo"
            className="block p-6 rounded-lg border border-stone-700 hover:border-amber-600/50 hover:bg-stone-900/50 transition"
          >
            <h2 className="text-lg font-medium text-amber-400">Grafo de relaciones</h2>
            <p className="text-stone-400 text-sm mt-2">
              Visualización interactiva de personas, empresas y contratos
            </p>
          </Link>
          <Link
            href="/patrones"
            className="block p-6 rounded-lg border border-stone-700 hover:border-amber-600/50 hover:bg-stone-900/50 transition"
          >
            <h2 className="text-lg font-medium text-amber-400">Patrones detectados</h2>
            <p className="text-stone-400 text-sm mt-2">
              Listado de hallazgos y severidad
            </p>
          </Link>
          <Link
            href="/reportes"
            className="block p-6 rounded-lg border border-stone-700 hover:border-amber-600/50 hover:bg-stone-900/50 transition"
          >
            <h2 className="text-lg font-medium text-amber-400">Reportes</h2>
            <p className="text-stone-400 text-sm mt-2">
              Reporte ejecutivo y exportación CSV/JSON
            </p>
          </Link>
        </section>
      </div>
    </main>
  );
}
