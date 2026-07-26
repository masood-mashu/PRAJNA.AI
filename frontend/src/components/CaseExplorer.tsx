import { useEffect, useState } from 'react';
import { getCases, getCaseDetail } from '../api';
import { useAppStore } from '../store';

export default function CaseExplorer() {
  const [cases, setCases] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const { setSelectedCase, setGraphData } = useAppStore();

  useEffect(() => {
    loadCases();
  }, [page]);

  const loadCases = async () => {
    setLoading(true);
    try {
      const data = await getCases({ page, per_page: 20, search: search || undefined });
      setCases(data.cases || []);
      setTotal(data.total || 0);
    } catch (err) {
      console.error('Failed to load cases:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = () => {
    setPage(1);
    loadCases();
  };

  const handleCaseClick = async (caseId: number) => {
    setSelectedCase(caseId);
    try {
      const detail = await getCaseDetail(caseId);
      if (detail.graph) {
        setGraphData(detail.graph);
      }
    } catch (err) {
      console.error('Failed to load case detail:', err);
    }
  };

  const getStatusBadge = (status: string) => {
    if (!status) return 'badge-blue';
    if (status.includes('Charge')) return 'badge-green';
    if (status.includes('Investigation')) return 'badge-amber';
    if (status.includes('Closed')) return 'badge-purple';
    if (status.includes('Undetected')) return 'badge-red';
    return 'badge-blue';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Search bar */}
      <div className="filter-bar">
        <input
          className="filter-input"
          placeholder="Search cases..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
          style={{ flex: 1 }}
        />
        <button className="graph-btn" onClick={handleSearch}>Search</button>
        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', alignSelf: 'center' }}>
          {total.toLocaleString()} cases
        </span>
      </div>

      {/* Table */}
      <div style={{ flex: 1, overflow: 'auto' }}>
        {loading ? (
          <div className="loading-overlay">
            <div className="loading-spinner" />
          </div>
        ) : (
          <table className="case-table">
            <thead>
              <tr>
                <th>Crime No</th>
                <th>Date</th>
                <th>Crime Type</th>
                <th>District</th>
                <th>Status</th>
                <th>Gravity</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((c) => (
                <tr key={c.CaseMasterID} onClick={() => handleCaseClick(c.CaseMasterID)}>
                  <td style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)', fontSize: '0.75rem' }}>
                    {c.CrimeNo}
                  </td>
                  <td>{c.CrimeRegisteredDate}</td>
                  <td>{c.crime_type || c.crime_group || '—'}</td>
                  <td>{c.district || '—'}</td>
                  <td>
                    <span className={`badge ${getStatusBadge(c.status)}`}>
                      {c.status || '—'}
                    </span>
                  </td>
                  <td>
                    <span className={`badge ${c.gravity === 'Heinous' ? 'badge-red' : 'badge-green'}`}>
                      {c.gravity || '—'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      <div style={{
        display: 'flex', justifyContent: 'center', alignItems: 'center',
        gap: '8px', padding: '8px', borderTop: '1px solid var(--border-primary)',
      }}>
        <button
          className="graph-btn"
          onClick={() => setPage(Math.max(1, page - 1))}
          disabled={page <= 1}
        >
          Prev
        </button>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          Page {page} of {Math.ceil(total / 20)}
        </span>
        <button
          className="graph-btn"
          onClick={() => setPage(page + 1)}
          disabled={page >= Math.ceil(total / 20)}
        >
          Next
        </button>
      </div>
    </div>
  );
}
