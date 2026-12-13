import { ReactNode } from 'react'

interface Props {
  title: string
  subtitle?: string
  children: ReactNode
}

export default function PageLayout({ title, subtitle, children }: Props) {
  return (
    <div style={{ padding: '24px 32px', maxWidth: 1200 }}>
      <h2 style={{ margin: 0, fontSize: 24, fontWeight: 700 }}>{title}</h2>
      {subtitle && <p style={{ color: '#666', margin: '4px 0 0', fontSize: 14 }}>{subtitle}</p>}
      <div style={{ marginTop: 24 }}>{children}</div>
    </div>
  )
}
