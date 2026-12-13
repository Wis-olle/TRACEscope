import { useState, useCallback } from 'react'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'
import FileUpload from '../components/FileUpload'
import ProgressBar from '../components/ProgressBar'

export default function F2ScoreAudit() {
  const [result, setResult] = useState<any>(null)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleFile = useCallback(async (file: File) => {
    setLoading(true); setError(''); setResult(null); setProgress(0)
    const form = new FormData()
    form.append('file', file)
    form.append('protein_a_col', '0')
    form.append('protein_b_col', '1')
    form.append('score_col', '2')
    form.append('label_col', '3')

    try {
      const res = await fetch('/api/f2/analyze', { method: 'POST', body: form })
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
  }, [])

  return (
    <PageLayout title="F2: Score-only Audit" subtitle="Upload prediction scores to decompose into additive (shortcut) and pair-interaction components.">
      <Card style={{ marginBottom: 16, background: '#e8f5e9', border: '1px solid #a5d6a7' }}>
        <div style={{ fontSize: 13 }}>
          <strong>How it works:</strong> Fits s<sub>AB</sub> &asymp; &mu; + &alpha;<sub>A</sub> + &alpha;<sub>B</sub>
          via ridge cross-fitting on the prediction scores alone. No model weights needed.
        </div>
      </Card>

      <Card style={{ marginBottom: 16, fontSize: 12, color: '#666' }}>
        Expected format: TSV with columns protein_A, protein_B, score, label (0/1)
      </Card>

      <FileUpload onFile={handleFile} label="Upload prediction file (.tsv)" />
      {loading && <ProgressBar progress={progress} message={message} />}
      {error && <Card style={{ marginTop: 16, background: '#ffebee' }}><div style={{ color: '#c62828' }}>{error}</div></Card>}

      {result && (
        <div style={{ marginTop: 20, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <Card title="Decomposition">
            <table style={{ fontSize: 13, width: '100%' }}>
              <tbody>
                {result.auroc_model !== undefined && (
                  <tr><td style={{ color: '#888', padding: '4px 0' }}>AUROC (model)</td>
                    <td style={{ fontWeight: 600, fontFamily: 'monospace' }}>{result.auroc_model.toFixed(4)}</td></tr>
                )}
                {result.auroc_additive !== undefined && (
                  <tr><td style={{ color: '#888', padding: '4px 0' }}>AUROC (additive g(A)+g(B))</td>
                    <td style={{ fontWeight: 600, fontFamily: 'monospace', color: result.auroc_additive > 0.7 ? '#c62828' : '#333' }}>
                      {result.auroc_additive.toFixed(4)}</td></tr>
                )}
                {result.auroc_residual !== undefined && (
                  <tr><td style={{ color: '#888', padding: '4px 0' }}>AUROC (residual h(A,B))</td>
                    <td style={{ fontWeight: 600, fontFamily: 'monospace' }}>{result.auroc_residual.toFixed(4)}</td></tr>
                )}
                <tr><td style={{ color: '#888', padding: '4px 0' }}>Additive fraction (Var[add]/Var[total])</td>
                  <td style={{ fontWeight: 600, fontFamily: 'monospace' }}>{(result.additive_fraction * 100).toFixed(1)}%</td></tr>
              </tbody>
            </table>

            {result.auroc_additive > 0.7 && (
              <div style={{ marginTop: 12, padding: 8, background: '#fff3e0', borderRadius: 4, fontSize: 12, color: '#e65100' }}>
                High additive AUROC suggests the model relies heavily on per-protein propensity (shortcut).
              </div>
            )}
          </Card>

          <Card title="Canary Check">
            {result.canary && (
              <div>
                <div style={{
                  padding: 12, borderRadius: 6, marginBottom: 8,
                  background: result.canary.detected ? '#e8f5e9' : '#fff3e0',
                  border: `1px solid ${result.canary.detected ? '#a5d6a7' : '#ffb74d'}`,
                }}>
                  <div style={{ fontWeight: 600, fontSize: 14 }}>
                    {result.canary.detected ? 'Canary detected' : 'Canary NOT detected'}
                  </div>
                  <div style={{ fontSize: 12, marginTop: 4 }}>{result.canary.note}</div>
                </div>
                <table style={{ fontSize: 12, width: '100%' }}>
                  <tbody>
                    {result.canary.canary_auroc_add !== undefined && (
                      <tr><td style={{ color: '#888' }}>Canary A_add</td>
                        <td style={{ fontFamily: 'monospace' }}>{result.canary.canary_auroc_add.toFixed(4)}</td></tr>
                    )}
                    {result.canary.original_auroc_add !== undefined && (
                      <tr><td style={{ color: '#888' }}>Original A_add</td>
                        <td style={{ fontFamily: 'monospace' }}>{result.canary.original_auroc_add.toFixed(4)}</td></tr>
                    )}
                    {result.canary.delta !== undefined && (
                      <tr><td style={{ color: '#888' }}>Delta</td>
                        <td style={{ fontFamily: 'monospace' }}>{result.canary.delta.toFixed(4)}</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          <Card title="Variance Decomposition" style={{ gridColumn: 'span 2' }}>
            <div style={{ display: 'flex', gap: 4, height: 32, borderRadius: 4, overflow: 'hidden' }}>
              <div style={{ flex: result.additive_fraction, background: '#ef5350', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: 11, fontWeight: 600 }}>
                {result.additive_fraction > 0.1 ? `Add ${(result.additive_fraction * 100).toFixed(0)}%` : ''}
              </div>
              <div style={{ flex: 1 - result.additive_fraction, background: '#4caf50', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', fontSize: 11, fontWeight: 600 }}>
                {(1 - result.additive_fraction) > 0.1 ? `Resid ${((1 - result.additive_fraction) * 100).toFixed(0)}%` : ''}
              </div>
            </div>
            <div style={{ display: 'flex', gap: 16, marginTop: 8, fontSize: 12 }}>
              <span><span style={{ color: '#ef5350' }}>Additive</span> (per-protein bias)</span>
              <span><span style={{ color: '#4caf50' }}>Residual</span> (pair-specific signal)</span>
            </div>
          </Card>
        </div>
      )}
    </PageLayout>
  )
}
