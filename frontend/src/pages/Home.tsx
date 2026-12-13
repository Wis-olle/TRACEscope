import { Link } from 'react-router-dom'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'

const FEATURES = [
  { id: 'f1', path: '/f1', name: 'Shortcut X-ray', icon: '🔬',
    desc: 'Upload benchmark → C1/C2/C3, R_degree, baseline ladder, traffic light label.' },
  { id: 'f2', path: '/f2', name: 'Score-only Audit', icon: '📊',
    desc: 'Upload prediction scores → additive model decomposition, canary check.' },
  { id: 'f3', path: '/f3', name: 'Pair Map', icon: '🗺️',
    desc: 'Heatmap protein×partner, scatter g(A)+g(B) vs h(A,B). Stripes vs checkerboard.' },
  { id: 'f4', path: '/f4', name: 'Negative Lab', icon: '🧪',
    desc: 'Slider between deg/unif/coloc negatives → see R_degree and A_add change.' },
  { id: 'f5', path: '/f5', name: 'Explanation Trust', icon: '🏷️',
    desc: 'Ghost SHAP, ROAR, seed stability, claim tier badges.' },
  { id: 'f6', path: '/f6', name: 'Dark Proteome Workbench', icon: '🔭',
    desc: 'Protein screening with prior-shift calibration and enrichment.' },
  { id: 'f7', path: '/f7', name: 'Report Card & Ledger', icon: '📋',
    desc: 'DOME/TRIPOD+AI checklist, PDF/JSON export, SHA256-stamped prospective ledger.' },
]

export default function Home() {
  return (
    <PageLayout
      title="TRACEscope"
      subtitle="Before you trust a PPI candidate list, TRACEscope shows how much of the score comes from shortcuts."
    >
      <Card style={{ marginBottom: 24, background: '#e3f2fd', border: '1px solid #90caf9' }}>
        <div style={{ fontSize: 14, lineHeight: 1.6 }}>
          <strong>Elevator pitch:</strong> Before trusting a list of protein-protein interaction candidates,
          TRACEscope shows you how much of the prediction score comes from shortcuts (degree, overlap),
          how much is truly pair-dependent, and with a budget of N experiments, how many positives to expect.
        </div>
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))', gap: 16 }}>
        {FEATURES.map(f => (
          <Link key={f.id} to={f.path} style={{ textDecoration: 'none', color: 'inherit' }}>
            <Card style={{ height: '100%', cursor: 'pointer', transition: 'box-shadow 0.2s',
              border: '1px solid transparent' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 8 }}>
                <span style={{ fontSize: 28 }}>{f.icon}</span>
                <span style={{ fontWeight: 600, fontSize: 15 }}>{f.name}</span>
              </div>
              <div style={{ fontSize: 13, color: '#666', lineHeight: 1.5 }}>{f.desc}</div>
            </Card>
          </Link>
        ))}
      </div>

      <Card title="Precomputed Benchmarks (from TRACE-PPI paper)" style={{ marginTop: 24 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: '2px solid #ddd' }}>
              <th style={{ textAlign: 'left', padding: 8 }}>Benchmark</th>
              <th style={{ textAlign: 'center', padding: 8 }}>R_degree</th>
              <th style={{ textAlign: 'center', padding: 8 }}>Traffic Light</th>
            </tr>
          </thead>
          <tbody>
            {[
              { name: 'HeldOut50 (MaTPIP)', r: 0.944, light: 'RED', note: 'transductive' },
              { name: 'Bernett Gold (Intra2)', r: 0.534, light: 'YELLOW', note: 'inductive' },
              { name: 'Huang (random split)', r: 0.946, light: 'RED', note: 'inductive' },
              { name: 'Huang (protein-disjoint)', r: 0.613, light: 'YELLOW', note: 'inductive' },
            ].map((b, i) => (
              <tr key={i} style={{ borderBottom: '1px solid #eee' }}>
                <td style={{ padding: 8 }}>{b.name} <span style={{ color: '#999', fontSize: 11 }}>({b.note})</span></td>
                <td style={{ textAlign: 'center', padding: 8, fontFamily: 'monospace' }}>{b.r.toFixed(3)}</td>
                <td style={{ textAlign: 'center', padding: 8 }}>
                  <span style={{
                    padding: '2px 10px', borderRadius: 12, fontSize: 12, fontWeight: 600,
                    background: b.light === 'RED' ? '#ffcdd2' : b.light === 'YELLOW' ? '#fff9c4' : '#c8e6c9',
                    color: b.light === 'RED' ? '#c62828' : b.light === 'YELLOW' ? '#f57f17' : '#2e7d32',
                  }}>{b.light}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>
    </PageLayout>
  )
}
