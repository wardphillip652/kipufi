"""
kipufi/stellar_client.py
Cliente Stellar/Soroban para KipuFi.
Usa stellar CLI para todas las interacciones con la blockchain.
"""

import os
import subprocess
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from loguru import logger
from stellar_sdk import Keypair, Network, SorobanServer, TransactionBuilder
from dotenv import load_dotenv

load_dotenv()

USDC_DECIMALS = 10_000_000


# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class VaultInfo:
    name: str
    admin: str
    token: str
    total_deposited_raw: int
    total_yield_raw: int
    member_count: int
    expense_count: int
    is_locked: bool

    @property
    def total_deposited_usdc(self) -> float:
        return self.total_deposited_raw / USDC_DECIMALS

    @property
    def total_yield_usdc(self) -> float:
        return self.total_yield_raw / USDC_DECIMALS


@dataclass
class Member:
    address: str
    deposited_raw: int
    net_balance_raw: int
    total_paid_raw: int

    @property
    def deposited_usdc(self) -> float:
        return self.deposited_raw / USDC_DECIMALS

    @property
    def net_balance_usdc(self) -> float:
        return self.net_balance_raw / USDC_DECIMALS

    @property
    def total_paid_usdc(self) -> float:
        return self.total_paid_raw / USDC_DECIMALS


@dataclass
class Expense:
    id: int
    description: str
    paid_by: str
    total_amount_raw: int
    timestamp: int
    split_count: int

    @property
    def total_amount_usdc(self) -> float:
        return self.total_amount_raw / USDC_DECIMALS

    @property
    def share_per_person_usdc(self) -> float:
        if self.split_count == 0:
            return 0.0
        return self.total_amount_usdc / self.split_count

    @property
    def datetime(self) -> datetime:
        return datetime.fromtimestamp(self.timestamp)


@dataclass
class Settlement:
    from_address: str
    to_address: str
    amount_raw: int

    @property
    def amount_usdc(self) -> float:
        return self.amount_raw / USDC_DECIMALS


@dataclass
class HorizonTransaction:
    hash: str
    created_at: str
    ledger: int
    fee_charged: int
    successful: bool
    memo: Optional[str] = None


# ── Cliente Principal ─────────────────────────────────────────────────────────

