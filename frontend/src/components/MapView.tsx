import { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from 'react-leaflet';
import { getHeatmapPoints, getHotspots, getDistrictSummary } from '../api';
import 'leaflet/dist/leaflet.css';

// Karnataka center coordinates
const KA_CENTER: [number, number] = [15.3173, 75.7139];
const KA_ZOOM = 7;

// Color by crime density
function getHeatColor(intensity: number): string {
  if (intensity > 0.8) return '#ef4444';
  if (intensity > 0.6) return '#f97316';
  if (intensity > 0.4) return '#eab308';
  if (intensity > 0.2) return '#22c55e';
  return '#3b82f6';
}

export default function MapView() {
  const [points, setPoints] = useState<any[]>([]);
  const [hotspots, setHotspots] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<'heatmap' | 'hotspots'>('heatmap');

  useEffect(() => {
    loadMapData();
  }, []);

  const loadMapData = async () => {
    setLoading(true);
    try {
      const [heatData, hotspotData] = await Promise.all([
        getHeatmapPoints(),
        getHotspots(),
      ]);
      setPoints(heatData.points || []);
      setHotspots(hotspotData.zones || []);
    } catch (err) {
      console.error('Failed to load map data:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="panel-header">
        <h3><span className="icon">🗺️</span> Crime Map</h3>
        <div className="tab-group">
          <button
            className={`tab-btn ${viewMode === 'heatmap' ? 'active' : ''}`}
            onClick={() => setViewMode('heatmap')}
          >
            Points
          </button>
          <button
            className={`tab-btn ${viewMode === 'hotspots' ? 'active' : ''}`}
            onClick={() => setViewMode('hotspots')}
          >
            Hotspots
          </button>
        </div>
      </div>
      <div style={{ flex: 1, position: 'relative' }}>
        {loading ? (
          <div className="loading-overlay">
            <div className="loading-spinner" />
            <span>Loading crime map...</span>
          </div>
        ) : (
          <MapContainer
            center={KA_CENTER}
            zoom={KA_ZOOM}
            style={{ height: '100%', width: '100%' }}
            zoomControl={true}
          >
            <TileLayer
              attribution='&copy; <a href="https://carto.com">CARTO</a>'
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
            />

            {viewMode === 'heatmap' && points.map((p, i) => (
              <CircleMarker
                key={i}
                center={[p.lat, p.lon]}
                radius={3}
                fillColor="#ef4444"
                fillOpacity={0.4}
                stroke={false}
              >
                <Popup>
                  <div style={{ fontSize: '12px' }}>
                    <strong>Crime Point</strong><br />
                    Date: {p.date}<br />
                    Lat: {p.lat?.toFixed(4)}, Lon: {p.lon?.toFixed(4)}
                  </div>
                </Popup>
              </CircleMarker>
            ))}

            {viewMode === 'hotspots' && hotspots.map((z, i) => (
              <CircleMarker
                key={i}
                center={[z.center_lat, z.center_lon]}
                radius={Math.max(8, Math.min(30, z.case_count / 2))}
                fillColor={getHeatColor(z.significance / 5)}
                fillOpacity={0.5}
                color={getHeatColor(z.significance / 5)}
                weight={2}
              >
                <Popup>
                  <div style={{ fontSize: '12px' }}>
                    <strong>Hotspot Zone</strong><br />
                    Cases: {z.case_count}<br />
                    Crime Type: {z.crime_type}<br />
                    Z-Score: {z.significance?.toFixed(2)}<br />
                    Lat: {z.center_lat?.toFixed(4)}, Lon: {z.center_lon?.toFixed(4)}
                  </div>
                </Popup>
              </CircleMarker>
            ))}
          </MapContainer>
        )}

        {/* Stats overlay */}
        <div style={{
          position: 'absolute', bottom: 8, left: 8, zIndex: 1000,
          background: 'var(--bg-glass)', backdropFilter: 'blur(10px)',
          border: '1px solid var(--border-primary)', borderRadius: 'var(--radius-sm)',
          padding: '6px 10px', fontSize: '0.7rem', color: 'var(--text-muted)',
        }}>
          {viewMode === 'heatmap'
            ? `${points.length.toLocaleString()} crime points`
            : `${hotspots.length} hotspot zones`}
        </div>
      </div>
    </>
  );
}
