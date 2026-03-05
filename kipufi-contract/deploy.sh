#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# KipuFi - Deploy Script para Stellar Testnet (Soroban)
# Autor: GianMarco - Build on Stellar Chile Ideatón 2025
# ─────────────────────────────────────────────────────────────────────────────
# PREREQUISITOS:
#   1. Rust: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
#   2. Target WASM: rustup target add wasm32-unknown-unknown
#   3. Stellar CLI: cargo install --locked stellar-cli --features opt
#   4. Cuenta en testnet con fondos (usa friendbot)
# ─────────────────────────────────────────────────────────────────────────────

set -e

NETWORK="testnet"
RPC_URL="https://soroban-testnet.stellar.org"
NETWORK_PASSPHRASE="Test SDF Network ; September 2015"

echo "╔══════════════════════════════════════════╗"
echo "║     KipuFi - Deploy en Stellar Testnet   ║"
echo "╚══════════════════════════════════════════╝"

# ── PASO 1: Compilar ────────────────────────────────────────────────────────
echo ""
echo "📦 [1/5] Compilando contrato Soroban..."
stellar contract build
# Alternativa manual:
# cargo build --target wasm32-unknown-unknown --release

WASM_FILE="target/wasm32-unknown-unknown/release/kipufi_contract.wasm"

if [ ! -f "$WASM_FILE" ]; then
    echo "❌ Error: No se encontró el WASM. Verifica la compilación."
    exit 1
fi

WASM_SIZE=$(du -k "$WASM_FILE" | cut -f1)
echo "   ✅ Compilado: $WASM_FILE ($WASM_SIZE KB)"

# ── PASO 2: Generar cuenta de deploy ────────────────────────────────────────
echo ""
echo "🔑 [2/5] Configurando identity..."

if ! stellar keys show kipufi-deployer &>/dev/null; then
    stellar keys generate kipufi-deployer --network $NETWORK
    echo "   ✅ Identity 'kipufi-deployer' creada"
else
    echo "   ✅ Identity 'kipufi-deployer' ya existe"
fi

DEPLOYER_ADDRESS=$(stellar keys address kipufi-deployer)
echo "   📍 Deployer: $DEPLOYER_ADDRESS"

# ── PASO 3: Fondear con Friendbot ───────────────────────────────────────────
echo ""
echo "💰 [3/5] Fondeando cuenta con Friendbot (testnet)..."
curl -s "https://friendbot.stellar.org?addr=$DEPLOYER_ADDRESS" > /dev/null
echo "   ✅ Cuenta fondeada con XLM de testnet"

# ── PASO 4: Deploy del contrato ─────────────────────────────────────────────
echo ""
echo "🚀 [4/5] Deployando contrato a Stellar Testnet..."

CONTRACT_ID=$(stellar contract deploy \
    --wasm "$WASM_FILE" \
    --source kipufi-deployer \
    --network $NETWORK \
    2>&1 | tail -1)

echo "   ✅ Contrato deployado!"
echo "   📋 CONTRACT_ID: $CONTRACT_ID"

# Guardar el contract ID para uso futuro
echo $CONTRACT_ID > .contract_id
echo "   💾 ID guardado en .contract_id"

# ── PASO 5: Inicializar el vault ─────────────────────────────────────────────
echo ""
echo "⚙️  [5/5] Inicializando el KipuFi Vault..."

# USDC en testnet de Stellar (Circle USDC)
USDC_TESTNET="CCW67TSZV3SSS2HXMBQ5JFGCKJNXKZM7UQUWUZPUTHXSTZLEO7SJMI75"

stellar contract invoke \
    --id $CONTRACT_ID \
    --source kipufi-deployer \
    --network $NETWORK \
    -- initialize \
    --admin $DEPLOYER_ADDRESS \
    --token $USDC_TESTNET \
    --vault_name "KipuFi Demo Vault"

echo "   ✅ Vault inicializado con USDC en Testnet"

# ── RESUMEN ──────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                    ✅ DEPLOY EXITOSO                         ║"
echo "╠══════════════════════════════════════════════════════════════╣"
echo "║  Red:          Stellar Testnet (Soroban)                     ║"
echo "║  Contract ID:  $CONTRACT_ID  ║"
echo "║  Admin:        $DEPLOYER_ADDRESS  ║"
echo "║  Token:        USDC on Stellar Testnet                       ║"
echo "╠══════════════════════════════════════════════════════════════╣"
echo "║  COMANDOS ÚTILES POST-DEPLOY:                                ║"
echo "║  Ver vault:   stellar contract invoke --id $CONTRACT_ID ...  ║"
echo "║  Explorer:    https://stellar.expert/explorer/testnet/       ║"
echo "╚══════════════════════════════════════════════════════════════╝"

# ── COMANDOS DE INTERACCIÓN ──────────────────────────────────────────────────
echo ""
echo "📋 Ejemplos de interacción:"
echo ""
echo "# Agregar miembro:"
echo "stellar contract invoke --id $CONTRACT_ID --source kipufi-deployer --network testnet \\"
echo "  -- add_member --admin $DEPLOYER_ADDRESS --new_member <WALLET_ADDRESS>"
echo ""
echo "# Registrar gasto (50 USDC = 500000000 micro-USDC):"
echo "stellar contract invoke --id $CONTRACT_ID --source kipufi-deployer --network testnet \\"
echo "  -- record_expense --paid_by $DEPLOYER_ADDRESS --amount 500000000 --description 'Internet'"
echo ""
echo "# Ver preview de liquidación:"
echo "stellar contract invoke --id $CONTRACT_ID --source kipufi-deployer --network testnet \\"
echo "  -- preview_settlement"
echo ""
echo "# Ejecutar liquidación:"
echo "stellar contract invoke --id $CONTRACT_ID --source kipufi-deployer --network testnet \\"
echo "  -- settle --caller $DEPLOYER_ADDRESS"
