import { useEffect, useRef, useState } from 'react';
import cytoscape from 'cytoscape';
import { useAppStore } from '../store';
import { getGraphNetworks, getEntityLinks } from '../api';

// Color map for node groups
const GROUP_COLORS: Record<string, string> = {
  case: '#3b82f6',
  accused: '#ef4444',
  victim: '#f59e0b',
  complainant: '#a78bfa',
  station: '#10b981',
  district: '#22d3ee',
  default: '#64748b',
};

export default function GraphCanvas() {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);
  const { graphData, setGraphData, setSelectedEntity, selectedCase } = useAppStore();
  const [nodeCount, setNodeCount] = useState(0);

  // Initialize Cytoscape
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      style: [
        {
          selector: 'node',
          style: {
            label: 'data(label)',
            'background-color': 'data(color)',
            color: '#e8ecf4',
            'font-size': '9px',
            'font-family': 'Inter, sans-serif',
            'text-valign': 'bottom',
            'text-margin-y': 6,
            'text-outline-color': '#0a0e1a',
            'text-outline-width': 2,
            width: 'data(size)',
            height: 'data(size)',
            'border-width': 2,
            'border-color': 'data(borderColor)',
            'overlay-opacity': 0,
          },
        },
        {
          selector: 'edge',
          style: {
            width: 1.5,
            'line-color': 'rgba(99, 117, 155, 0.3)',
            'curve-style': 'bezier',
            label: 'data(label)',
            'font-size': '7px',
            color: '#64748b',
            'text-rotation': 'autorotate',
            'text-outline-color': '#0a0e1a',
            'text-outline-width': 1.5,
            'overlay-opacity': 0,
          },
        },
        {
          selector: 'node:selected',
          style: {
            'border-width': 3,
            'border-color': '#22d3ee',
            'background-color': '#22d3ee',
          },
        },
        {
          selector: 'edge:selected',
          style: {
            'line-color': '#22d3ee',
            width: 3,
          },
        },
      ],
      layout: { name: 'cose', animate: true, animationDuration: 800 },
      minZoom: 0.2,
      maxZoom: 3,
    });

    cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      setSelectedEntity({
        id: node.id(),
        type: node.data('group') || 'unknown',
        data: node.data(),
      });
    });

    cyRef.current = cy;

    return () => {
      cy.destroy();
    };
  }, [setSelectedEntity]);

  // Update graph when data changes
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !graphData) return;

    cy.elements().remove();

    const elements: cytoscape.ElementDefinition[] = [];

    // Add nodes
    (graphData.nodes || []).forEach((node: any) => {
      const group = node.group || 'default';
      const color = GROUP_COLORS[group] || GROUP_COLORS.default;
      const isCase = group === 'case';
      const size = isCase ? 30 : group === 'accused' ? 24 : 18;

      elements.push({
        data: {
          id: node.id,
          label: (node.display_name || node.id).substring(0, 20),
          color,
          borderColor: color,
          size,
          group,
          ...node.properties,
        },
      });
    });

    // Add edges
    (graphData.edges || []).forEach((edge: any, i: number) => {
      elements.push({
        data: {
          id: `edge_${i}`,
          source: edge.source,
          target: edge.target,
          label: edge.relationship || '',
        },
      });
    });

    if (elements.length > 0) {
      cy.add(elements);
      cy.layout({
        name: elements.length > 100 ? 'concentric' : 'cose',
        animate: true,
        animationDuration: 600,
      } as any).run();
      cy.fit(undefined, 40);
    }

    setNodeCount(graphData.nodes?.length || 0);
  }, [graphData]);

  // Load initial data (criminal networks)
  useEffect(() => {
    if (!graphData) {
      loadNetworks();
    }
  }, []);

  const loadNetworks = async () => {
    try {
      const data = await getGraphNetworks(2);
      if (data.networks?.length > 0) {
        const nodes: any[] = [];
        const edges: any[] = [];
        const seen = new Set<string>();

        // Take top 3 networks for a cleaner initial view
        data.networks.slice(0, 3).forEach((net: any, ni: number) => {
          const groupColors = ['accused', 'victim', 'complainant'];
          const group = groupColors[ni % groupColors.length];

          // Add member nodes
          const memberIds: string[] = [];
          net.members?.slice(0, 12).forEach((m: any) => {
            if (!seen.has(m.id)) {
              seen.add(m.id);
              memberIds.push(m.id);
              nodes.push({
                id: m.id,
                display_name: m.name || m.id,
                group: 'accused',
                properties: { age: m.age, degree: m.degree, network: ni },
              });
            }
          });

          // Add case nodes
          const caseIds: string[] = [];
          net.case_ids?.slice(0, 8).forEach((cid: string) => {
            if (!seen.has(cid)) {
              seen.add(cid);
              caseIds.push(cid);
              nodes.push({
                id: cid,
                display_name: cid.replace('case_', 'Case '),
                group: 'case',
                properties: { network: ni },
              });
            }
          });

          // Connect all members to each other (co-accused)
          for (let i = 0; i < memberIds.length; i++) {
            for (let j = i + 1; j < memberIds.length; j++) {
              edges.push({
                source: memberIds[i],
                target: memberIds[j],
                relationship: 'CO_ACCUSED',
              });
            }
            // Connect each member to the first case in their network
            if (caseIds.length > 0) {
              edges.push({
                source: memberIds[i],
                target: caseIds[i % caseIds.length],
                relationship: 'ACCUSED_IN',
              });
            }
          }
        });

        setGraphData({ nodes, edges });
      }
    } catch (err) {
      console.error('Failed to load networks:', err);
    }
  };

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.3);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.7);
  const handleFit = () => cyRef.current?.fit(undefined, 40);
  const handleReset = () => {
    setGraphData(null);
    loadNetworks();
  };

  return (
    <>
      <div className="panel-header">
        <h3><span className="icon">🔗</span> Knowledge Graph</h3>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>{nodeCount} nodes</span>
        </div>
      </div>
      <div style={{ flex: 1, position: 'relative' }}>
        <div ref={containerRef} className="graph-container" />
        <div className="graph-controls">
          <button className="graph-btn" onClick={handleZoomIn} title="Zoom In">+</button>
          <button className="graph-btn" onClick={handleZoomOut} title="Zoom Out">-</button>
          <button className="graph-btn" onClick={handleFit} title="Fit">Fit</button>
          <button className="graph-btn" onClick={handleReset} title="Reset">Reset</button>
        </div>

        {!graphData && (
          <div className="empty-state" style={{ position: 'absolute', inset: 0 }}>
            <div className="empty-icon">🕸️</div>
            <div className="empty-text">Ask a query to visualize the knowledge graph</div>
          </div>
        )}

        {/* Legend */}
        <div style={{
          position: 'absolute', bottom: 8, left: 8,
          display: 'flex', gap: '8px', flexWrap: 'wrap',
        }}>
          {Object.entries(GROUP_COLORS).filter(([k]) => k !== 'default').map(([group, color]) => (
            <div key={group} style={{
              display: 'flex', alignItems: 'center', gap: '4px',
              fontSize: '0.65rem', color: 'var(--text-muted)',
            }}>
              <div style={{ width: 8, height: 8, borderRadius: '50%', background: color }} />
              {group}
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
