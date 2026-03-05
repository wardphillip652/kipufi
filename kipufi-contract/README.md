# KipuFi — Smart Contract (Soroban / Stellar)

> Build on Stellar Chile Ideatón 2025 · GianMarco · UNI

## Arquitectura del Contrato

```
┌─────────────────────────────────────────────────────────┐
│                  KipuFiContract                          │
├─────────────────────────────────────────────────────────┤
│  ESTADO (Storage)                                        │
│  ├── VaultInfo        → instance storage (global)        │
│  ├── Member(Address)  → persistent storage (por wallet)  │
│  ├── Expense(u32)     → persistent storage (por gasto)   │
│  └── MemberList       → instance storage (Vec<Address>)  │
├─────────────────────────────────────────────────────────┤
│  FUNCIONES                                               │
│  ├── initialize()       Crea el vault                    │
│  ├── add_member()       Invita miembro (solo admin)      │
│  ├── deposit()          Deposita USDC al vault           │
│  ├── record_expense()   Registra gasto + divide deuda    │
│  ├── settle()      🚀  Liquidación automática on-chain   │
│  ├── preview_settlement() Simula sin ejecutar            │
│  ├── add_yield()        Distribuye rendimiento DeFi      │
│  └── get_*()            Queries read-only                │
└─────────────────────────────────────────────────────────┘
```

## El Algoritmo de Liquidación (Corazón del producto)

El problema de minimizar transferencias en un grupo de deudas es equivalente
al problema de "Simplify Debts" — un algoritmo greedy clásico.

### Ejemplo:
```
Gastos registrados:
  GianMarco pagó Internet: 90 USDC ÷ 3 = 30 USDC c/u
  Alexandra pagó Supermercado: 120 USDC ÷ 3 = 40 USDC c/u
  Pierre pagó Gas: 45 USDC ÷ 3 = 15 USDC c/u

Balances netos:
  GianMarco: pagó 90, debe 30+40+15=85  → neto = +5  (acreedor)
  Alexandra: pagó 120, debe 30+40+15=85 → neto = +35 (acreedor)
  Pierre:    pagó 45,  debe 30+40+15=85 → neto = -40 (deudor)

Plan de liquidación (greedy):
  Pierre → Alexandra: 35 USDC
  Pierre → GianMarco:  5 USDC
  
  Solo 2 transferencias en lugar de las 6 posibles (N*(N-1))
```

### Complejidad:
- **Tiempo**: O(D × C) donde D=deudores, C=acreedores
- **Transferencias**: máximo N-1 (óptimo para N miembros)
- **Costo en Stellar**: ~0.001 XLM por transferencia USDC ≈ $0.0001

## Tokens

- **Producción**: USDC nativo en Stellar (emitido por Circle)
  - Address: `CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75`
- **Decimales**: 7 (10,000,000 = 1 USDC)
- **Testnet**: Crear con `stellar asset deploy`

## Setup Local

```bash
# 1. Instalar Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# 2. Agregar target WASM
rustup target add wasm32-unknown-unknown

# 3. Instalar Stellar CLI
cargo install --locked stellar-cli --features opt

# 4. Compilar
cargo build --target wasm32-unknown-unknown --release

# 5. Correr tests
cargo test

# 6. Deploy a testnet
chmod +x deploy.sh && ./deploy.sh
```

## Tests incluidos

| Test | Qué verifica |
|------|-------------|
| `test_initialize_vault` | Vault creado con 3 miembros |
| `test_deposit_usdc` | Token transfer real al contrato |
| `test_record_expense_and_balances` | División equitativa correcta |
| `test_preview_settlement_minimizes_transfers` | Máximo N-1 transfers |
| `test_full_settlement_flow` | Balances = 0 post-liquidación |
| `test_yield_distribution` | Distribución proporcional al depósito |
| `test_non_member_cannot_record_expense` | Control de acceso |

## Seguridad

- **Re-entrancy guard**: `vault.is_locked` previene llamadas anidadas a `settle()`
- **Auth requerida**: Todas las funciones de escritura usan `.require_auth()`
- **Dust threshold**: Transferencias < 0.01 USDC (100,000 micro) se ignoran
- **Max members**: 10 por vault (evita loops costosos en Soroban)
- **Integer arithmetic**: Sin floating point, todo en micro-USDC (i128)
