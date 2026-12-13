interface Props {
  progress: number
  message?: string
}

export default function ProgressBar({ progress, message }: Props) {
  return (
    <div style={{ margin: '16px 0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 4 }}>
        <span>{message || 'Processing...'}</span>
        <span>{Math.round(progress * 100)}%</span>
      </div>
      <div style={{ background: '#e0e0e0', borderRadius: 4, height: 8, overflow: 'hidden' }}>
        <div style={{
          background: 'linear-gradient(90deg, #4fc3f7, #0288d1)',
          height: '100%', width: `${progress * 100}%`,
          transition: 'width 0.3s ease',
          borderRadius: 4,
        }} />
      </div>
    </div>
  )
}
