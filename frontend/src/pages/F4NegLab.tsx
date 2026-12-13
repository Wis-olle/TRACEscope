import { useState, useEffect, useCallback } from 'react'
// @ts-ignore
import Plot from 'react-plotly.js'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'

export default function F4NegLab() {
  const [reference, setReference] = useState<any>(null)
  const [weights, setWeights] = useState({ deg: 1, unif: 0, coloc: 0 })
  const [split, setSplit] = useState('disjoint')
  const [interpolated, setInterpolated] = useState<any>(null)

  useEffect(() => {
    fetch('/api/f4/reference').then(r => r.json()).then(setReference).catch(() => {})
  }, [])

  const interpolate = useCallback(async () => {
    const total = weights.deg + weights.unif + weights.coloc
    if (total === 0) return
    const res = await fetch('/api/f4/interpolate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        deg_weight: String(weights.deg / total),
        unif_weight: String(weights.unif / total),
        coloc_weight: String(weights.coloc / total),
        split,
      }),
    })
    setInterpolated(await res.json())
  }, [weights, split])

  useEffect(() => { interpolate() }, [interpolate])

  const sliderStyle = { width: '100%', accentColor: '#1976d2' }

  return (
    <PageLayout title="F4: Negative Lab" subtitle="Slide between negative set definitions and see how R_degree and A_add change.">
      <Card style={{ marginBottom: 16, background: '#fff3e0', border: '1px solid #ffb74d' }}>
        <div style={{ fontSize: 13 }}>
          <strong>Key insight:</strong> Co-localization negatives ("harder") paradoxically <em>increase</em> R_degree
          from 0.534 to 0.709 on disjoint split, because hub proteins co-localize more.
        </div>
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        <Card title="Negative Set Weights">
          <div style={{ marginBottom: 16 }}>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>
              Degree-matched: <strong>{weights.deg.toFixed(2)}</strong>
            </label>
            <input type="range" min="0" max="1" step="0.01" value={weights.deg}
              onChange={e => setWeights(w => ({ ...w, deg: +e.target.value }))} style={sliderStyle} />
          </div>
          <div style={{ marginBottom: 16 }}>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>
              Uniform random: <strong>{weights.unif.toFixed(2)}</strong>
            </label>
            <input type="range" min="0" max="1" step="0.01" value={weights.unif}
              onChange={e => setWeights(w => ({ ...w, unif: +e.target.value }))} style={sliderStyle} />
          </div>
          <div style={{ marginBottom: 16 }}>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>
              Co-localization: <strong>{weights.coloc.toFixed(2)}</strong>
            </label>
            <input type="range" min="0" max="1" step="0.01" value={weights.coloc}
              onChange={e => setWeights(w => ({ ...w, coloc: +e.target.value }))} style={sliderStyle} />
          </div>
          <div style={{ marginTop: 8 }}>
            <label style={{ fontSize: 13 }}>Split: </label>
            <select value={split} onChange={e => setSplit(e.target.value)} style={{ padding: '4px 8px' }}>
              <option value="disjoint">Protein-disjoint</option>
              <option value="random">Random</option>
            </select>
          </div>
        </Card>

        <Card title="Interpolated Metrics">
          {interpolated?.metrics && (
            <div>
              {Object.entries(interpolated.metrics).map(([k, v]: [string, any]) => (
                <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid #eee' }}>
                  <span style={{ fontSize: 13, color: '#666' }}>{k}</span>
                  <span style={{ fontFamily: 'monospace', fontWeight: 600, color: k === 'r_degree' && v > 0.65 ? '#c62828' : '#333' }}>
                    {typeof v === 'number' ? v.toFixed(4) : v}
                  </span>
                </div>
              ))}
              <div style={{ marginTop: 8, fontSize: 11, color: '#888' }}>{interpolated.note}</div>
            </div>
          )}
        </Card>
      </div>

      {reference && (
        <Card title="Reference Models (from paper)" style={{ marginTop: 16 }}>
          <Plot
            data={Object.entries(reference).map(([key, val]: [string, any]) => ({
              type: 'bar',
              name: val.name,
              x: ['R_degree', 'A_add', 'PIS', 'AUROC', 'Retained excess'],
              y: [
                val.results[split]?.r_degree,
                val.results[split]?.a_add,
                val.results[split]?.pis,
                val.results[split]?.auroc_model,
                val.results[split]?.retained_excess,
              ],
            }))}
            layout={{
              barmode: 'group', width: 700, height: 350,
              margin: { l: 50, r: 20, t: 20, b: 40 },
              yaxis: { range: [0, 1] },
              legend: { orientation: 'h', y: -0.15 },
            }}
            config={{ responsive: true }}
          />
        </Card>
      )}
    </PageLayout>
  )
}
