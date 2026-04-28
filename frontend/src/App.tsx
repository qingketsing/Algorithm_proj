import { useState, useEffect } from 'react';
import MapView from './components/MapView';
import ControlPanel from './components/ControlPanel';
import LoadingBar from './components/LoadingBar';
import { fetchGraphData } from './api/routeApi';
import type { GenerateResponse } from './types';
import './App.css';

export default function App() {
  const [data, setData] = useState<GenerateResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeStrategy, setActiveStrategy] = useState(0);

  useEffect(() => {
    fetchGraphData()
      .then(d => {
        setData(d);
        setLoading(false);
      })
      .catch(e => {
        setError(e.message);
        setLoading(false);
      });
  }, []);

  if (loading) return <LoadingBar />;
  if (error) return <div className="error">错误: {error}</div>;
  if (!data) return null;

  const currentResult = data.strategies[activeStrategy];

  return (
    <div className="app-container">
      <header className="app-header">
        <h1>外卖送餐路径优化</h1>
      </header>
      <main className="app-main">
        <MapView
          nodes={data.nodes}
          edges={data.edges}
          orders={data.orders}
          routeCoords={currentResult.full_path_coords as [number, number][]}
        />
        <ControlPanel
          strategies={data.strategies}
          active={activeStrategy}
          onSelect={setActiveStrategy}
          orders={data.orders}
          currentResult={currentResult}
          computationTimeMs={data.computation_time_ms}
        />
      </main>
    </div>
  );
}
