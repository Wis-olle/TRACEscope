import { useState, useCallback } from 'react'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'
import FileUpload from '../components/FileUpload'
import ProgressBar from '../components/ProgressBar'
import TrafficLight from '../components/TrafficLight'

export default function F1Xray() {
  const [result, setResult] = useState<any>(null)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [splitCol, setSplitCol] = useState(3)
  const [hasSplit, setHasSplit] = useState(true)

  const handleFile = useCallback(async (file: File) => {
    setLoading(true); setError(''); setResult(null); setProgress(0)
    const form = new FormData()
    form.append('file', file)
    form.append('protein_a_col', '0')
    form.append('protein_b_col', '1')
    form.append('label_col', '2')
    form.append('split_col', hasSplit ? String(splitCol) : '-1')
    form.append('delimiter', '\t')
    form.append('has_header', 'true')

    try {
      const res = await fetch('/api/f1/analyze', { method: 'POST', body: form })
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
    } catch (e: any) {
      setError(e.message)
    }
    setLoading(false)
  }, [splitCol, hasSplit])

  return (
    <PageLayout title="F1: Shortcut X-ray" subtitle="Upload a benchmark file to analyze shortcut leakage.">
      <Card title="Settings" style={{ marginBottom: 16 }}>
        <div style={{ display: 'flex', gap: 16, alignItems: 'center', fontSize: 13 }}>
          <label>
            <input type="checkbox" checked={hasSplit} onChange={e => setHasSplit(e.target.checked)} />
            {' '}File has train/test split column
          </label>
          {hasSplit && (
            <label>
              Split column index: <input type="number" value={splitCol} onChange={e => setSplitCol(+e.target.value)}
                style={{ width: 50, marginLeft: 4, padding: '2px 6px' }} />
            </label>
          )}
        </div>
        <div style={{ fontSize: 11, color: '#888', marginTop: 8 }}>
          Expected format: TSV with columns protein_A, protein_B, label (0/1), [split (train/test/val)]
        </div>
      </Card>

      <FileUpload onFile={handleFile} label="Upload benchmark file (.tsv)" />

      {loading && <ProgressBar progress={progress} message={message} />}
      {error && <Card style={{ marginTop: 16, background: '#ffebee', border: '1px solid #ef9a9a' }}>
        <div style={{ color: '#c62828' }}>Error: {error}</div>
      </Card>}

      {result && (
        <div style={{ marginTop: 20 }}>
          <div style={{ marginBottom: 16 }}>
            <TrafficLight {...result.traffic_light} />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
            <Card title="Summary">
              <table style={{ fontSize: 13, width: '100%' }}>
                <tbody>
                  <tr><td style={{ color: '#888' }}>Total pairs</td><td style={{ fontWeight: 600 }}>{result.n_pairs}</td></tr>
                  <tr><td style={{ color: '#888' }}>Positive</td><td>{result.n_positive}</td></tr>
                  <tr><td style={{ color: '#888' }}>Negative</td><td>{result.n_negative}</td></tr>
                </tbody>
              </table>
            </Card>

            <Card title="Protein Overlap (C1/C2/C3)">
              {result.c1c2c3 && (
                <div>
                  <div style={{ display: 'flex', gap: 4, height: 24, borderRadius: 4, overflow: 'hidden', marginBottom: 8 }}>
                    <div style={{ flex: result.c1c2c3.c1_frac, background: '#ef5350', minWidth: result.c1c2c3.c1_frac > 0 ? 2 : 0 }} />
                    <div style={{ flex: result.c1c2c3.c2_frac, background: '#ff9800', minWidth: result.c1c2c3.c2_frac > 0 ? 2 : 0 }} />
                    <div style={{ flex: result.c1c2c3.c3_frac, background: '#4caf50', minWidth: result.c1c2c3.c3_frac > 0 ? 2 : 0 }} />
                  </div>
                  <div style={{ fontSize: 12, display: 'flex', gap: 16 }}>
                    <span><span style={{ color: '#ef5350' }}>C1</span> {(result.c1c2c3.c1_frac * 100).toFixed(1)}%</span>
                    <span><span style={{ color: '#ff9800' }}>C2</span> {(result.c1c2c3.c2_frac * 100).toFixed(1)}%</span>
                    <span><span style={{ color: '#4caf50' }}>C3</span> {(result.c1c2c3.c3_frac * 100).toFixed(1)}%</span>
                  </div>
                  {result.c1c2c3.note && <div style={{ fontSize: 11, color: '#888', marginTop: 4 }}>{result.c1c2c3.note}</div>}
                </div>
              )}
            </Card>
          </div>

          {result.blind_check?.is_blind && (
            <Card style={{ marginTop: 16, background: '#fff3e0', border: '1px solid #ffb74d' }}>
              <div style={{ fontSize: 13, color: '#e65100' }}>{result.blind_check.note}</div>
            </Card>
          )}

          <Card title="Baseline Ladder" style={{ marginTop: 16 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: '2px solid #ddd' }}>
                  <th style={{ textAlign: 'left', padding: 8 }}>Baseline</th>
                  <th style={{ textAlign: 'center', padding: 8 }}>AUROC</th>
                  <th style={{ textAlign: 'center', padding: 8 }}>CI95 Low</th>
                  <th style={{ textAlign: 'center', padding: 8 }}>CI95 High</th>
                  <th style={{ textAlign: 'center', padding: 8 }}>Mode</th>
                </tr>
              </thead>
              <tbody>
                {result.baseline_ladder?.map((b: any, i: number) => (
                  <tr key={i} style={{ borderBottom: '1px solid #eee' }}>
                    <td style={{ padding: 8 }}>{b.baseline}</td>
                    <td style={{ textAlign: 'center', padding: 8, fontFamily: 'monospace', fontWeight: 600 }}>
                      {b.auroc?.toFixed(4) ?? 'N/A'}
                    </td>
                    <td style={{ textAlign: 'center', padding: 8, fontFamily: 'monospace', color: '#888' }}>
                      {b.auroc_lo?.toFixed(4) ?? '-'}
                    </td>
                    <td style={{ textAlign: 'center', padding: 8, fontFamily: 'monospace', color: '#888' }}>
                      {b.auroc_hi?.toFixed(4) ?? '-'}
                    </td>
                    <td style={{ textAlign: 'center', padding: 8, fontSize: 11 }}>{b.mode}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}
    </PageLayout>
  )
}
