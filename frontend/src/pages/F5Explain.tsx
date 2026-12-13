import { useState, useEffect } from 'react'
// @ts-ignore
import Plot from 'react-plotly.js'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'

export default function F5Explain() {
  const [data, setData] = useState<any>(null)
  const [claimTier, setClaimTier] = useState<any>(null)
  const [validation, setValidation] = useState(false)
  const [experimental, setExperimental] = useState(false)
  const [cCategory, setCCategory] = useState('')

  useEffect(() => {
    fetch('/api/f5/precomputed').then(r => r.json()).then(setData).catch(() => {})
  }, [])

  const computeClaim = async () => {
    const res = await fetch('/api/f5/claim-tier', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        has_validation: String(validation),
        has_experimental: String(experimental),
        c_category: cCategory,
      }),
    })
    setClaimTier(await res.json())
  }

  useEffect(() => { computeClaim() }, [validation, experimental, cCategory])

  const groups = data?.deg_disjoint?.groups || []
  const stability = data?.deg_disjoint?.stability

  return (
    <PageLayout title="F5: Explanation Trust Labels" subtitle="Ghost SHAP, ROAR, seed stability, and claim tier badges.">
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        <Card title="Feature Group Attribution (S model, deg/disjoint)">
          {groups.length > 0 && (
            <Plot
              data={[
                { name: 'SHAP share', type: 'bar', x: groups.map((g: any) => g.name), y: groups.map((g: any) => g.shap_share), marker: { color: '#1976d2' } },
                { name: 'Retrain Shapley', type: 'bar', x: groups.map((g: any) => g.name), y: groups.map((g: any) => g.retrain_shapley_share), marker: { color: '#e53935' } },
                { name: 'SAGE share', type: 'bar', x: groups.map((g: any) => g.name), y: groups.map((g: any) => g.sage_share), marker: { color: '#43a047' } },
              ]}
              layout={{
                barmode: 'group', width: 500, height: 300,
                margin: { l: 50, r: 10, t: 10, b: 40 },
                yaxis: { title: 'Share', range: [0, 0.7] },
                legend: { orientation: 'h', y: -0.2 },
              }}
              config={{ responsive: true }}
            />
          )}
          <table style={{ width: '100%', fontSize: 12, marginTop: 8, borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #ddd' }}>
                <th style={{ textAlign: 'left', padding: 4 }}>Group</th>
                <th style={{ padding: 4 }}>Features</th>
                <th style={{ padding: 4 }}>ROAR drop</th>
                <th style={{ padding: 4 }}>AUROC alone</th>
              </tr>
            </thead>
            <tbody>
              {groups.map((g: any) => (
                <tr key={g.name} style={{ borderBottom: '1px solid #eee' }}>
                  <td style={{ padding: 4, fontWeight: 600 }}>{g.name}</td>
                  <td style={{ textAlign: 'center', padding: 4 }}>{g.n_features}</td>
                  <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{g.roar_drop.toFixed(3)}</td>
                  <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{g.auroc_alone.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <div>
          <Card title="Seed Stability" style={{ marginBottom: 16 }}>
            {stability && (
              <div style={{ fontSize: 13 }}>
                <div style={{ marginBottom: 8 }}>
                  <span style={{ color: '#888' }}>Within-split Spearman rho: </span>
                  <strong>{stability.within_split_spearman_range[0].toFixed(2)} – {stability.within_split_spearman_range[1].toFixed(2)}</strong>
                </div>
                <div style={{ marginBottom: 8 }}>
                  <span style={{ color: '#888' }}>Across-split Spearman rho: </span>
                  <strong>{stability.across_split_spearman.toFixed(3)}</strong>
                </div>
                <div style={{ marginBottom: 8 }}>
                  <span style={{ color: '#888' }}>Top-20 overlap within split: </span>
                  <strong>{stability.top20_overlap_within[0]}–{stability.top20_overlap_within[1]} / 20</strong>
                </div>
                <div>
                  <span style={{ color: '#888' }}>Top-20 overlap across split: </span>
                  <strong>{stability.top20_overlap_across} / 20</strong>
                </div>
              </div>
            )}
          </Card>

          <Card title="Ghost SHAP">
            {data?.deg_disjoint?.ghost && (
              <div style={{ fontSize: 13 }}>
                <div style={{ marginBottom: 8 }}>
                  <span style={{ color: '#888' }}>AUROC permuted model: </span>
                  <strong>{data.deg_disjoint.ghost.auroc_permuted.toFixed(3)}</strong>
                </div>
                <div style={{ fontSize: 12, color: '#666' }}>{data.deg_disjoint.ghost.note}</div>
              </div>
            )}
          </Card>
        </div>
      </div>

      <Card title="Claim Tier Badge" style={{ marginTop: 16 }}>
        <div style={{ display: 'flex', gap: 24, marginBottom: 12, fontSize: 13 }}>
          <label><input type="checkbox" checked={validation} onChange={e => setValidation(e.target.checked)} /> Computational validation</label>
          <label><input type="checkbox" checked={experimental} onChange={e => setExperimental(e.target.checked)} /> Experimental confirmation</label>
          <label>C category:
            <select value={cCategory} onChange={e => setCCategory(e.target.value)} style={{ marginLeft: 4, padding: '2px 6px' }}>
              <option value="">None</option>
              <option value="C1">C1</option>
              <option value="C2">C2</option>
              <option value="C3">C3</option>
            </select>
          </label>
        </div>
        {claimTier && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{
              padding: '6px 16px', borderRadius: 16, fontWeight: 700, fontSize: 14,
              background: claimTier.color === 'green' ? '#c8e6c9' : claimTier.color === 'blue' ? '#bbdefb' : '#e0e0e0',
              color: claimTier.color === 'green' ? '#2e7d32' : claimTier.color === 'blue' ? '#1565c0' : '#616161',
            }}>
              {claimTier.badge}
            </span>
            <span style={{ fontSize: 13, color: '#666' }}>{claimTier.tier}</span>
          </div>
        )}
        {claimTier?.warning && (
          <div style={{ marginTop: 8, padding: 8, background: '#fff3e0', borderRadius: 4, fontSize: 12, color: '#e65100' }}>
            {claimTier.warning}
          </div>
        )}
      </Card>
    </PageLayout>
  )
}
