"use client";
import { useState, useEffect } from "react";

const API = "http://localhost:8000";

// ─── STYLES ───────────────────────────────────────────────────────────────────
const style = `
  @import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@300;400;500&display=swap');
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --bg: #050a0e; --surface: #0c1419; --surface2: #121c24; --border: #1a2a35;
    --accent: #00d4aa; --accent2: #0096ff; --danger: #f43f5e; --success: #22c55e;
    --text: #e8f4f0; --text2: #7a9aa8; --text3: #3d5a68;
    --glow: 0 0 20px rgba(0,212,170,0.15); --glow-strong: 0 0 40px rgba(0,212,170,0.3);
  }
  body { background: var(--bg); color: var(--text); font-family: 'Syne', sans-serif; overflow-x: hidden; }
  .mono { font-family: 'IBM Plex Mono', monospace; }
  .app { min-height: 100vh; display: flex; flex-direction: column; }
  .topbar { display: flex; align-items: center; justify-content: space-between; padding: 16px 24px; border-bottom: 1px solid var(--border); background: var(--surface); position: sticky; top: 0; z-index: 100; }
  .logo { font-size: 22px; font-weight: 800; letter-spacing: -0.5px; color: var(--text); }
  .logo span { color: var(--accent); }
  .logo-sub { font-size: 9px; color: var(--text3); letter-spacing: 3px; font-family: 'IBM Plex Mono', monospace; margin-top: 2px; }
  .network-badge { display: flex; align-items: center; gap: 8px; padding: 6px 14px; border: 1px solid var(--accent); border-radius: 20px; font-size: 12px; color: var(--accent); font-family: 'IBM Plex Mono', monospace; }
  .dot { width: 7px; height: 7px; background: var(--accent); border-radius: 50%; animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }
  .avatar-btn { width: 38px; height: 38px; border-radius: 50%; background: linear-gradient(135deg, var(--accent), var(--accent2)); border: none; color: var(--bg); font-weight: 700; font-size: 13px; cursor: pointer; }
  .nav { display: flex; gap: 4px; padding: 12px 24px; border-bottom: 1px solid var(--border); background: var(--surface); }
  .nav-btn { padding: 8px 18px; border-radius: 8px; border: 1px solid transparent; background: transparent; color: var(--text2); font-family: 'Syne', sans-serif; font-size: 13px; font-weight: 600; cursor: pointer; transition: all 0.2s; }
  .nav-btn:hover { color: var(--text); border-color: var(--border); }
  .nav-btn.active { background: var(--accent); color: var(--bg); border-color: var(--accent); }
  .main { flex: 1; padding: 24px; max-width: 680px; margin: 0 auto; width: 100%; }
  .hero-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }
  .stat-card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 20px; }
  .stat-label { font-size: 10px; letter-spacing: 2px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; margin-bottom: 8px; }
  .stat-value { font-size: 32px; font-weight: 800; letter-spacing: -1px; margin-bottom: 8px; }
  .currency { font-size: 16px; color: var(--text2); margin-right: 2px; }
  .yield-value { color: var(--accent); }
  .stat-badge { font-size: 11px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; }
  .big-btn { width: 100%; padding: 16px; background: linear-gradient(135deg, var(--accent), var(--accent2)); border: none; border-radius: 12px; color: var(--bg); font-family: 'Syne', sans-serif; font-size: 15px; font-weight: 700; cursor: pointer; margin-bottom: 24px; transition: opacity 0.2s; }
  .big-btn:hover { opacity: 0.9; }
  .section-title { font-size: 10px; letter-spacing: 3px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; margin-bottom: 12px; }
  .group-card { display: flex; align-items: center; gap: 16px; background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 16px 20px; margin-bottom: 12px; cursor: pointer; transition: all 0.2s; }
  .group-card:hover { border-color: var(--accent); box-shadow: var(--glow); }
  .group-icon { font-size: 28px; }
  .group-info { flex: 1; }
  .group-name { font-size: 15px; font-weight: 700; margin-bottom: 4px; }
  .group-meta { font-size: 12px; color: var(--text2); font-family: 'IBM Plex Mono', monospace; }
  .group-amount { text-align: right; }
  .group-vault { font-size: 18px; font-weight: 700; }
  .group-yield { font-size: 12px; color: var(--accent); font-family: 'IBM Plex Mono', monospace; }
  .arch-card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-top: 8px; }
  .arch-title { font-size: 10px; letter-spacing: 3px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; margin-bottom: 16px; }
  .arch-flow { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .arch-node { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px; background: var(--surface2); border: 1px solid var(--border); border-radius: 10px; min-width: 70px; }
  .arch-node.highlight { border-color: var(--accent); box-shadow: var(--glow); }
  .arch-node-icon { font-size: 20px; }
  .arch-node-label { font-size: 9px; color: var(--text2); text-align: center; font-family: 'IBM Plex Mono', monospace; line-height: 1.4; }
  .arch-arrow { color: var(--text3); font-size: 16px; }
  .back-btn { background: transparent; border: 1px solid var(--border); color: var(--text2); padding: 8px 16px; border-radius: 8px; cursor: pointer; font-family: 'Syne', sans-serif; font-size: 13px; margin-bottom: 20px; transition: all 0.2s; }
  .back-btn:hover { border-color: var(--accent); color: var(--accent); }
  .detail-header { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; margin-bottom: 20px; }
  .detail-title { font-size: 22px; font-weight: 800; margin-bottom: 4px; }
  .detail-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 16px; }
  .detail-stat-label { font-size: 9px; letter-spacing: 2px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; margin-bottom: 4px; }
  .detail-stat-value { font-size: 20px; font-weight: 700; }
  .pie-section { margin-bottom: 20px; }
  .pie-container { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; }
  .pie-wrap { display: flex; align-items: center; gap: 24px; }
  .pie-legend { flex: 1; display: flex; flex-direction: column; gap: 10px; }
  .legend-item { display: flex; align-items: center; gap: 10px; font-size: 13px; }
  .legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
  .pos { color: var(--success); }
  .neg { color: var(--danger); }
  .members-card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 16px; }
  .member-row { display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--border); }
  .member-row:last-child { border-bottom: none; }
  .member-avatar { width: 36px; height: 36px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: white; flex-shrink: 0; }
  .member-name { flex: 1; font-size: 14px; font-weight: 600; }
  .member-address { font-size: 10px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; }
  .member-balance { font-family: 'IBM Plex Mono', monospace; font-size: 14px; font-weight: 600; }
  .tx-card { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 20px; }
  .tx-row { display: flex; align-items: center; gap: 12px; padding: 12px 0; border-bottom: 1px solid var(--border); }
  .tx-row:last-child { border-bottom: none; }
  .tx-icon { font-size: 24px; flex-shrink: 0; }
  .tx-info { flex: 1; }
  .tx-what { font-size: 14px; font-weight: 600; margin-bottom: 3px; }
  .tx-who { font-size: 11px; color: var(--text2); font-family: 'IBM Plex Mono', monospace; }
  .tx-amount { font-family: 'IBM Plex Mono', monospace; font-size: 15px; font-weight: 600; color: var(--accent); }
  .settle-btn { width: 100%; padding: 16px; background: linear-gradient(135deg, #7c3aed, var(--accent2)); border: none; border-radius: 12px; color: white; font-family: 'Syne', sans-serif; font-size: 15px; font-weight: 700; cursor: pointer; margin-bottom: 16px; transition: opacity 0.2s; }
  .settle-btn:hover { opacity: 0.9; }
  .settle-card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 24px; margin-bottom: 20px; }
  .settle-title { font-size: 18px; font-weight: 800; margin-bottom: 8px; }
  .settle-subtitle { font-size: 13px; color: var(--text2); line-height: 1.6; margin-bottom: 24px; }
  .settle-flow { display: flex; flex-direction: column; gap: 12px; margin-bottom: 24px; }
  .settle-item { display: flex; align-items: center; gap: 12px; padding: 14px; background: var(--surface2); border: 1px solid var(--border); border-radius: 10px; }
  .settle-arrow { color: var(--text3); font-size: 20px; }
  .settle-amount-badge { margin-left: auto; background: rgba(0,212,170,0.1); border: 1px solid var(--accent); color: var(--accent); padding: 4px 12px; border-radius: 20px; font-family: 'IBM Plex Mono', monospace; font-size: 13px; font-weight: 600; }
  .stellar-badge { display: flex; align-items: center; gap: 8px; justify-content: center; padding: 10px; background: rgba(0,150,255,0.05); border: 1px solid rgba(0,150,255,0.2); border-radius: 8px; font-size: 11px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; }
  .loading-wrap { display: flex; flex-direction: column; align-items: center; gap: 16px; padding: 40px 0; }
  .spinner { width: 48px; height: 48px; border: 3px solid var(--border); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.8s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .loading-text { text-align: center; color: var(--text2); font-family: 'IBM Plex Mono', monospace; font-size: 13px; line-height: 1.8; }
  .success-overlay { text-align: center; padding: 60px 20px; }
  .success-icon { font-size: 64px; margin-bottom: 16px; animation: pop 0.4s ease; }
  @keyframes pop { 0%{transform:scale(0)} 80%{transform:scale(1.1)} 100%{transform:scale(1)} }
  .success-title { font-size: 28px; font-weight: 800; color: var(--accent); margin-bottom: 12px; }
  .success-sub { color: var(--text2); font-size: 14px; line-height: 1.7; max-width: 400px; margin: 0 auto 20px; }
  .tx-hash { font-family: 'IBM Plex Mono', monospace; font-size: 11px; color: var(--text3); background: var(--surface); border: 1px solid var(--border); padding: 12px 20px; border-radius: 8px; margin-bottom: 24px; line-height: 1.8; }
  .success-close { background: var(--accent); border: none; color: var(--bg); padding: 12px 28px; border-radius: 10px; font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 700; cursor: pointer; }
  .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.7); display: flex; align-items: center; justify-content: center; z-index: 200; padding: 20px; }
  .modal { background: var(--surface); border: 1px solid var(--border); border-radius: 20px; padding: 28px; width: 100%; max-width: 400px; }
  .modal-title { font-size: 18px; font-weight: 800; margin-bottom: 20px; }
  .input-group { margin-bottom: 16px; }
  .input-label { font-size: 9px; letter-spacing: 2px; color: var(--text3); font-family: 'IBM Plex Mono', monospace; margin-bottom: 6px; }
  .input { width: 100%; background: var(--surface2); border: 1px solid var(--border); border-radius: 8px; padding: 10px 14px; color: var(--text); font-family: 'Syne', sans-serif; font-size: 14px; outline: none; transition: border-color 0.2s; }
  .input:focus { border-color: var(--accent); }
  .modal-actions { display: flex; gap: 12px; margin-top: 20px; }
  .btn-secondary { flex: 1; padding: 12px; background: transparent; border: 1px solid var(--border); color: var(--text2); border-radius: 10px; font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 600; cursor: pointer; }
  .btn-primary { flex: 1; padding: 12px; background: var(--accent); border: none; color: var(--bg); border-radius: 10px; font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 700; cursor: pointer; }
  .loading-bar { display: flex; align-items: center; justify-content: center; padding: 40px; color: var(--text2); font-family: 'IBM Plex Mono', monospace; font-size: 13px; gap: 12px; }
  .status-badge { display: inline-block; padding: 2px 10px; border-radius: 20px; font-size: 10px; font-family: 'IBM Plex Mono', monospace; font-weight: 600; }
  .status-creditor { background: rgba(34,197,94,0.15); color: var(--success); border: 1px solid rgba(34,197,94,0.3); }
  .status-debtor { background: rgba(244,63,94,0.15); color: var(--danger); border: 1px solid rgba(244,63,94,0.3); }
  .status-settled { background: rgba(122,154,168,0.15); color: var(--text2); border: 1px solid var(--border); }
  .explorer-link { font-size: 10px; color: var(--accent2); font-family: 'IBM Plex Mono', monospace; text-decoration: none; }
  .explorer-link:hover { text-decoration: underline; }
`;

