'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

type Pattern = {
  pattern_type: string;
  description: string;
  entity_ids: Record<string, unknown>;
  evidence: Record<string, unknown>[];
  severity: string;
};

export default function PatronesPage() {
  const [patterns, setPatterns] = useState<Pattern[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/patterns?limit=100')
      .then((r) => r.ok ? r.json() : { patterns: [] })
      .then((d) => setPatterns(d.patterns || []))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8">Cargando...</div>;

  return (
    <div className="min-h-screen">
      <header className="border-b border-stone-700 px-6 py-4 flex items-center gap-4">
        <Link href="/" className="text-stone-400 hover:text-stone-100">← Inicio</Link>
        <h1 className="text-xl font-semibold">Patrones detectados</h1>
      </header>
      <div className="max-w-4xl mx-auto p-6">
        {patterns.length === 0 && (
          <p className="text-stone-500">No hay patrones. Ejecuta el ETL y carga datos en Neo4j.</p>
        )}
        <ul className="space-y-4">
          {patterns.map((p, i) => (
            <li key={i} className="border border-stone-700 rounded-lg p-4">
              <div className="flex justify-between items-start">
                <h3 className="font-medium text-amber-400">{p.pattern_type}</h3>
                <span className={`text-xs px-2 py-1 rounded ${p.severity === 'high' ? 'bg-red-900/50' : 'bg-stone-700'}`}>{p.severity}</span>
              </div>
              <p className="text-stone-400 text-sm mt-1">{p.description}</p>
              {Object.keys(p.entity_ids || {}).length > 0 && (
                <pre className="text-xs mt-2 text-stone-500 overflow-auto">{JSON.stringify(p.entity_ids)}</pre>
              )}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
