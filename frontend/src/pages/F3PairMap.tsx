import { useState, useCallback } from 'react'
// @ts-ignore
import Plot from 'react-plotly.js'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'
import FileUpload from '../components/FileUpload'

export default function F3PairMap() {
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleFile = useCallback(async (file: File) => {
    setLoading(true); setError(''); setResult(null)
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await fetch('/api/f3/compute', { method: 'POST', body: form })
      const data = await res.json()
      if (data.error) setError(data.error)
      else setResult(data)
    } catch (e: any) { setError(e.message) }
    setLoading(false)
  }, [])

  return (
    <PageLayout title="F3: Pair Map" subtitle="Visualize 'stripes vs checkerboard' — does the model rank proteins or pairs?">
      <Card style={{ marginBottom: 16, fontSize: 12, color: '#666' }}>
        Upload a TSV with columns: protein_A, protein_B, score. Shows top 50 proteins by interaction count.
        <br /><strong>Stripes</strong> = model ranks proteins (shortcut). <strong>Checkerboard</strong> = model ranks pairs (signal).
      </Card>

      <FileUpload onFile={handleFile} label="Upload scored pairs (.tsv)" />
      {loading && <Card style={{ marginTop: 16 }}><div>Computing pair map...</div></Card>}
      {error && <Card style={{ marginTop: 16, background: '#ffebee' }}><div style={{ color: '#c62828' }}>{error}</div></Card>}

      {result && (
        <div style={{ marginTop: 20 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
            <Card>
              <div style={{ fontSize: 13, color: '#888' }}>Total pairs: <strong>{result.n_total_pairs}</strong></div>
              <div style={{ fontSize: 13, color: '#888' }}>Total proteins: <strong>{result.n_total_proteins}</strong></div>
              <div style={{ fontSize: 13, color: '#888' }}>Showing top: <strong>{result.proteins?.length}</strong> proteins</div>
            </Card>
            <Card>
              <div style={{ fontSize: 13, color: '#888' }}>Global mean (mu): <strong>{result.mu?.toFixed(4)}</strong></div>
            </Card>
          </div>

          {result.matrix && result.proteins && (
            <Card title="Score Heatmap (protein x partner)" style={{ marginBottom: 16 }}>
              <Plot
                data={[{
                  z: result.matrix,
                  x: result.proteins,
                  y: result.proteins,
                  type: 'heatmap',
                  colorscale: 'RdBu',
                  reversescale: true,
                  hoverongaps: false,
                }]}
                layout={{
                  width: 700, height: 700,
                  margin: { l: 100, r: 40, t: 40, b: 100 },
                  xaxis: { tickangle: 45, tickfont: { size: 8 } },
                  yaxis: { tickfont: { size: 8 } },
                }}
                config={{ responsive: true }}
              />
            </Card>
          )}

          {result.scatter && result.scatter.length > 0 && (
            <Card title="g(A)+g(B) vs h(A,B) — Additive vs Pair-specific">
              <Plot
                data={[
                  {
                    x: result.scatter.filter((s: any) => !s.is_hub).map((s: any) => s.g_sum),
                    y: result.scatter.filter((s: any) => !s.is_hub).map((s: any) => s.h),
                    mode: 'markers',
                    type: 'scatter',
                    marker: { size: 4, color: '#1976d2', opacity: 0.5 },
                    name: 'Regular',
                    text: result.scatter.filter((s: any) => !s.is_hub).map((s: any) => s.pair),
                  },
                  {
                    x: result.scatter.filter((s: any) => s.is_hub).map((s: any) => s.g_sum),
                    y: result.scatter.filter((s: any) => s.is_hub).map((s: any) => s.h),
                    mode: 'markers',
                    type: 'scatter',
                    marker: { size: 6, color: '#e53935', opacity: 0.7, symbol: 'diamond' },
                    name: 'Hub protein',
                    text: result.scatter.filter((s: any) => s.is_hub).map((s: any) => s.pair),
                  },
                ]}
                layout={{
                  width: 700, height: 500,
                  xaxis: { title: 'g(A) + g(B) — additive (protein propensity)' },
                  yaxis: { title: 'h(A,B) — pair-specific residual' },
                  margin: { l: 60, r: 20, t: 20, b: 50 },
                }}
                config={{ responsive: true }}
              />
            </Card>
          )}
        </div>
      )}
    </PageLayout>
  )
}
