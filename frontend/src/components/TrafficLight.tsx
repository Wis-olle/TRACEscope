interface Props {
  label: string
  reason: string
  r_degree?: number
  c3_frac?: number
}

const COLORS: Record<string, string> = {
  RED: '#e53935', YELLOW: '#fdd835', GREEN: '#43a047', UNKNOWN: '#9e9e9e',
}

export default function TrafficLight({ label, reason, r_degree, c3_frac }: Props) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 16, padding: 16,
      background: '#fff', borderRadius: 8, border: `2px solid ${COLORS[label] || '#ccc'}`,
    }}>
      <div style={{
        width: 48, height: 48, borderRadius: '50%',
        background: COLORS[label] || '#ccc',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: '#fff', fontWeight: 700, fontSize: 18,
      }}>
        {label === 'RED' ? '✗' : label === 'GREEN' ? '✓' : '!'}
      </div>
      <div>
        <div style={{ fontWeight: 700, fontSize: 16 }}>
          Benchmark: <span style={{ color: COLORS[label] }}>{label}</span>
        </div>
        <div style={{ fontSize: 13, color: '#666', marginTop: 2 }}>{reason}</div>
        {r_degree !== undefined && (
          <div style={{ fontSize: 12, color: '#888', marginTop: 2 }}>
            R_degree = {r_degree.toFixed(3)}
            {c3_frac !== undefined && ` | C3 = ${(c3_frac * 100).toFixed(1)}%`}
          </div>
        )}
      </div>
    </div>
  )
}
