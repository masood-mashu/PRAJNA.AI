import { useEffect, useState } from 'react';
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip,
  CartesianGrid, BarChart, Bar, PieChart, Pie, Cell, Legend,
} from 'recharts';
import { useAppStore } from '../store';

const CHART_COLORS = [
  '#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981',
  '#22d3ee', '#ef4444', '#a78bfa', '#fb923c', '#84cc16',
];

export default function TimelineChart() {
  const { stats } = useAppStore();
  const [activeChart, setActiveChart] = useState<'trend' | 'district' | 'crime' | 'status'>('trend');

  if (!stats) {
    return (
      <div className="loading-overlay">
        <div className="loading-spinner" />
        <span>Loading analytics...</span>
      </div>
    );
  }

  const renderChart = () => {
    switch (activeChart) {
      case 'trend':
        return (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={stats.monthly_trend || []} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="trendGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.4} />
                  <stop offset="100%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(99,117,155,0.1)" />
              <XAxis
                dataKey="month"
                tick={{ fill: '#64748b', fontSize: 10 }}
                axisLine={{ stroke: 'rgba(99,117,155,0.2)' }}
              />
              <YAxis
                tick={{ fill: '#64748b', fontSize: 10 }}
                axisLine={{ stroke: 'rgba(99,117,155,0.2)' }}
              />
              <Tooltip
                contentStyle={{
                  background: '#1e2742',
                  border: '1px solid rgba(99,117,155,0.3)',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#e8ecf4',
                }}
              />
              <Area
                type="monotone"
                dataKey="count"
                stroke="#3b82f6"
                strokeWidth={2}
                fill="url(#trendGrad)"
                name="Cases"
              />
            </AreaChart>
          </ResponsiveContainer>
        );

      case 'district':
        return (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={(stats.top_districts || []).slice(0, 10)}
              layout="vertical"
              margin={{ top: 5, right: 20, left: 80, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(99,117,155,0.1)" />
              <XAxis
                type="number"
                tick={{ fill: '#64748b', fontSize: 10 }}
                axisLine={{ stroke: 'rgba(99,117,155,0.2)' }}
              />
              <YAxis
                dataKey="district"
                type="category"
                tick={{ fill: '#94a3b8', fontSize: 10 }}
                axisLine={false}
                width={75}
              />
              <Tooltip
                contentStyle={{
                  background: '#1e2742',
                  border: '1px solid rgba(99,117,155,0.3)',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#e8ecf4',
                }}
              />
              <Bar dataKey="count" name="Cases" radius={[0, 4, 4, 0]}>
                {(stats.top_districts || []).slice(0, 10).map((_: any, i: number) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        );

      case 'crime':
        return (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={stats.crime_distribution || []}
                dataKey="count"
                nameKey="crime_group"
                cx="50%"
                cy="50%"
                outerRadius={80}
                innerRadius={40}
                paddingAngle={3}
                label={({ crime_group, percent }) =>
                  `${crime_group} ${(percent * 100).toFixed(0)}%`
                }
                labelLine={{ stroke: '#64748b' }}
              >
                {(stats.crime_distribution || []).map((_: any, i: number) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  background: '#1e2742',
                  border: '1px solid rgba(99,117,155,0.3)',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#e8ecf4',
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        );

      case 'status':
        return (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats.status_distribution || []} margin={{ top: 10, right: 20, left: 20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(99,117,155,0.1)" />
              <XAxis
                dataKey="status"
                tick={{ fill: '#94a3b8', fontSize: 10 }}
                axisLine={{ stroke: 'rgba(99,117,155,0.2)' }}
              />
              <YAxis
                tick={{ fill: '#64748b', fontSize: 10 }}
                axisLine={{ stroke: 'rgba(99,117,155,0.2)' }}
              />
              <Tooltip
                contentStyle={{
                  background: '#1e2742',
                  border: '1px solid rgba(99,117,155,0.3)',
                  borderRadius: '8px',
                  fontSize: '12px',
                  color: '#e8ecf4',
                }}
              />
              <Bar dataKey="count" name="Cases" radius={[4, 4, 0, 0]}>
                {(stats.status_distribution || []).map((_: any, i: number) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        );
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{
        display: 'flex', gap: '4px', padding: '8px 12px',
        borderBottom: '1px solid var(--border-primary)',
      }}>
        <div className="tab-group">
          {[
            { key: 'trend', label: 'Monthly Trend' },
            { key: 'district', label: 'By District' },
            { key: 'crime', label: 'Crime Types' },
            { key: 'status', label: 'Case Status' },
          ].map(({ key, label }) => (
            <button
              key={key}
              className={`tab-btn ${activeChart === key ? 'active' : ''}`}
              onClick={() => setActiveChart(key as any)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <div style={{ flex: 1, padding: '8px' }}>
        {renderChart()}
      </div>
    </div>
  );
}
