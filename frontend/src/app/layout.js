import '../styles/globals.css'

export const metadata = {
    title: 'Career Intelligence',
    description: 'Autonomous AI Career System',
}

export default function RootLayout({ children }) {
    return (
        <html lang="en">
            <body>{children}</body>
        </html>
    )
}
