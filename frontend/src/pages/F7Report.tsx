import { useState, useEffect, useCallback } from 'react'
import PageLayout from '../components/PageLayout'
import Card from '../components/Card'
import FileUpload from '../components/FileUpload'

interface ChecklistItem {
  id: number; category: string; item: string;
  dome_map: string | null; tripod: string;
}

export default function F7Report() {
  const [checklist, setChecklist] = useState<ChecklistItem[]>([])
  const [answers, setAnswers] = useState<Record<number, { status: string; value: string; notes: string }>>({})
  const [report, setReport] = useState<any>(null)
  const [ledger, setLedger] = useState<any>(null)
  const [ledgerLoading, setLedgerLoading] = useState(false)
  const [tab, setTab] = useState<'report' | 'ledger'>('report')

  useEffect(() => {
    fetch('/api/f7/checklist').then(r => r.json()).then(setChecklist).catch(() => {})
  }, [])

  const updateAnswer = (id: number, field: string, value: string) => {
    setAnswers(prev => ({
      ...prev,
      [id]: { ...prev[id], status: prev[id]?.status || 'not_reported', value: prev[id]?.value || '', notes: prev[id]?.notes || '', [field]: value },
    }))
  }

  const generateReport = async () => {
    const form = new FormData()
    form.append('answers', JSON.stringify(answers))
    form.append('model_name', '')
    form.append('benchmark_name', '')
    const res = await fetch('/api/f7/report', { method: 'POST', body: form })
    setReport(await res.json())
  }

  const handleLedgerFile = useCallback(async (file: File) => {
    setLedgerLoading(true)
    const form = new FormData()
    form.append('file', file)
    form.append('model_name', 'User model')
    const res = await fetch('/api/f7/ledger/create', { method: 'POST', body: form })
    setLedger(await res.json())
    setLedgerLoading(false)
  }, [])

  const exportJSON = () => {
    if (!report) return
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url; a.download = 'tracescope_report.json'; a.click()
    URL.revokeObjectURL(url)
  }

  const tabStyle = (active: boolean) => ({
    padding: '8px 20px', cursor: 'pointer', fontSize: 14, fontWeight: active ? 600 : 400,
    borderBottom: active ? '2px solid #1976d2' : '2px solid transparent',
    color: active ? '#1976d2' : '#666', background: 'none', border: 'none',
  })

  return (
    <PageLayout title="F7: Report Card & Prospective Ledger" subtitle="DOME/TRIPOD+AI checklist and SHA256-stamped prediction registry.">
      <div style={{ display: 'flex', borderBottom: '1px solid #ddd', marginBottom: 16 }}>
        <button style={tabStyle(tab === 'report')} onClick={() => setTab('report')}>Report Card</button>
        <button style={tabStyle(tab === 'ledger')} onClick={() => setTab('ledger')}>Prospective Ledger</button>
      </div>

      {tab === 'report' && (
        <>
          <Card title="TRACE-PPI Checklist (12 items, mapped to DOME & TRIPOD+AI)">
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ borderBottom: '2px solid #ddd' }}>
                  <th style={{ textAlign: 'center', padding: 6, width: 30 }}>#</th>
                  <th style={{ textAlign: 'left', padding: 6, width: 70 }}>Category</th>
                  <th style={{ textAlign: 'left', padding: 6 }}>Item</th>
                  <th style={{ textAlign: 'center', padding: 6, width: 120 }}>Status</th>
                  <th style={{ textAlign: 'left', padding: 6, width: 150 }}>Value</th>
                </tr>
              </thead>
              <tbody>
                {checklist.map(item => (
                  <tr key={item.id} style={{ borderBottom: '1px solid #eee' }}>
                    <td style={{ textAlign: 'center', padding: 6 }}>{item.id}</td>
                    <td style={{ padding: 6, fontSize: 11, color: '#888' }}>{item.category}</td>
                    <td style={{ padding: 6 }}>
                      {item.item}
                      {item.dome_map && <span style={{ fontSize: 10, color: '#1976d2', marginLeft: 4 }}>[{item.dome_map}]</span>}
                    </td>
                    <td style={{ textAlign: 'center', padding: 6 }}>
                      <select value={answers[item.id]?.status || 'not_reported'}
                        onChange={e => updateAnswer(item.id, 'status', e.target.value)}
                        style={{ padding: '2px 4px', fontSize: 12 }}>
                        <option value="not_reported">Not reported</option>
                        <option value="yes">Yes</option>
                        <option value="partial">Partial</option>
                        <option value="no">No</option>
                        <option value="na">N/A</option>
                      </select>
                    </td>
                    <td style={{ padding: 6 }}>
                      <input value={answers[item.id]?.value || ''} placeholder="Value..."
                        onChange={e => updateAnswer(item.id, 'value', e.target.value)}
                        style={{ width: '100%', padding: '2px 4px', fontSize: 12 }} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
              <button onClick={generateReport} style={{
                padding: '8px 20px', background: '#1976d2', color: '#fff', border: 'none',
                borderRadius: 4, cursor: 'pointer', fontWeight: 600,
              }}>Generate Report</button>
              {report && (
                <button onClick={exportJSON} style={{
                  padding: '8px 20px', background: '#43a047', color: '#fff', border: 'none',
                  borderRadius: 4, cursor: 'pointer', fontWeight: 600,
                }}>Export JSON</button>
              )}
            </div>
          </Card>

          {report && (
            <Card title="Generated Report" style={{ marginTop: 16 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 16 }}>
                <div style={{
                  width: 64, height: 64, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 28, fontWeight: 700, color: '#fff',
                  background: report.grade === 'A' ? '#43a047' : report.grade === 'B' ? '#1976d2' : report.grade === 'C' ? '#ff9800' : '#e53935',
                }}>{report.grade}</div>
                <div>
                  <div style={{ fontSize: 18, fontWeight: 700 }}>Score: {(report.score * 100).toFixed(0)}%</div>
                  <div style={{ fontSize: 13, color: '#888' }}>{report.n_reported} / {report.n_total} items reported</div>
                </div>
              </div>
            </Card>
          )}
        </>
      )}

      {tab === 'ledger' && (
        <>
          <Card style={{ marginBottom: 16, background: '#e8eaf6', border: '1px solid #9fa8da' }}>
            <div style={{ fontSize: 13 }}>
              <strong>Prospective Ledger:</strong> Upload predictions to create a SHA256-stamped entry.
              Future BioGRID releases will auto-score which predictions are confirmed.
            </div>
          </Card>

          <Card title="Create Ledger Entry">
            <div style={{ marginBottom: 12, fontSize: 12, color: '#666' }}>
              Upload TSV: protein_A, protein_B, score. Each entry gets a SHA256 hash and UTC timestamp.
            </div>
            <FileUpload onFile={handleLedgerFile} label="Upload prediction file" />
          </Card>

          {ledgerLoading && <Card style={{ marginTop: 16 }}>Creating ledger entry...</Card>}

          {ledger && !ledger.error && (
            <Card title="Ledger Entry Created" style={{ marginTop: 16 }}>
              <table style={{ fontSize: 13, width: '100%' }}>
                <tbody>
                  <tr>
                    <td style={{ color: '#888', padding: '4px 0', width: 120 }}>SHA256</td>
                    <td style={{ fontFamily: 'monospace', fontSize: 11, wordBreak: 'break-all' }}>{ledger.sha256}</td>
                  </tr>
                  <tr>
                    <td style={{ color: '#888', padding: '4px 0' }}>Timestamp</td>
                    <td style={{ fontFamily: 'monospace' }}>{ledger.timestamp}</td>
                  </tr>
                  <tr>
                    <td style={{ color: '#888', padding: '4px 0' }}>Predictions</td>
                    <td>{ledger.n_predictions}</td>
                  </tr>
                </tbody>
              </table>

              {ledger.top_predictions && (
                <div style={{ marginTop: 12 }}>
                  <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>Top predictions:</div>
                  <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 11 }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid #ddd' }}>
                        <th style={{ textAlign: 'left', padding: 4 }}>Protein A</th>
                        <th style={{ textAlign: 'left', padding: 4 }}>Protein B</th>
                        <th style={{ textAlign: 'center', padding: 4 }}>Score</th>
                      </tr>
                    </thead>
                    <tbody>
                      {ledger.top_predictions.map((p: any, i: number) => (
                        <tr key={i} style={{ borderBottom: '1px solid #eee' }}>
                          <td style={{ padding: 4, fontFamily: 'monospace' }}>{p.protein_a}</td>
                          <td style={{ padding: 4, fontFamily: 'monospace' }}>{p.protein_b}</td>
                          <td style={{ textAlign: 'center', padding: 4, fontFamily: 'monospace' }}>{p.score.toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <button onClick={() => {
                const blob = new Blob([JSON.stringify(ledger, null, 2)], { type: 'application/json' })
                const url = URL.createObjectURL(blob)
                const a = document.createElement('a')
                a.href = url; a.download = `ledger_${ledger.sha256.slice(0, 8)}.json`; a.click()
                URL.revokeObjectURL(url)
              }} style={{
                marginTop: 12, padding: '8px 20px', background: '#1976d2', color: '#fff', border: 'none',
                borderRadius: 4, cursor: 'pointer', fontWeight: 600,
              }}>Download Ledger JSON</button>
            </Card>
          )}
        </>
      )}
    </PageLayout>
  )
}
