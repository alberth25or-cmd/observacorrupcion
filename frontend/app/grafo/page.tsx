'use client';

import { useEffect, useRef, useState } from 'react';

type GraphData = {
  nodes: Array<{ id: string; label: string; properties: Record<string, unknown> }>;
  edges: Array<{ id: string; type: string; properties: Record<string, unknown> }>;
};

export default function GrafoPage() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [data, setData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/graph/export?format=json')
      .then((res) => {
        if (!res.ok) throw new Error('Error al cargar grafo');
        return res.json();
      })
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!data || !containerRef.current || typeof window === 'undefined') return;
    const cytoscape = require('cytoscape');
    const elements: { group: string; data: Record<string, unknown> }[] = [];
    const nodeIds = new Set<string>();
    data.nodes.forEach((n) => {
      nodeIds.add(n.id);
      elements.push({ group: 'nodes', data: { id: n.id, label: (n.label || n.id) as string } });
    });
    data.edges.forEach((e) => {
      const edge = e as { id: string; source?: string; target?: string; type?: string };
      const src = edge.source;
      const tgt = edge.target;
      if (src && tgt && (nodeIds.has(src) || nodeIds.has(tgt))) {
        elements.push({ group: 'edges', data: { id: edge.id, source: src, target: tgt } });
      }
    });
    if (elements.length === 0) return;
    try {
      const cy = cytoscape({
        container: containerRef.current,
        elements,
        style: [
          { selector: 'node', style: { 'background-color': '#f59e0b', label: 'data(label)', 'text-valign': 'center' } },
          { selector: 'edge', style: { 'line-color': '#78716c', 'target-arrow-color': '#78716c', 'curve-style': 'bezier' } },
        ],
        layout: { name: 'cose', animate: false },
      });
      return () => cy.destroy();
    } catch (_) {
      setError('Error al dibujar grafo. ¿Hay nodos/aristas en Neo4j?');
    }
  }, [data]);

  if (loading) return <div className="p-8">Cargando grafo...</div>;
  if (error) return <div className="p-8 text-amber-400">{error}</div>;
  if (!data) return null;

  return (
    <div className="h-screen flex flex-col">
      <header className="border-b border-stone-700 px-6 py-4">
        <h1 className="text-xl font-semibold">Grafo de relaciones</h1>
        <p className="text-stone-400 text-sm">{data.nodes.length} nodos, {data.edges.length} aristas</p>
      </header>
      <div ref={containerRef} className="flex-1 min-h-0 w-full" style={{ minHeight: 400 }} />
    </div>
  );
}
