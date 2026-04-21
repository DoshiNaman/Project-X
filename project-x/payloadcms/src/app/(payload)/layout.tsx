import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Payload CMS Admin',
  description: 'PostgreSQL Database Management',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
