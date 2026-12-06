import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title: 'AI Market Monitor', description: '美股 AI 产业链行情看板' };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="zh-CN"><body>{children}</body></html>; }
