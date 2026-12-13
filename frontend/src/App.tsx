import { Routes, Route, Link, useLocation } from 'react-router-dom'
import Home from './pages/Home'
import F1Xray from './pages/F1Xray'
import F2ScoreAudit from './pages/F2ScoreAudit'
import F3PairMap from './pages/F3PairMap'
import F4NegLab from './pages/F4NegLab'
import F5Explain from './pages/F5Explain'
import F6Workbench from './pages/F6Workbench'
import F7Report from './pages/F7Report'

const NAV_ITEMS = [
  { path: '/', label: 'Home', icon: '🏠' },
  { path: '/f1', label: 'Shortcut X-ray', icon: '🔬' },
  { path: '/f2', label: 'Score Audit', icon: '📊' },
  { path: '/f3', label: 'Pair Map', icon: '🗺️' },
  { path: '/f4', label: 'Negative Lab', icon: '🧪' },
  { path: '/f5', label: 'Explanation Trust', icon: '🏷️' },
  { path: '/f6', label: 'Dark Proteome', icon: '🔭' },
  { path: '/f7', label: 'Report & Ledger', icon: '📋' },
]

export default function App() {
  const location = useLocation()
  return (
    <div style={{ display: 'flex', minHeight: '100vh', fontFamily: 'Inter, system-ui, sans-serif' }}>
      <nav style={{
        width: 220, background: '#1a1a2e', color: '#fff', padding: '20px 0',
        display: 'flex', flexDirection: 'column', flexShrink: 0,
      }}>
        <div style={{ padding: '0 20px 20px', borderBottom: '1px solid #333' }}>
          <h1 style={{ fontSize: 20, margin: 0, fontWeight: 700 }}>TRACEscope</h1>
          <div style={{ fontSize: 11, color: '#888', marginTop: 4 }}>PPI Shortcut Auditor</div>
        </div>
        {NAV_ITEMS.map(item => (
          <Link key={item.path} to={item.path} style={{
            display: 'block', padding: '10px 20px', color: location.pathname === item.path ? '#4fc3f7' : '#ccc',
            textDecoration: 'none', fontSize: 13, fontWeight: location.pathname === item.path ? 600 : 400,
            background: location.pathname === item.path ? 'rgba(79,195,247,0.1)' : 'transparent',
            borderLeft: location.pathname === item.path ? '3px solid #4fc3f7' : '3px solid transparent',
          }}>
            <span style={{ marginRight: 8 }}>{item.icon}</span>{item.label}
          </Link>
        ))}
      </nav>
      <main style={{ flex: 1, background: '#f5f5f5', overflow: 'auto' }}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/f1" element={<F1Xray />} />
          <Route path="/f2" element={<F2ScoreAudit />} />
          <Route path="/f3" element={<F3PairMap />} />
          <Route path="/f4" element={<F4NegLab />} />
          <Route path="/f5" element={<F5Explain />} />
          <Route path="/f6" element={<F6Workbench />} />
          <Route path="/f7" element={<F7Report />} />
        </Routes>
      </main>
    </div>
  )
}
