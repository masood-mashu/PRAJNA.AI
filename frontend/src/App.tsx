import { useEffect, useState } from 'react';
import { useAppStore } from './store';
import { getOverviewStats } from './api';
import ChatPanel from './components/ChatPanel';
import GraphCanvas from './components/GraphCanvas';
import MapView from './components/MapView';
import TimelineChart from './components/TimelineChart';
import CaseExplorer from './components/CaseExplorer';
import './index.css';

function App() {
  const { stats, setStats } = useAppStore();
  const [activeBottomTab, setActiveBottomTab] = useState<'timeline' | 'cases'>('timeline');

  useEffect(() => {
    getOverviewStats()
      .then(setStats)
      .catch((err) => console.error('Failed to load stats:', err));
  }, [setStats]);

  const formatNum = (n: number) => {
    if (!n) return '0';
    if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
    return n.toString();
  };

  return (
    <div className="app-container">
      {/* ═══ Header ═══ */}
      <header className="app-header">
        <div className="brand">
          <div className="brand-logo">P</div>
          <div>
            <div className="brand-name">PRAJNA</div>
            <div className="brand-subtitle">Crime Intelligence OS &bull; KSP</div>
          </div>
        </div>

        <div className="header-stats">
          <div className="header-stat">
            <div className="stat-value">{formatNum(stats?.total_cases || 0)}</div>
            <div className="stat-label">Cases</div>
          </div>
          <div className="header-stat">
            <div className="stat-value">{formatNum(stats?.total_accused || 0)}</div>
            <div className="stat-label">Accused</div>
          </div>
          <div className="header-stat">
            <div className="stat-value">{formatNum(stats?.total_arrests || 0)}</div>
            <div className="stat-label">Arrests</div>
          </div>
          <div className="header-stat">
            <div className="stat-value">{stats?.total_districts || 0}</div>
            <div className="stat-label">Districts</div>
          </div>
          <div className="header-stat">
            <div className="stat-value">{formatNum(stats?.total_stations || 0)}</div>
            <div className="stat-label">Stations</div>
          </div>
          <div className="header-stat">
            <div className="stat-value">{formatNum(stats?.graph_stats?.total_nodes || 0)}</div>
            <div className="stat-label">Graph Nodes</div>
          </div>
        </div>
      </header>

      {/* ═══ Main Content ═══ */}
      <main className="app-main">
        {/* Left: Chat Panel */}
        <div className="panel chat-panel">
          <ChatPanel />
        </div>

        {/* Center Top: Graph Canvas */}
        <div className="panel graph-panel">
          <GraphCanvas />
        </div>

        {/* Right Top: Map View */}
        <div className="panel map-panel">
          <MapView />
        </div>

        {/* Bottom: Timeline / Case Explorer */}
        <div className="panel timeline-panel">
          <div className="panel-header">
            <div className="tab-group">
              <button
                className={`tab-btn ${activeBottomTab === 'timeline' ? 'active' : ''}`}
                onClick={() => setActiveBottomTab('timeline')}
              >
                Crime Timeline
              </button>
              <button
                className={`tab-btn ${activeBottomTab === 'cases' ? 'active' : ''}`}
                onClick={() => setActiveBottomTab('cases')}
              >
                Case Explorer
              </button>
            </div>
          </div>
          <div className="panel-body" style={{ padding: 0 }}>
            {activeBottomTab === 'timeline' ? <TimelineChart /> : <CaseExplorer />}
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
