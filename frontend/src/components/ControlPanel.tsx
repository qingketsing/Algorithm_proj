import type { StrategyResult, ApiOrder } from '../types';

interface ControlPanelProps {
  strategies: StrategyResult[];
  active: number;
  onSelect: (idx: number) => void;
  orders: ApiOrder[];
  currentResult: StrategyResult;
  computationTimeMs: number;
}

const STRATEGY_LABELS = [
  '1. 最小化总送餐时间',
  '2. 最小化总等待时间',
  '3. 优先客户 + 最小化总时间',
  '4. 平衡策略（时间+等待）',
];

export default function ControlPanel({
  strategies: _strategies, active, onSelect, orders, currentResult, computationTimeMs,
}: ControlPanelProps) {
  return (
    <aside className="control-panel">
      <h2>策略选择</h2>
      <select
        className="strategy-select"
        value={active}
        onChange={e => onSelect(Number(e.target.value))}
      >
        {STRATEGY_LABELS.map((label, i) => (
          <option key={i} value={i}>{label}</option>
        ))}
      </select>

      <div className="result-summary">
        <h3>计算结果</h3>
        <div className="result-card">
          <span className="label">总送餐时间</span>
          <span className="value">{currentResult.completion_time.toFixed(1)} 分钟</span>
        </div>
        <div className="result-card">
          <span className="label">总等待时间</span>
          <span className="value">{currentResult.total_wait.toFixed(1)} 分钟</span>
        </div>
        <div className="result-card">
          <span className="label">路线总长</span>
          <span className="value">{currentResult.total_distance_km.toFixed(2)} km</span>
        </div>
        <div className="result-card">
          <span className="label">计算耗时</span>
          <span className="value">{computationTimeMs.toFixed(0)} ms</span>
        </div>
      </div>

      {currentResult.priority_met !== null && (
        <div className={`priority-status ${currentResult.priority_met ? 'met' : 'unmet'}`}>
          {currentResult.priority_met
            ? '✓ 优先客户已满足'
            : '✗ 优先客户未满足截止时间'}
        </div>
      )}

      <div className="order-timeline">
        <h3>送达顺序</h3>
        <table>
          <thead>
            <tr><th>#</th><th>小区</th><th>送达时刻</th></tr>
          </thead>
          <tbody>
            {currentResult.order_sequence.map((nodeId, i) => {
              const order = orders.find(o => o.node_id === nodeId);
              return (
                <tr key={i} className={order?.is_priority ? 'priority-row' : ''}>
                  <td>{i + 1}</td>
                  <td>小区 #{nodeId}</td>
                  <td>{currentResult.each_arrival[i].toFixed(1)} 分</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </aside>
  );
}
