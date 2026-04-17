'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

export default function DashboardPage() {
  const [scores, setScores] = useState<{ entity_type: string; entity_id: string; score: number }[]>([]);
  const [patternCount, setPatternCount] = useState<number>(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetch('/api/risk-scores?limit=10').then((r) => r.ok ? r.json() : { scores: [] }),
      fetch('/api/patterns?limit=1').then((r) => r.ok ? r.json() : { count: 0 }),
    ]).then(([scoresRes, patternsRes]) => {
      setScores(scoresRes.scores || []);
      setPatternCount(patternsRes.count ?? 0);
    }).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8">Cargando...</div>;

  return (
    <div className="min-h-screen">
      <header className="border-b border-stone-700 px-6 py-4 flex items-center gap-4">
        <Link href="/" className="text-stone-400 hover:text-stone-100">Inicio</Link>
        <h1 className="text-xl font-semibold">Dashboard</h1>
      </header>
      <div className="max-w-4xl mx-auto p-6 space-y-8">
        <section>
          <h2 className="text-lg font-medium text-amber-400 mb-2">Resumen</h2>
          <p className="text-stone-400">Patrones detectados: <strong>{patternCount}</strong></p>
        </section>
        <section>
          <h2 className="text-lg font-medium text-amber-400 mb-4">Top 10 riesgo</h2>
          <ul className="space-y-2">
            {scores.length === 0 && <li className="text-stone-500">Sin datos. Ejecuta el pipeline ETL.</li>}
            {scores.map((s) => (
              <li key={s.entity_id} className="flex justify-between py-2 border-b border-stone-800">
                <span>{s.entity_type}: {s.entity_id}</span>
                <span className="text-amber-400 font-mono">{Number(s.score).toFixed(1)}</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
