# KipuFi 
**Shared Expense Vaults on Stellar** — Bóvedas compartidas con liquidación automática vía Smart Contract Soroban y yield DeFi.


## ¿Qué es KipuFi?

KipuFi resuelve el problema de los gastos compartidos entre grupos (departamentos, viajes, amigos) con una propuesta única:

- **Depósito en bóveda USDC on-chain** — el dinero del grupo vive en un Smart Contract de Soroban
- **Liquidación automática** — algoritmo greedy que minimiza el número de transferencias necesarias
- **Yield DeFi** — el USDC depositado genera interés mientras espera la liquidación
- **100% on-chain** — todos los gastos y balances viven en Stellar Testnet, verificables públicamente

**vs Splitwise:** KipuFi no solo lleva la cuenta — ejecuta los pagos automáticamente y hace que el dinero trabaje.

---

## Tech Stack

```
Usuario (Freighter) → Next.js/React → Python FastAPI → Soroban Smart Contract → Stellar
                                           ↓
                                     CSV / Excel Export
```

| Capa | Tecnología |
|---|---|
| Smart Contract | Rust + Soroban SDK v20 |
| Backend | Python 3.12 + stellar-sdk + FastAPI |
| Frontend | Next.js 16 + React + Tailwind |
| Blockchain | Stellar Testnet |
| Token | USDC on Stellar |

---

## Contrato Deployado

- **Network:** Stellar Testnet
- **Contract ID:** `CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG`
- **Explorer:** https://stellar.expert/explorer/testnet/contract/CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG

---

## Estructura del Proyecto

```
kipufi/
├── kipufi-contract/          # Smart Contract Rust/Soroban
│   ├── Cargo.toml
│   └── src/lib.rs
├── kipufi-backend/           # Backend Python + FastAPI
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example          # ← copiar como .env
│   └── kipufi/
│       ├── stellar_client.py
│       ├── exporter.py
│       └── api.py
└── kipufi-frontend/          # Frontend Next.js
    ├── package.json
    └── app/
        └── page.jsx
```

---

## Instalación y Setup

### Requisitos Previos

- [Node.js 18+](https://nodejs.org/)
- [Python 3.10+](https://www.python.org/)
- [Rust](https://rustup.rs/) (para compilar el contrato)
- [Stellar CLI](https://github.com/stellar/stellar-cli) v25+

### 1. Instalar Stellar CLI

```bash
cargo install --locked stellar-cli
```

### 2. Backend Python

```bash
cd kipufi-backend

# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tu CONTRACT_ID y ADMIN_SECRET_KEY
```

### 3. Frontend Next.js

```bash
cd kipufi-frontend
npm install
```

---

## Configuración del `.env`

Copia `.env.example` como `.env` en la carpeta `kipufi-backend/` y completa:

```env
STELLAR_NETWORK=testnet
SOROBAN_RPC_URL=https://soroban-testnet.stellar.org
HORIZON_URL=https://horizon-testnet.stellar.org
NETWORK_PASSPHRASE=Test SDF Network ; September 2015

CONTRACT_ID=CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG

USDC_CONTRACT=CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75

ADMIN_SECRET_KEY=TU_SECRET_KEY_AQUI      # empieza con S...
ADMIN_PUBLIC_KEY=TU_PUBLIC_KEY_AQUI      # empieza con G...

API_HOST=0.0.0.0
API_PORT=8000
API_CORS_ORIGINS=http://localhost:3000

EXPORT_DIR=./exports
CSV_DELIMITER=,
CSV_INTERNAL_SEPARATOR=;
```

## Correr la Demo

Necesitas **2 terminales** abiertas simultáneamente:

### Terminal 1 — Backend API

```bash
cd kipufi-backend
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
python main.py api
```

Disponible en: `http://localhost:8000`
Documentación: `http://localhost:8000/docs`

### Terminal 2 — Frontend

```bash
cd kipufi-frontend
npm run dev
```

Disponible en: `http://localhost:3000`

---

## Comandos Útiles del Backend

```bash
# Ver estado del vault on-chain
python main.py status

# Exportar CSV + Excel
python main.py export

# Solo CSV
python main.py csv

# Solo Excel
python main.py excel
```

---

## Compilar y Deployar el Contrato (opcional)

Si quieres deployar tu propio contrato:

```bash
cd kipufi-contract

# Agregar target WASM
rustup target add wasm32-unknown-unknown

# Compilar
cargo build --target wasm32-unknown-unknown --release

# Crear wallet de deploy
stellar keys generate mi-deployer --network testnet

# Fondear con XLM de testnet
stellar keys fund mi-deployer --network testnet

# Deploy
stellar contract deploy \
  --wasm target/wasm32-unknown-unknown/release/kipufi_contract.wasm \
  --source mi-deployer \
  --network testnet

# Inicializar el vault
stellar contract invoke \
  --id <CONTRACT_ID> \
  --source mi-deployer \
  --network testnet \
  --network-passphrase "Test SDF Network ; September 2015" \
  -- initialize \
  --admin <TU_PUBLIC_KEY> \
  --token CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75 \
  --vault_name "Mi Vault"
```

---

## API Endpoints

| Método | Endpoint | Descripción |
|---|---|---|
| GET | `/vault` | Estado del vault on-chain |
| GET | `/members` | Lista de miembros con balances |
| GET | `/expenses` | Gastos registrados |
| GET | `/settlements` | Plan de liquidación |
| GET | `/health` | Estado de la API |
| GET | `/export/csv` | Descargar ZIP con CSVs |
| GET | `/export/excel` | Descargar Excel |

---

## Funciones del Smart Contract

| Función | Descripción |
|---|---|
| `initialize(admin, token, vault_name)` | Inicializar el vault |
| `add_member(admin, new_member)` | Agregar miembro |
| `deposit(depositor, amount)` | Depositar USDC |
| `record_expense(paid_by, amount, description)` | Registrar gasto |
| `settle(caller)` | Ejecutar liquidación automática |
| `preview_settlement()` | Ver plan sin ejecutar |
| `add_yield(caller, yield_amount)` | Distribuir yield |
| `get_vault()` | Leer estado del vault |
| `get_all_members()` | Leer todos los miembros |
| `get_all_expenses()` | Leer todos los gastos |

---

## Algoritmo de Liquidación

KipuFi implementa un algoritmo **greedy de minimización de transferencias**:

- **Complejidad:** O(D×C) donde D = deudores, C = acreedores
- **Resultado:** Máximo N-1 transferencias para N miembros
- **Threshold:** Transferencias menores a 0.01 USDC se ignoran (dust)

**Ejemplo con 3 miembros:**
```
GianMarco pagó: 85 USDC (Internet)
Pierre pagó:   120 USDC (Supermercado)  
Alexandra pagó: 45 USDC (Gas)
Total:         250 USDC → c/u: 83.33 USDC

Resultado del algoritmo:
  Alexandra → GianMarco:  1.67 USDC
  Alexandra → Pierre:    36.67 USDC
  (solo 2 transferencias en lugar de 6 posibles)
```

---

## Equipo

Desarrollado por **GianMarco**

---
