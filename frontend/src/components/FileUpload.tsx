import { useRef, useState, DragEvent } from 'react'

interface Props {
  onFile: (file: File) => void
  accept?: string
  label?: string
}

export default function FileUpload({ onFile, accept = '.tsv,.csv,.txt', label = 'Upload file' }: Props) {
  const ref = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const [fileName, setFileName] = useState('')

  const handle = (file: File) => { setFileName(file.name); onFile(file) }

  const onDrop = (e: DragEvent) => {
    e.preventDefault(); setDrag(false)
    if (e.dataTransfer.files[0]) handle(e.dataTransfer.files[0])
  }

  return (
    <div
      onDragOver={e => { e.preventDefault(); setDrag(true) }}
      onDragLeave={() => setDrag(false)}
      onDrop={onDrop}
      onClick={() => ref.current?.click()}
      style={{
        border: `2px dashed ${drag ? '#4fc3f7' : '#ccc'}`, borderRadius: 8, padding: 32,
        textAlign: 'center', cursor: 'pointer', background: drag ? '#e3f2fd' : '#fff',
        transition: 'all 0.2s',
      }}
    >
      <input ref={ref} type="file" accept={accept} style={{ display: 'none' }}
        onChange={e => e.target.files?.[0] && handle(e.target.files[0])} />
      <div style={{ fontSize: 32, marginBottom: 8 }}>📁</div>
      <div style={{ fontWeight: 600 }}>{label}</div>
      <div style={{ fontSize: 12, color: '#888', marginTop: 4 }}>
        {fileName || 'Drag & drop or click to browse. TSV/CSV format.'}
      </div>
    </div>
  )
}