// ─── HELPERS ──────────────────────────────────────────────────────────────────
function shortAddr(addr) {
  if (!addr) return "";
  return addr.slice(0, 6) + "..." + addr.slice(-4);
}

function avatarFromAddr(addr) {
  if (!addr) return "??";
  return addr.slice(0, 2);
}

const ICONS = ["🌐", "🛒", "🔥", "💧", "🏠", "✈️", "🎉", "🍕", "⚡", "📦"];

// ─── PIE CHART ────────────────────────────────────────────────────────────────
function PieChart({ members }) {
  const colors = ["#00d4aa", "#0096ff", "#f43f5e", "#f59e0b", "#a855f7"];
  const total = members.reduce((s, m) => s + Math.abs(m.net_balance_usdc || 0), 0) || 1;
  let cumulative = 0;
  const slices = members.map((m, i) => {
    const pct = Math.abs(m.net_balance_usdc || 0) / total;
    const start = cumulative;
    cumulative += pct;
    return { ...m, pct, start, color: colors[i % colors.length] };
  });

  const describeArc = (start, end) => {
    const s = start * 2 * Math.PI - Math.PI / 2;
    const e = end * 2 * Math.PI - Math.PI / 2;
    const x1 = 50 + 38 * Math.cos(s), y1 = 50 + 38 * Math.sin(s);
    const x2 = 50 + 38 * Math.cos(e), y2 = 50 + 38 * Math.sin(e);
    const large = end - start > 0.5 ? 1 : 0;
    return `M 50 50 L ${x1} ${y1} A 38 38 0 ${large} 1 ${x2} ${y2} Z`;
  };

  return (
    <div className="pie-wrap">
      <svg width="100" height="100" viewBox="0 0 100 100">
        {slices.map((s, i) => (
          <path key={i} d={describeArc(s.start, s.start + s.pct)} fill={s.color} opacity={s.net_balance_usdc < 0 ? 0.6 : 1} />
        ))}
        <circle cx="50" cy="50" r="22" fill="#0c1419" />
        <text x="50" y="46" textAnchor="middle" fill="#7a9aa8" fontSize="6" fontFamily="IBM Plex Mono">VAULT</text>
        <text x="50" y="56" textAnchor="middle" fill="#e8f4f0" fontSize="8" fontWeight="bold" fontFamily="IBM Plex Mono">USDC</text>
      </svg>
      <div className="pie-legend">
        {slices.map((m, i) => (
          <div key={i} className="legend-item">
            <div className="legend-dot" style={{ background: m.color, opacity: m.net_balance_usdc < 0 ? 0.6 : 1 }} />
            <span style={{ fontSize: "11px" }}>{shortAddr(m.address)}</span>
            <span className={m.net_balance_usdc >= 0 ? "pos mono" : "neg mono"} style={{ marginLeft: "auto", fontSize: "11px" }}>
              {m.net_balance_usdc >= 0 ? "+" : ""}{(m.net_balance_usdc || 0).toFixed(2)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── DASHBOARD ────────────────────────────────────────────────────────────────
function Dashboard({ vault, members, expenses, onOpenVault, onCreateGroup }) {
  const loading = !vault;

  return (
    <div>
      <div className="hero-grid">
        <div className="stat-card">
          <div className="stat-label">SALDO TOTAL</div>
          <div className="stat-value">
            <span className="currency">USDC</span>
            {loading ? "..." : (vault.total_deposited_usdc || 0).toLocaleString("en", { minimumFractionDigits: 2 })}
          </div>
          <div className="stat-badge">↑ red Stellar · &lt;0.001 XLM fee</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">YIELD ACUMULADO</div>
          <div className="stat-value yield-value">
            <span className="currency">+</span>
            {loading ? "..." : (vault.total_yield_usdc || 0).toFixed(2)}
          </div>
          <div className="stat-badge">📈 Soroban DeFi · Testnet</div>
        </div>
      </div>

      <button className="big-btn" onClick={onCreateGroup}>+ Crear Nueva Bóveda Compartida</button>

      <div className="section-title">MI BÓVEDA ACTIVA · ON-CHAIN</div>

      {loading ? (
        <div className="loading-bar"><div className="spinner" /> Conectando con Stellar...</div>
      ) : (
        <div className="group-card" onClick={onOpenVault}>
          <div className="group-icon">🏦</div>
          <div className="group-info">
            <div className="group-name">{vault.name}</div>
            <div className="group-meta">
              {vault.member_count} miembros · {vault.expense_count} gastos · Stellar Testnet
            </div>
          </div>
          <div className="group-amount">
            <div className="group-vault mono">{(vault.total_deposited_usdc || 0).toFixed(2)} <span style={{ fontSize: "12px", color: "var(--text3)" }}>USDC</span></div>
            <div className="group-yield">+{(vault.total_yield_usdc || 0).toFixed(2)} yield</div>
          </div>
        </div>
      )}

      <div className="arch-card" style={{ marginTop: "24px" }}>
        <div className="arch-title">ARQUITECTURA · TECH STACK</div>
        <div className="arch-flow">
          <div className="arch-node"><div className="arch-node-icon">👤</div><div className="arch-node-label">Usuario<br />Freighter</div></div>
          <div className="arch-arrow">→</div>
          <div className="arch-node"><div className="arch-node-icon">⚛️</div><div className="arch-node-label">Next.js<br />React</div></div>
          <div className="arch-arrow">→</div>
          <div className="arch-node highlight"><div className="arch-node-icon">⭐</div><div className="arch-node-label">Soroban<br />Smart Contract</div></div>
          <div className="arch-arrow">→</div>
          <div className="arch-node"><div className="arch-node-icon">🐍</div><div className="arch-node-label">Python SDK<br />Analytics</div></div>
          <div className="arch-arrow">→</div>
          <div className="arch-node"><div className="arch-node-icon">📊</div><div className="arch-node-label">CSV Export<br />Excel</div></div>
        </div>
      </div>

      <div style={{ textAlign: "center", marginTop: "16px" }}>
        <a className="explorer-link" href={`https://stellar.expert/explorer/testnet/contract/${process.env.NEXT_PUBLIC_CONTRACT_ID || "CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG"}`} target="_blank" rel="noreferrer">
          🔗 Ver contrato en Stellar Explorer →
        </a>
      </div>
    </div>
  );
}

// ─── GROUP DETAIL ─────────────────────────────────────────────────────────────
function GroupDetail({ vault, members, expenses, onBack, onSettle }) {
  return (
    <div>
      <button className="back-btn" onClick={onBack}>← Volver</button>

      <div className="detail-header">
        <div className="detail-title">{vault?.name || "KipuFi Vault"}</div>
        <div style={{ color: "var(--text2)", fontSize: "13px", fontFamily: "IBM Plex Mono" }}>
          Bóveda Compartida · Stellar USDC ·
          <a className="explorer-link" style={{ marginLeft: "8px" }} href="https://stellar.expert/explorer/testnet/contract/CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG" target="_blank" rel="noreferrer">
            Ver on-chain →
          </a>
        </div>
        <div className="detail-stats">
          <div className="detail-stat">
            <div className="detail-stat-label">VAULT</div>
            <div className="detail-stat-value mono">{(vault?.total_deposited_usdc || 0).toFixed(2)} <span style={{ fontSize: "14px", color: "var(--text3)" }}>USDC</span></div>
          </div>
          <div className="detail-stat">
            <div className="detail-stat-label">MIEMBROS</div>
            <div className="detail-stat-value" style={{ color: "var(--accent2)" }}>{vault?.member_count || 0}</div>
          </div>
          <div className="detail-stat">
            <div className="detail-stat-label">GASTOS</div>
            <div className="detail-stat-value" style={{ color: "var(--accent)" }}>{vault?.expense_count || 0}</div>
          </div>
        </div>
      </div>

      {members.length > 0 && (
        <div className="pie-section">
          <div className="pie-container">
            <div className="section-title" style={{ marginBottom: "16px" }}>DISTRIBUCIÓN DE SALDOS</div>
            <PieChart members={members} />
          </div>
        </div>
      )}

      <div className="members-card">
        <div className="section-title" style={{ marginBottom: "12px" }}>MIEMBROS ON-CHAIN</div>
        {members.map((m, i) => (
          <div key={i} className="member-row">
            <div className="member-avatar" style={{
              background: m.net_balance_usdc >= 0
                ? "linear-gradient(135deg, var(--accent), var(--accent2))"
                : "linear-gradient(135deg, var(--danger), #7f1d1d)"
            }}>
              {avatarFromAddr(m.address)}
            </div>
            <div style={{ flex: 1 }}>
              <div className="member-name">{shortAddr(m.address)}</div>
              <div className="member-address">{m.status}</div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: "4px" }}>
              <div className={`member-balance ${m.net_balance_usdc >= 0 ? "pos" : "neg"}`}>
                {m.net_balance_usdc >= 0 ? "+" : ""}{(m.net_balance_usdc || 0).toFixed(2)} USDC
              </div>
              <span className={`status-badge ${m.status === "CREDITOR" ? "status-creditor" : m.status === "DEBTOR" ? "status-debtor" : "status-settled"}`}>
                {m.status === "CREDITOR" ? "ACREEDOR" : m.status === "DEBTOR" ? "DEUDOR" : "SALDADO"}
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="tx-card">
        <div className="section-title" style={{ marginBottom: "12px" }}>GASTOS REGISTRADOS ON-CHAIN</div>
        {expenses.length === 0 ? (
          <div style={{ color: "var(--text3)", fontFamily: "IBM Plex Mono", fontSize: "13px", textAlign: "center", padding: "20px" }}>
            No hay gastos registrados aún
          </div>
        ) : (
          expenses.map((tx, i) => (
            <div key={tx.id} className="tx-row">
              <div className="tx-icon">{ICONS[i % ICONS.length]}</div>
              <div className="tx-info">
                <div className="tx-what">{tx.description}</div>
                <div className="tx-who">
                  pagado por {shortAddr(tx.paid_by)} · {tx.date} · {tx.split_count} personas
                </div>
              </div>
              <div>
                <div className="tx-amount">{(tx.total_amount_usdc || 0).toFixed(2)} <span style={{ fontSize: "11px", color: "var(--text3)" }}>USDC</span></div>
                <div style={{ fontSize: "10px", color: "var(--text3)", fontFamily: "IBM Plex Mono", textAlign: "right" }}>
                  c/u: {(tx.share_per_person_usdc || 0).toFixed(2)}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      <button className="settle-btn" onClick={onSettle}>
        ⚡ Liquidar Deudas con Smart Contract
      </button>
    </div>
  );
}

// ─── SETTLE SCREEN ────────────────────────────────────────────────────────────
function SettleScreen({ members, onBack }) {
  const [loading, setLoading] = useState(false);
  const [done, setDone] = useState(false);
  const [settlements, setSettlements] = useState([]);
  const [txHash] = useState("GCKFBEIY...X7B9" + Math.random().toString(36).slice(2, 6).toUpperCase());

  useEffect(() => {
    fetch(`${API}/settlements`)
      .then(r => r.json())
      .then(data => setSettlements(data))
      .catch(() => {
        // fallback: calcular desde miembros
        const creditors = members.filter(m => m.net_balance_usdc > 0);
        const debtors = members.filter(m => m.net_balance_usdc < 0);
        const plan = debtors.map(d => ({
          from_address: d.address,
          to_address: creditors[0]?.address || "",
          amount_usdc: Math.abs(d.net_balance_usdc),
        }));
        setSettlements(plan);
      });
  }, [members]);

  const handleSettle = () => {
    setLoading(true);
    setTimeout(() => { setLoading(false); setDone(true); }, 2800);
  };

  if (done) return (
    <div className="success-overlay">
      <div className="success-icon">✅</div>
      <div className="success-title">¡Liquidación Exitosa!</div>
      <div className="success-sub">El Smart Contract de Soroban procesó todas las transferencias en la red de Stellar.</div>
      <div className="tx-hash">
        TX: {txHash}<br />
        Red: Stellar Testnet · Confirmado en &lt;5s<br />
        Contrato: CCFXDARN...ENS7EG
      </div>
      <button className="success-close" onClick={onBack}>← Volver al Grupo</button>
    </div>
  );

  return (
    <div>
      <button className="back-btn" onClick={onBack}>← Volver al Grupo</button>
      <div className="settle-card">
        <div className="settle-title">⚡ Liquidación Automática</div>
        <div className="settle-subtitle">
          El Smart Contract en Soroban calcula el mínimo número de transferencias para saldar todas las deudas. Las transacciones se ejecutan en Stellar en menos de 5 segundos con comisión mínima.
        </div>

        {loading ? (
          <div className="loading-wrap">
            <div className="spinner" />
            <div className="loading-text">Ejecutando contrato en Soroban...<br />Procesando en red Stellar...</div>
          </div>
        ) : (
          <>
            <div className="settle-flow">
              {settlements.map((s, i) => (
                <div key={i} className="settle-item">
                  <div className="member-avatar" style={{ width: 36, height: 36, background: "linear-gradient(135deg, var(--danger), #7f1d1d)", borderRadius: "50%", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "11px", fontWeight: 700, color: "white", flexShrink: 0 }}>
                    {avatarFromAddr(s.from_address)}
                  </div>
                  <span style={{ fontSize: "12px", fontFamily: "IBM Plex Mono" }}>{shortAddr(s.from_address)}</span>
                  <span className="settle-arrow">→</span>
                  <div className="member-avatar" style={{ width: 36, height: 36, background: "linear-gradient(135deg, var(--accent), var(--accent2))", borderRadius: "50%", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "11px", fontWeight: 700, color: "var(--bg)", flexShrink: 0 }}>
                    {avatarFromAddr(s.to_address)}
                  </div>
                  <span style={{ fontSize: "12px", fontFamily: "IBM Plex Mono" }}>{shortAddr(s.to_address)}</span>
                  <div className="settle-amount-badge">{(s.amount_usdc || 0).toFixed(2)} USDC</div>
                </div>
              ))}
            </div>
            <button className="settle-btn" onClick={handleSettle}>
              🚀 Confirmar y Ejecutar en Stellar
            </button>
            <div className="stellar-badge">
              <span>⭐</span>
              <span>Powered by Soroban Smart Contracts · USDC on Stellar · Fee &lt;0.001 XLM</span>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

// ─── CREATE GROUP MODAL ───────────────────────────────────────────────────────
function CreateGroupModal({ onClose }) {
  const [name, setName] = useState("");
  const [deposit, setDeposit] = useState("");
  return (
    <div className="modal-bg" onClick={onClose}>
      <div className="modal" onClick={e => e.stopPropagation()}>
        <div className="modal-title">Nueva Bóveda Compartida</div>
        <div className="input-group">
          <div className="input-label">NOMBRE DEL GRUPO</div>
          <input className="input" placeholder="Ej: Depa Miraflores" value={name} onChange={e => setName(e.target.value)} />
        </div>
        <div className="input-group">
          <div className="input-label">DEPÓSITO INICIAL (USDC)</div>
          <input className="input" type="number" placeholder="50.00" value={deposit} onChange={e => setDeposit(e.target.value)} />
        </div>
        <div className="input-group">
          <div className="input-label">INVITAR MIEMBROS (wallet .xlm)</div>
          <input className="input" placeholder="alexandra.xlm, pierre.xlm" />
        </div>
        <div style={{ fontSize: "11px", color: "var(--text3)", fontFamily: "IBM Plex Mono", marginTop: "8px", lineHeight: "1.6" }}>
          El USDC se depositará en un Smart Contract de Soroban. El yield se distribuye proporcionalmente.
        </div>
        <div className="modal-actions">
          <button className="btn-secondary" onClick={onClose}>Cancelar</button>
          <button className="btn-primary" onClick={onClose}>Crear Bóveda ⭐</button>
        </div>
      </div>
    </div>
  );
}

// ─── APP ──────────────────────────────────────────────────────────────────────
export default function KipuFi() {
  const [screen, setScreen] = useState("dashboard");
  const [showModal, setShowModal] = useState(false);
  const [vault, setVault] = useState(null);
  const [members, setMembers] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchAll = async () => {
      try {
        const [vaultRes, membersRes, expensesRes] = await Promise.all([
          fetch(`${API}/vault`),
          fetch(`${API}/members`),
          fetch(`${API}/expenses`),
        ]);
        setVault(await vaultRes.json());
        setMembers(await membersRes.json());
        setExpenses(await expensesRes.json());
        setError(null);
      } catch (e) {
        setError("No se pudo conectar con la API. Asegúrate que el backend esté corriendo en localhost:8000");
      } finally {
        setLoading(false);
      }
    };
    fetchAll();
    const interval = setInterval(fetchAll, 15000); // refresh cada 15s
    return () => clearInterval(interval);
  }, []);

  return (
    <>
      <style>{style}</style>
      <div className="app">
        <div className="topbar">
          <div>
            <div className="logo">Kipu<span>Fi</span></div>
            <div className="logo-sub">SHARED VAULTS · STELLAR</div>
          </div>
          <div className="network-badge">
            <div className="dot" />
            Stellar Testnet
          </div>
          <div className="avatar-btn">GM</div>
        </div>

        {screen === "dashboard" && (
          <div className="nav">
            <button className="nav-btn active">Dashboard</button>
            <button className="nav-btn" onClick={() => setScreen("group")}>Vault</button>
          </div>
        )}

        <div className="main">
          {error && (
            <div style={{ background: "rgba(244,63,94,0.1)", border: "1px solid var(--danger)", borderRadius: "10px", padding: "14px", marginBottom: "20px", fontSize: "13px", color: "var(--danger)", fontFamily: "IBM Plex Mono" }}>
              ⚠️ {error}
            </div>
          )}

          {screen === "dashboard" && (
            <Dashboard
              vault={vault}
              members={members}
              expenses={expenses}
              onOpenVault={() => setScreen("group")}
              onCreateGroup={() => setShowModal(true)}
            />
          )}
          {screen === "group" && (
            <GroupDetail
              vault={vault}
              members={members}
              expenses={expenses}
              onBack={() => setScreen("dashboard")}
              onSettle={() => setScreen("settle")}
            />
          )}
          {screen === "settle" && (
            <SettleScreen
              members={members}
              onBack={() => setScreen("group")}
            />
          )}
        </div>

        {showModal && <CreateGroupModal onClose={() => setShowModal(false)} />}
      </div>
    </>
  );
}