"""
kipufi/api.py
─────────────────────────────────────────────────────────────────────────────
API REST con FastAPI — conecta el backend Python con el frontend React.

Endpoints:
  GET  /vault              → Estado del vault
  GET  /members            → Todos los miembros y balances
  GET  /expenses           → Historial de gastos
  GET  /settlements        → Plan de liquidación (preview)
  POST /expenses           → Registrar nuevo gasto
  POST /settle             → Ejecutar liquidación on-chain
  GET  /export/csv         → Descarga ZIP con CSVs
  GET  /export/excel       → Descarga Excel .xlsx
  GET  /health             → Health check
─────────────────────────────────────────────────────────────────────────────
"""

import os
import io
import zipfile
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from loguru import logger

from kipufi.stellar_client import KipuFiClient, USDC_DECIMALS
from kipufi.exporter import KipuFiData, CSVExporter, ExcelExporter

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="KipuFi API",
    description="Backend Python para KipuFi — Shared Expense Vaults on Stellar",
    version="0.1.0",
    docs_url="/docs",
)

# CORS para React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("API_CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Singleton del cliente Stellar ─────────────────────────────────────────────

_client: Optional[KipuFiClient] = None

def get_client() -> KipuFiClient:
    global _client
    if _client is None:
        _client = KipuFiClient()
    return _client

# ── Schemas Pydantic ──────────────────────────────────────────────────────────

class VaultResponse(BaseModel):
    name: str
    admin: str
    total_deposited_usdc: float
    total_yield_usdc: float
    member_count: int
    expense_count: int
    is_locked: bool

class MemberResponse(BaseModel):
    address: str
    deposited_usdc: float
    net_balance_usdc: float
    total_paid_usdc: float
    status: str             # CREDITOR | DEBTOR | SETTLED

class ExpenseResponse(BaseModel):
    id: int
    description: str
    paid_by: str
    total_amount_usdc: float
    share_per_person_usdc: float
    split_count: int
    date: str

class SettlementResponse(BaseModel):
    from_address: str
    to_address: str
    amount_usdc: float

class RecordExpenseRequest(BaseModel):
    description: str
    amount_usdc: float          # Ej: 85.50
    paid_by_secret: Optional[str] = None  # Si no se provee, usa el del .env

class SettleRequest(BaseModel):
    confirm: bool = False

class TxResponse(BaseModel):
    tx_hash: str
    message: str
    network: str
    explorer_url: str

# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "KipuFi Backend",
        "network": os.getenv("STELLAR_NETWORK", "testnet"),
        "contract": os.getenv("CONTRACT_ID", "not_configured"),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/vault", response_model=VaultResponse)
def get_vault():
    """Estado general del vault."""
    try:
        vault = get_client().get_vault()
        return VaultResponse(
            name=vault.name,
            admin=vault.admin,
            total_deposited_usdc=vault.total_deposited_usdc,
            total_yield_usdc=vault.total_yield_usdc,
            member_count=vault.member_count,
            expense_count=vault.expense_count,
            is_locked=vault.is_locked,
        )
    except Exception as e:
        logger.error(f"Error obteniendo vault: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/members", response_model=list[MemberResponse])
def get_members():
    """Todos los miembros con sus balances netos."""
    try:
        members = get_client().get_all_members()
        result = []
        for m in members:
            status = (
                "CREDITOR" if m.net_balance_usdc > 0 else
                "DEBTOR"   if m.net_balance_usdc < 0 else
                "SETTLED"
            )
            result.append(MemberResponse(
                address=m.address,
                deposited_usdc=m.deposited_usdc,
                net_balance_usdc=m.net_balance_usdc,
                total_paid_usdc=m.total_paid_usdc,
                status=status,
            ))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/expenses", response_model=list[ExpenseResponse])
def get_expenses():
    """Historial completo de gastos del vault."""
    try:
        client = get_client()
        vault = client.get_vault()
        expenses = client.get_all_expenses(vault)

        return [
            ExpenseResponse(
                id=e.id,
                description=e.description,
                paid_by=e.paid_by,
                total_amount_usdc=e.total_amount_usdc,
                share_per_person_usdc=e.share_per_person_usdc,
                split_count=e.split_count,
                date=e.datetime.strftime("%Y-%m-%d"),
            )
            for e in expenses
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/settlements", response_model=list[SettlementResponse])
def get_settlements():
    """Preview del plan de liquidación (sin ejecutar)."""
    try:
        settlements = get_client().preview_settlement()
        return [
            SettlementResponse(
                from_address=s.from_address,
                to_address=s.to_address,
                amount_usdc=s.amount_usdc,
            )
            for s in settlements
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/expenses", response_model=TxResponse)
def record_expense(body: RecordExpenseRequest):
    """
    Registra un nuevo gasto en el contrato.
    Firma la transacción con la clave del admin.
    """
    if body.amount_usdc <= 0:
        raise HTTPException(status_code=400, detail="El monto debe ser mayor a 0")

    try:
        tx_hash = get_client().record_expense(
            amount_usdc=body.amount_usdc,
            description=body.description,
        )
        network = os.getenv("STELLAR_NETWORK", "testnet")
        return TxResponse(
            tx_hash=tx_hash,
            message=f"Gasto '{body.description}' registrado correctamente",
            network=network,
            explorer_url=f"https://stellar.expert/explorer/{network}/tx/{tx_hash}",
        )
    except Exception as e:
        logger.error(f"Error registrando gasto: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/settle", response_model=TxResponse)
def execute_settlement(body: SettleRequest):
    """
    Ejecuta la liquidación automática en el Smart Contract de Soroban.
    Requiere confirm=true para prevenir ejecuciones accidentales.
    """
    if not body.confirm:
        raise HTTPException(
            status_code=400,
            detail="Debes enviar confirm=true para ejecutar la liquidación"
        )

    try:
        tx_hash, settlements = get_client().settle()
        network = os.getenv("STELLAR_NETWORK", "testnet")
        return TxResponse(
            tx_hash=tx_hash,
            message=f"Liquidación ejecutada: {len(settlements)} transferencias procesadas",
            network=network,
            explorer_url=f"https://stellar.expert/explorer/{network}/tx/{tx_hash}",
        )
    except Exception as e:
        logger.error(f"Error en settlement: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/csv")
def export_csv():
    """Descarga un archivo ZIP con todos los CSVs del vault."""
    try:
        client = get_client()
        data = KipuFiData(client).fetch_all()
        exporter = CSVExporter(data)
        paths = exporter.export_all()

        # Empacar todos los CSVs en un ZIP en memoria
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, path in paths.items():
                zf.write(path, arcname=path.name)
        zip_buffer.seek(0)

        vault_slug = data.vault.name.replace(" ", "_").lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"kipufi_{vault_slug}_{timestamp}.zip"

        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/export/excel")
def export_excel():
    """Descarga el reporte Excel completo (.xlsx)."""
    try:
        client = get_client()
        data = KipuFiData(client).fetch_all()
        exporter = ExcelExporter(data)
        path = exporter.export()

        vault_slug = data.vault.name.replace(" ", "_").lower()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"kipufi_{vault_slug}_{timestamp}.xlsx"

        return FileResponse(
            path=str(path),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=filename,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
