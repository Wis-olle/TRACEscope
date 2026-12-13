import { ReactNode } from 'react'

interface Props {
  title?: string
  children: ReactNode
  style?: React.CSSProperties
}

export default function Card({ title, children, style }: Props) {
  return (
    <div style={{ background: '#fff', borderRadius: 8, padding: 20, boxShadow: '0 1px 3px rgba(0,0,0,0.1)', ...style }}>
      {title && <h3 style={{ margin: '0 0 12px', fontSize: 16, fontWeight: 600 }}>{title}</h3>}
      {children}
    </div>
  )
}
