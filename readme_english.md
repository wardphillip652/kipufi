# KipuFi
**Shared Expense Vaults on Stellar** — Shared vaults with automatic settlement via Soroban Smart Contract and DeFi yield.


## What is KipuFi?

KipuFi solves the problem of shared expenses among groups (departments, trips, friends) with a unique proposal:

- **On-chain USDC vault deposit** — the group's money lives in a Soroban Smart Contract
- **Automatic settlement** — greedy algorithm that minimizes the number of transfers required
- **DeFi yield** — deposited USDC generates interest while awaiting settlement
- **100% on-chain** — all expenses and balances live on Stellar Testnet, publicly verifiable

**vs Splitwise:** KipuFi doesn't just keep track — it executes payments automatically and makes your money work for you.

---

## Tech Stack

```
User (Freighter) → Next.js/React → Python FastAPI → Soroban Smart Contract → Stellar
↓
CSV / Excel Export
```

| Layer | Technology |
|---|---|
| Smart Contract | Rust + Soroban SDK v20 |
| Backend | Python 3.12 + stellar-sdk + FastAPI |
| Frontend | Next.js 16 + React + Tailwind |
| Blockchain | Stellar Testnet |
| Token | USDC on Stellar |

---

## Deployed Contract

- **Network:** Stellar Testnet
- **Contract ID:** `CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG`
- **Explorer:** https://stellar.expert/explorer/testnet/contract/CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG

---


## Project Structure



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


## Installation and Setup

### Prerequisites

- [Node.js 18+](https://nodejs.org/)
- [Python 3.10+](https://www.python.org/)
- [Rust](https://rustup.rs/) (to compile the contract)
- [Stellar CLI](https://github.com/stellar/stellar-cli) v25+

### 1. Install Stellar CLI

```bash
cargo install --locked stellar-cli
```

### 2. Python backend

```bash
cd kipufi-backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your CONTRACT_ID and ADMIN_SECRET_KEY
```

### 3. Next.js frontend

```bash
cd kipufi-frontend
npm install
```

---

## Configuring `.env`

Copy `.env.example` as `.env` in the `kipufi-backend/` folder and complete:

```env
STELLAR_NETWORK=testnet
SOROBAN_RPC_URL=https://soroban-testnet.stellar.org
HORIZON_URL=https://horizon-testnet.stellar.org
NETWORK_PASSPHRASE=Test SDF Network ; September 2015

CONTRACT_ID=CCFXDARN36ROTG6XVGOZJRGGVXWBEJXTTBTE6UURQYCLA6ME52ENS7EG

USDC_CONTRACT=CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75

ADMIN_SECRET_KEY=YOUR_SECRET_KEY_HERE      # starts with S...
ADMIN_PUBLIC_KEY=YOUR_PUBLIC_KEY_HERE      # starts with G...

API_HOST=0.0.0.0
API_PORT=8000
API_CORS_ORIGINS=http://localhost:3000

EXPORT_DIR=./exports
CSV_DELIMITER=,
CSV_INTERNAL_SEPARATOR=;
```


## Running the Demo

You need **2 terminals** open simultaneously:

### Terminal 1 — Backend API

```bash
cd kipufi-backend
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux/Mac
python main.py api
```

Available at: `http://localhost:8000`
Documentation: `http://localhost:8000/docs`

### Terminal 2 — Frontend

```bash
cd kipufi-frontend
npm run dev
```

Available at: `http://localhost:3000`

---

## Useful Backend Commands

```bash
# View on-chain vault status
python main.py status

# Export CSV + Excel
python main.py export

# CSV only
python main.py csv

# Excel only
python main.py excel
```

---

## Compile and Deploy the Contract (optional)

If you want to deploy your own contract:

```bash
cd kipufi-contract

# Add WASM target
rustup target add wasm32-unknown-unknown

# Compile
cargo build --target wasm32-unknown-unknown --release

# Create deploy wallet
stellar keys generate my-deployer --network testnet

# Fund with testnet XLM
stellar keys fund my-deployer --network testnet

# Deploy
stellar contract deploy \
  --wasm target/wasm32-unknown-unknown/release/kipufi_contract.wasm \
  --source my-deployer \
  --network testnet

# Initialize the vault
stellar contract invoke \
  --id <CONTRACT_ID> \
  --source mi-deployer \
  --network testnet \
  --network-passphrase “Test SDF Network ; September 2015” \
  -- initialize \
  --admin <YOUR_PUBLIC_KEY> \
  --token CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75 \
  --vault_name “My Vault”
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/vault` | On-chain vault status |
| GET | `/members` | List of members with balances |
| GET | `/expenses` | Recorded expenses |
| GET | `/settlements` | Settlement plan |
| GET | `/health` | API status |
| GET | `/export/csv` | Download ZIP with CSVs |
| GET | `/export/excel` | Download Excel |

---



## Smart Contract Functions

| Function | Description |
|---|---|
| `initialize(admin, token, vault_name)` | Initialize the vault |
| `add_member(admin, new_member)` | Add member |
| `deposit(depositor, amount)` | Deposit USDC |
| `record_expense(paid_by, amount, description)` | Record expense |
| `settle(caller)` | Execute automatic settlement |
| `preview_settlement()` | View unexecuted plan |
| `add_yield(caller, yield_amount)` | Distribute yield |
| `get_vault()` | Read vault status |
| `get_all_members()` | Read all members |
| `get_all_expenses()` | Read all expenses |

---

## Settlement Algorithm

KipuFi implements a **greedy transfer minimization** algorithm:

- **Complexity:** O(D×C) where D = debtors, C = creditors
- **Result:** Maximum N-1 transfers for N members
- **Threshold:** Transfers less than 0.01 USDC are ignored (dust)

**Example with 3 members:**
```
GianMarco paid: 85 USDC (Internet)
Pierre paid:   120 USDC (Supermarket)  
Alexandra paid: 45 USDC (Gas)
Total:         250 USDC → each: 83.33 USDC

Algorithm result:
  Alexandra → GianMarco:  1.67 USDC
  Alexandra → Pierre:    36.67 USDC
  (only 2 transfers instead of 6 possible)
```

---

## Team

Developed by **GianMarco**

---
