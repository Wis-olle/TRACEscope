import { useState, useEffect, useCallback } from 'react'
// @ts-ignore
import Plot from 'react-plotly.js'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'
import FileUpload from '../components/FileUpload'
import ProgressBar from '../components/ProgressBar'

export default function F6Workbench() {
  const [precomputed, setPrecomputed] = useState<any>(null)
  const [result, setResult] = useState<any>(null)
  const [baits, setBaits] = useState('')
  const [budget, setBudget] = useState(100)
  const [prevalence, setPrevalence] = useState(0.01)
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/f6/precomputed').then(r => r.json()).then(setPrecomputed).catch(() => {})
  }, [])

  const handleFile = useCallback(async (file: File) => {
    if (!baits.trim()) { setError('Please enter bait protein(s).'); return }
    setLoading(true); setError(''); setResult(null); setProgress(0)
    const form = new FormData()
    form.append('file', file)
    form.append('bait_proteins', baits)
    form.append('budget_n', String(budget))
    form.append('deploy_prevalence', String(prevalence))
    try {
      const res = await fetch('/api/f6/screen', { method: 'POST', body: form })
      const reader = res.body?.getReader()
      if (!reader) throw new Error('No response body')
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = JSON.parse(line.slice(6))
            setProgress(data.progress || 0)
            setMessage(data.message || '')
            if (data.result) setResult(data.result)
            if (data.error) setError(data.error)
          }
        }
      }
    } catch (e: any) { setError(e.message) }
    setLoading(false)
  }, [baits, budget, prevalence])

  const enrichData = precomputed?.enrichment_by_ratio || {}

  return (
    <PageLayout title="F6: Dark Proteome Workbench" subtitle="Screen understudied proteins with prior-shift calibration.">
      <Card style={{ marginBottom: 16, background: '#fce4ec', border: '1px solid #ef9a9a' }}>
        <div style={{ fontSize: 13, color: '#c62828' }}>
          <strong>Always displayed:</strong> AUROC ~0.64; these scores enrich candidates several-fold
          but are not evidence of interaction.
        </div>
      </Card>

      <Card title="Precomputed Enrichment (from paper)" style={{ marginBottom: 16 }}>
        {Object.keys(enrichData).length > 0 && (
          <Plot
            data={[
              {
                type: 'bar',
                name: 'Enrichment @1%',
                x: Object.keys(enrichData),
                y: Object.values(enrichData).map((v: any) => v.enrichment_1pct),
                marker: { color: '#1976d2' },
              },
            ]}
            layout={{
              width: 500, height: 250,
              margin: { l: 50, r: 20, t: 20, b: 50 },
              xaxis: { title: 'Neg:Pos ratio' },
              yaxis: { title: 'Enrichment @top 1%' },
            }}
            config={{ responsive: true }}
          />
        )}
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12, marginTop: 8 }}>
          <thead>
            <tr style={{ borderBottom: '1px solid #ddd' }}>
              <th style={{ textAlign: 'left', padding: 4 }}>Ratio</th>
              <th style={{ padding: 4 }}>AUROC</th>
              <th style={{ padding: 4 }}>AUPRC</th>
              <th style={{ padding: 4 }}>Enrich @1%</th>
              <th style={{ padding: 4 }}>ECE</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(enrichData).map(([k, v]: [string, any]) => (
              <tr key={k} style={{ borderBottom: '1px solid #eee' }}>
                <td style={{ padding: 4 }}>{k}</td>
                <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{v.auroc}</td>
                <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{v.auprc}</td>
                <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace', fontWeight: 600 }}>{v.enrichment_1pct}x</td>
                <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{v.ece}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <Card title="Custom Screening" style={{ marginBottom: 16 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 16, marginBottom: 16 }}>
          <div>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>Bait protein(s)</label>
            <input value={baits} onChange={e => setBaits(e.target.value)}
              placeholder="e.g. P12345, Q67890" style={{ width: '100%', padding: '6px 8px' }} />
          </div>
          <div>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>Budget (N pairs)</label>
            <input type="number" value={budget} onChange={e => setBudget(+e.target.value)}
              style={{ width: '100%', padding: '6px 8px' }} />
          </div>
          <div>
            <label style={{ fontSize: 13, display: 'block', marginBottom: 4 }}>Deploy prevalence</label>
            <input type="number" value={prevalence} step="0.001" onChange={e => setPrevalence(+e.target.value)}
              style={{ width: '100%', padding: '6px 8px' }} />
          </div>
        </div>
        <FileUpload onFile={handleFile} label="Upload scored candidate pairs (.tsv)" />
      </Card>

      {loading && <ProgressBar progress={progress} message={message} />}
      {error && <Card style={{ background: '#ffebee' }}><div style={{ color: '#c62828' }}>{error}</div></Card>}

      {result && (
        <Card title="Screening Results" style={{ marginTop: 16 }}>
          <div style={{ marginBottom: 12, fontSize: 13 }}>
            Screened <strong>{result.n_screened}</strong> candidates, selected top <strong>{result.n_selected}</strong>.
            Expected positives: <strong>{result.expected_positives?.toFixed(1)}</strong>.
          </div>
          {result.disclaimer && (
            <div style={{ padding: 8, background: '#fff3e0', borderRadius: 4, fontSize: 12, color: '#e65100', marginBottom: 12 }}>
              {result.disclaimer}
            </div>
          )}
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
            <thead>
              <tr style={{ borderBottom: '2px solid #ddd' }}>
                <th style={{ textAlign: 'center', padding: 4 }}>Rank</th>
                <th style={{ textAlign: 'left', padding: 4 }}>Bait</th>
                <th style={{ textAlign: 'left', padding: 4 }}>Partner</th>
                <th style={{ textAlign: 'center', padding: 4 }}>Raw Score</th>
                <th style={{ textAlign: 'center', padding: 4 }}>Calibrated P</th>
              </tr>
            </thead>
            <tbody>
              {result.candidates?.slice(0, 50).map((c: any) => (
                <tr key={c.rank} style={{ borderBottom: '1px solid #eee' }}>
                  <td style={{ textAlign: 'center', padding: 4 }}>{c.rank}</td>
                  <td style={{ padding: 4, fontFamily: 'monospace' }}>{c.bait}</td>
                  <td style={{ padding: 4, fontFamily: 'monospace' }}>{c.partner}</td>
                  <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{c.raw_score.toFixed(4)}</td>
                  <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{c.calibrated_prob.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </PageLayout>
  )
}
