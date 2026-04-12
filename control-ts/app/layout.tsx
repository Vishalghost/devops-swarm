export const metadata = { title: "DevOps Swarm", description: "Multi-agent DevOps control plane" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "ui-sans-serif, system-ui", background: "#0b0d12", color: "#e6e8ee" }}>
        {children}
      </body>
    </html>
  );
}