class KipuFiClient:
    def __init__(
        self,
        contract_id: Optional[str] = None,
        rpc_url: Optional[str] = None,
        network_passphrase: Optional[str] = None,
        secret_key: Optional[str] = None,
    ):
        self.contract_id = contract_id or os.getenv("CONTRACT_ID")
        self.rpc_url = rpc_url or os.getenv("SOROBAN_RPC_URL", "https://soroban-testnet.stellar.org")
        self.network_passphrase = network_passphrase or os.getenv(
            "NETWORK_PASSPHRASE", Network.TESTNET_NETWORK_PASSPHRASE
        )
        self.network = os.getenv("STELLAR_NETWORK", "testnet")
        self.horizon_url = os.getenv("HORIZON_URL", "https://horizon-testnet.stellar.org")

        secret = secret_key or os.getenv("ADMIN_SECRET_KEY")
        self.keypair = Keypair.from_secret(secret) if secret else None
        self.server = SorobanServer(self.rpc_url)

        logger.info(f"KipuFiClient inicializado | Red: {self.rpc_url}")
        logger.info(f"Contrato: {self.contract_id}")

    # ── CLI helper ────────────────────────────────────────────────────────────

    def _cli_invoke(self, function_name: str, extra_args: list = None) -> any:
        """Invoca el contrato via stellar CLI y retorna JSON parseado."""
        if extra_args is None:
            extra_args = []

        cmd = [
            "stellar", "contract", "invoke",
            "--id", self.contract_id,
            "--source", "kipufi-deployer",
            "--network", self.network,
            "--network-passphrase", self.network_passphrase,
            "--", function_name,
        ] + extra_args

        logger.debug(f"CLI: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        output = result.stdout.strip()
        logger.debug(f"{function_name} output: {output}")

        if result.returncode != 0 and not output:
            raise RuntimeError(f"CLI error en {function_name}: {result.stderr}")

        # Filtrar lineas informativas del CLI (emoji, info)
        lines = output.splitlines()
        json_lines = [l for l in lines if l.strip() and l.strip()[0] in ('{', '[', '"', '0','1','2','3','4','5','6','7','8','9','t','f','n')]
        clean = json_lines[-1] if json_lines else output

        if not clean:
            return None

        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            logger.warning(f"No se pudo parsear JSON: {clean}")
            return clean

    # ── LECTURA ───────────────────────────────────────────────────────────────

    def get_vault(self) -> VaultInfo:
        logger.debug("Consultando estado del vault...")
        data = self._cli_invoke("get_vault")
        return VaultInfo(
            name=data.get("name", ""),
            admin=data.get("admin", ""),
            token=data.get("token", ""),
            total_deposited_raw=int(data.get("total_deposited", 0)),
            total_yield_raw=int(data.get("total_yield", 0)),
            member_count=int(data.get("member_count", 0)),
            expense_count=int(data.get("expense_count", 0)),
            is_locked=bool(data.get("is_locked", False)),
        )

    def get_member(self, address: str) -> Member:
        data = self._cli_invoke("get_member", ["--address", address])
        return Member(
            address=data.get("address", address),
            deposited_raw=int(data.get("deposited", 0)),
            net_balance_raw=int(data.get("net_balance", 0)),
            total_paid_raw=int(data.get("total_paid", 0)),
        )

    def get_all_members(self) -> list:
        logger.debug("Obteniendo todos los miembros...")
        data = self._cli_invoke("get_all_members")
        members = []
        if isinstance(data, list):
            for item in data:
                members.append(Member(
                    address=item.get("address", ""),
                    deposited_raw=int(item.get("deposited", 0)),
                    net_balance_raw=int(item.get("net_balance", 0)),
                    total_paid_raw=int(item.get("total_paid", 0)),
                ))
        logger.info(f"  -> {len(members)} miembros encontrados")
        return members

    def get_expense(self, expense_id: int) -> Expense:
        data = self._cli_invoke("get_expense", ["--expense_id", str(expense_id)])
        return Expense(
            id=int(data.get("id", expense_id)),
            description=data.get("description", ""),
            paid_by=data.get("paid_by", ""),
            total_amount_raw=int(data.get("total_amount", 0)),
            timestamp=int(data.get("timestamp", 0)),
            split_count=int(data.get("split_count", 0)),
        )

    def get_all_expenses(self, vault: Optional[VaultInfo] = None) -> list:
        if vault is None:
            vault = self.get_vault()
        logger.info(f"Descargando {vault.expense_count} gastos del contrato...")
        expenses = []
        for i in range(vault.expense_count):
            try:
                expense = self.get_expense(i)
                expenses.append(expense)
            except Exception as e:
                logger.warning(f"  No se pudo leer expense #{i}: {e}")
        logger.info(f"  -> {len(expenses)} gastos cargados")
        return expenses

    def preview_settlement(self) -> list:
        logger.debug("Calculando preview de liquidacion...")
        data = self._cli_invoke("preview_settlement")
        settlements = []
        if isinstance(data, list):
            for item in data:
                settlements.append(Settlement(
                    from_address=item.get("from", ""),
                    to_address=item.get("to", ""),
                    amount_raw=int(item.get("amount", 0)),
                ))
        return settlements

    # ── ESCRITURA ─────────────────────────────────────────────────────────────

    def record_expense(self, amount_usdc: float, description: str) -> str:
        if not self.keypair:
            raise ValueError("Se requiere ADMIN_SECRET_KEY")
        amount_raw = int(amount_usdc * USDC_DECIMALS)
        logger.info(f"Registrando gasto: {description} | {amount_usdc} USDC")
        result = self._cli_invoke("record_expense", [
            "--paid_by", self.keypair.public_key,
            "--amount", str(amount_raw),
            "--description", description,
        ])
        return str(result)

    def settle(self):
        if not self.keypair:
            raise ValueError("Se requiere ADMIN_SECRET_KEY")
        logger.info("Iniciando liquidacion automatica en Soroban...")
        plan = self.preview_settlement()
        result = self._cli_invoke("settle", ["--caller", self.keypair.public_key])
        logger.success(f"Liquidacion completada")
        return str(result), plan

    def get_account_transactions(self, address: str, limit: int = 50) -> list:
        import httpx
        url = f"{self.horizon_url}/accounts/{address}/transactions"
        try:
            response = httpx.get(url, params={"limit": limit, "order": "desc"}, timeout=10)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            logger.error(f"Error consultando Horizon: {e}")
            return []
        transactions = []
        for record in data.get("_embedded", {}).get("records", []):
            transactions.append(HorizonTransaction(
                hash=record["hash"],
                created_at=record["created_at"],
                ledger=record["ledger"],
                fee_charged=int(record.get("fee_charged", 0)),
                successful=record.get("successful", False),
                memo=record.get("memo"),
            ))
        return transactions