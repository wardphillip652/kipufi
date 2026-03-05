"""
kipufi/exporter.py
─────────────────────────────────────────────────────────────────────────────
Motor de exportación de datos financieros de KipuFi.

Genera:
  1. CSV estándar: columnas separadas por coma (,), etiquetas con punto y coma (;)
  2. Excel .xlsx: multi-hoja con formato financiero, gráficos y resumen ejecutivo
─────────────────────────────────────────────────────────────────────────────
"""

import csv
import io
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import xlsxwriter
from loguru import logger
from rich.console import Console
from rich.table import Table

from kipufi.stellar_client import (
    KipuFiClient,
    VaultInfo,
    Member,
    Expense,
    Settlement,
    USDC_DECIMALS,
)

console = Console()

# ── Configuración de exportación ─────────────────────────────────────────────

CSV_DELIMITER = os.getenv("CSV_DELIMITER", ",")           # Columnas
CSV_INTERNAL_SEP = os.getenv("CSV_INTERNAL_SEPARATOR", ";")  # Etiquetas internas
EXPORT_DIR = Path(os.getenv("EXPORT_DIR", "./exports"))


# ── Data Collector ────────────────────────────────────────────────────────────

class KipuFiData:
    """Agrega todos los datos del vault en memoria para exportación."""

    def __init__(self, client: KipuFiClient):
        self.client = client
        self.vault: Optional[VaultInfo] = None
        self.members: list[Member] = []
        self.expenses: list[Expense] = []
        self.settlements: list[Settlement] = []
        self.fetched_at: datetime = datetime.now()

    def fetch_all(self) -> "KipuFiData":
        """Descarga todo el estado del vault desde Stellar."""
        console.print("\n[bold cyan]📡 Conectando con Stellar...[/]")

        console.print("  [dim]→ Leyendo vault...[/]", end="")
        self.vault = self.client.get_vault()
        console.print(f" [green]✓[/] {self.vault.name}")

        console.print("  [dim]→ Cargando miembros...[/]", end="")
        self.members = self.client.get_all_members()
        console.print(f" [green]✓[/] {len(self.members)} miembros")

        console.print("  [dim]→ Descargando gastos on-chain...[/]", end="")
        self.expenses = self.client.get_all_expenses(self.vault)
        console.print(f" [green]✓[/] {len(self.expenses)} gastos")

        console.print("  [dim]→ Calculando plan de liquidación...[/]", end="")
        self.settlements = self.client.preview_settlement()
        console.print(f" [green]✓[/] {len(self.settlements)} transferencias necesarias")

        return self

    def print_summary(self):
        """Imprime un resumen en consola con tablas ricas."""
        console.print(f"\n[bold]{'─'*60}[/]")
        console.print(f"[bold yellow]🏦 {self.vault.name}[/]")
        console.print(f"[bold]{'─'*60}[/]")
        console.print(f"  Total depositado: [cyan]{self.vault.total_deposited_usdc:>10.2f} USDC[/]")
        console.print(f"  Yield acumulado:  [green]{self.vault.total_yield_usdc:>10.2f} USDC[/]")
        console.print(f"  Miembros:         [white]{self.vault.member_count:>10}[/]")
        console.print(f"  Gastos:           [white]{self.vault.expense_count:>10}[/]")

        # Tabla de balances
        table = Table(title="\nBalances Netos", style="cyan")
        table.add_column("Miembro", style="white")
        table.add_column("Depositado", justify="right")
        table.add_column("Balance Neto", justify="right")
        table.add_column("Total Pagado", justify="right")
        table.add_column("Estado", justify="center")

        for m in self.members:
            estado = "[green]ACREEDOR[/]" if m.net_balance_usdc > 0 else (
                "[red]DEUDOR[/]" if m.net_balance_usdc < 0 else "[dim]OK[/]"
            )
            color = "green" if m.net_balance_usdc >= 0 else "red"
            table.add_row(
                m.address[:12] + "...",
                f"{m.deposited_usdc:.2f}",
                f"[{color}]{m.net_balance_usdc:+.2f}[/]",
                f"{m.total_paid_usdc:.2f}",
                estado,
            )
        console.print(table)

        # Plan de liquidación
        if self.settlements:
            console.print("\n[bold]⚡ Plan de Liquidación:[/]")
            for s in self.settlements:
                console.print(
                    f"  {s.from_address[:10]}... [dim]→[/] {s.to_address[:10]}... "
                    f"[cyan]{s.amount_usdc:.2f} USDC[/]"
                )


# ── Exportador CSV ────────────────────────────────────────────────────────────

class CSVExporter:
    """
    Genera archivos CSV con formato estándar para compatibilidad con Excel.

    Convención de formato KipuFi:
      - Separador de columnas: , (coma)
      - Separador de etiquetas internas: ; (punto y coma)
      - Encoding: UTF-8 con BOM (para Excel en Windows)
      - Decimales: punto (.) como separador decimal
      - Fechas: ISO 8601 (YYYY-MM-DD HH:MM:SS)
    """

    def __init__(self, data: KipuFiData):
        self.data = data
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    def export_all(self) -> dict[str, Path]:
        """Exporta todos los reportes. Retorna dict {nombre: path}."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        vault_slug = self.data.vault.name.replace(" ", "_").lower()
        prefix = f"{vault_slug}_{timestamp}"

        paths = {}

        paths["balances"]    = self._export_balances(prefix)
        paths["expenses"]    = self._export_expenses(prefix)
        paths["settlements"] = self._export_settlements(prefix)
        paths["summary"]     = self._export_summary(prefix)

        console.print(f"\n[bold green]✅ CSV exportados en:[/] {EXPORT_DIR}/")
        for name, path in paths.items():
            console.print(f"  [dim]{name:12}:[/] {path.name}")

        return paths

    def _write_csv(self, filename: str, headers: list[str], rows: list[list]) -> Path:
        """Helper: escribe un CSV con BOM para compatibilidad con Excel."""
        path = EXPORT_DIR / filename

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=CSV_DELIMITER)
            writer.writerow(headers)
            writer.writerows(rows)

        return path

    def _export_balances(self, prefix: str) -> Path:
        """
        Reporte de balances por miembro.

        Columnas: address, alias, deposited_usdc, net_balance_usdc,
                  total_paid_usdc, status, tags
        """
        headers = [
            "address",
            "alias",
            "deposited_usdc",
            "net_balance_usdc",
            "total_paid_usdc",
            "status",
            "tags",
        ]

        rows = []
        for m in self.data.members:
            if m.net_balance_usdc > 0:
                status = "CREDITOR"
                tags = f"creditor;balance_positive;amount_{m.net_balance_usdc:.2f}"
            elif m.net_balance_usdc < 0:
                status = "DEBTOR"
                tags = f"debtor;balance_negative;owes_{abs(m.net_balance_usdc):.2f}"
            else:
                status = "SETTLED"
                tags = "settled;zero_balance"

            rows.append([
                m.address,
                m.address[:8] + "...",   # alias corto
                f"{m.deposited_usdc:.7f}",
                f"{m.net_balance_usdc:.7f}",
                f"{m.total_paid_usdc:.7f}",
                status,
                tags,                    # etiquetas internas con ;
            ])

        return self._write_csv(f"{prefix}_balances.csv", headers, rows)

    def _export_expenses(self, prefix: str) -> Path:
        """
        Reporte detallado de todos los gastos registrados on-chain.

        Columnas: id, description, paid_by, total_amount_usdc,
                  share_per_person_usdc, split_count, date, timestamp, tags
        """
        headers = [
            "expense_id",
            "description",
            "paid_by_address",
            "paid_by_alias",
            "total_amount_usdc",
            "share_per_person_usdc",
            "split_count",
            "date",
            "time",
            "unix_timestamp",
            "tags",
        ]

        rows = []
        for e in self.data.expenses:
            dt = e.datetime
            tags = f"expense_id_{e.id};split_{e.split_count};paid_by_{e.paid_by[:8]}"

            rows.append([
                e.id,
                e.description,
                e.paid_by,
                e.paid_by[:8] + "...",
                f"{e.total_amount_usdc:.7f}",
                f"{e.share_per_person_usdc:.7f}",
                e.split_count,
                dt.strftime("%Y-%m-%d"),
                dt.strftime("%H:%M:%S"),
                e.timestamp,
                tags,
            ])

        return self._write_csv(f"{prefix}_expenses.csv", headers, rows)

    def _export_settlements(self, prefix: str) -> Path:
        """
        Plan de liquidación exportado — transferencias que debe ejecutar Soroban.
        """
        headers = [
            "from_address",
            "from_alias",
            "to_address",
            "to_alias",
            "amount_usdc",
            "amount_raw",
            "status",
            "tags",
        ]

        rows = []
        for i, s in enumerate(self.data.settlements):
            tags = f"settlement_{i+1};from_{s.from_address[:8]};to_{s.to_address[:8]}"
            rows.append([
                s.from_address,
                s.from_address[:8] + "...",
                s.to_address,
                s.to_address[:8] + "...",
                f"{s.amount_usdc:.7f}",
                s.amount_raw,
                "PENDING",
                tags,
            ])

        return self._write_csv(f"{prefix}_settlements.csv", headers, rows)

    def _export_summary(self, prefix: str) -> Path:
        """
        Resumen ejecutivo del vault — una sola fila con KPIs principales.
        """
        vault = self.data.vault
        total_spent = sum(e.total_amount_usdc for e in self.data.expenses)
        avg_expense = total_spent / len(self.data.expenses) if self.data.expenses else 0
        total_to_settle = sum(s.amount_usdc for s in self.data.settlements)

        headers = [
            "vault_name",
            "export_date",
            "network",
            "total_deposited_usdc",
            "total_yield_usdc",
            "member_count",
            "expense_count",
            "total_spent_usdc",
            "avg_expense_usdc",
            "settlements_pending",
            "total_to_settle_usdc",
            "is_locked",
            "contract_id",
            "tags",
        ]

        rows = [[
            vault.name,
            self.data.fetched_at.strftime("%Y-%m-%d %H:%M:%S"),
            os.getenv("STELLAR_NETWORK", "testnet"),
            f"{vault.total_deposited_usdc:.7f}",
            f"{vault.total_yield_usdc:.7f}",
            vault.member_count,
            vault.expense_count,
            f"{total_spent:.7f}",
            f"{avg_expense:.7f}",
            len(self.data.settlements),
            f"{total_to_settle:.7f}",
            vault.is_locked,
            os.getenv("CONTRACT_ID", ""),
            f"kipufi;stellar;usdc;vault_{vault.name.replace(' ', '_').lower()}",
        ]]

        return self._write_csv(f"{prefix}_summary.csv", headers, rows)


# ── Exportador Excel ──────────────────────────────────────────────────────────

class ExcelExporter:
    """
    Genera un archivo Excel .xlsx con múltiples hojas y formato financiero.

    Hojas:
      1. Resumen        — KPIs del vault con formato ejecutivo
      2. Balances       — Tabla de miembros con semáforos de color
      3. Gastos         — Historial completo con filtros
      4. Liquidación    — Plan de pagos pendientes
      5. Análisis       — Gráficos y estadísticas
    """

    # Colores corporativos KipuFi
    DARK_BG     = "#050a0e"
    ACCENT      = "#00d4aa"
    ACCENT2     = "#0096ff"
    DANGER      = "#f43f5e"
    SUCCESS     = "#22c55e"
    SURFACE     = "#0c1419"
    TEXT        = "#e8f4f0"
    TEXT_DIM    = "#7a9aa8"

    def __init__(self, data: KipuFiData):
        self.data = data
        EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    def export(self) -> Path:
        """Genera el archivo Excel completo."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        vault_slug = self.data.vault.name.replace(" ", "_").lower()
        path = EXPORT_DIR / f"{vault_slug}_{timestamp}_report.xlsx"

        workbook = xlsxwriter.Workbook(str(path))
        self._set_workbook_properties(workbook)

        # ── Formatos reutilizables ────────────────────────────────────────────
        fmt = self._create_formats(workbook)

        # ── Generar hojas ─────────────────────────────────────────────────────
        self._sheet_summary(workbook, fmt)
        self._sheet_balances(workbook, fmt)
        self._sheet_expenses(workbook, fmt)
        self._sheet_settlements(workbook, fmt)
        self._sheet_analysis(workbook, fmt)

        workbook.close()

        size_kb = path.stat().st_size // 1024
        console.print(f"\n[bold green]✅ Excel exportado:[/] {path.name} ({size_kb} KB)")
        console.print(f"   5 hojas: Resumen | Balances | Gastos | Liquidación | Análisis")

        return path

    def _set_workbook_properties(self, wb):
        wb.set_properties({
            "title": f"KipuFi - {self.data.vault.name}",
            "author": "KipuFi Analytics Engine",
            "company": "KipuFi · Stellar Network",
            "comments": f"Exportado el {datetime.now().strftime('%Y-%m-%d')}",
        })

    def _create_formats(self, wb) -> dict:
        """Crea todos los formatos del workbook."""
        f = {}

        # Título principal
        f["title"] = wb.add_format({
            "bold": True, "font_size": 18, "font_color": "#00d4aa",
            "bg_color": "#050a0e", "border": 0,
            "font_name": "Calibri",
        })

        # Header de tabla
        f["header"] = wb.add_format({
            "bold": True, "font_color": "#050a0e", "bg_color": "#00d4aa",
            "border": 1, "border_color": "#1a2a35",
            "align": "center", "valign": "vcenter",
            "font_name": "Calibri", "font_size": 10,
        })

        # Celda normal
        f["cell"] = wb.add_format({
            "font_color": "#e8f4f0", "bg_color": "#0c1419",
            "border": 1, "border_color": "#1a2a35",
            "font_name": "Calibri", "font_size": 10,
            "valign": "vcenter",
        })

        # Número USDC
        f["usdc"] = wb.add_format({
            "font_color": "#e8f4f0", "bg_color": "#0c1419",
            "border": 1, "border_color": "#1a2a35",
            "num_format": '#,##0.00" USDC"',
            "align": "right", "font_name": "Calibri Mono",
        })

        # Positivo (acreedor)
        f["positive"] = wb.add_format({
            "font_color": "#22c55e", "bg_color": "#0c1419",
            "border": 1, "border_color": "#1a2a35",
            "num_format": '+#,##0.00" USDC"',
            "align": "right", "bold": True, "font_name": "Calibri Mono",
        })

        # Negativo (deudor)
        f["negative"] = wb.add_format({
            "font_color": "#f43f5e", "bg_color": "#0c1419",
            "border": 1, "border_color": "#1a2a35",
            "num_format": '#,##0.00" USDC"',
            "align": "right", "bold": True, "font_name": "Calibri Mono",
        })

        # KPI grande
        f["kpi_value"] = wb.add_format({
            "bold": True, "font_size": 20, "font_color": "#00d4aa",
            "bg_color": "#0c1419", "border": 1, "border_color": "#1a2a35",
            "align": "center", "valign": "vcenter",
            "num_format": '#,##0.00',
        })

        f["kpi_label"] = wb.add_format({
            "font_size": 9, "font_color": "#7a9aa8", "bg_color": "#050a0e",
            "align": "center", "valign": "vcenter",
            "font_name": "Calibri",
        })

        # Fecha
        f["date"] = wb.add_format({
            "font_color": "#7a9aa8", "bg_color": "#0c1419",
            "border": 1, "border_color": "#1a2a35",
            "num_format": "yyyy-mm-dd", "align": "center",
            "font_name": "Calibri",
        })

        return f

    def _sheet_summary(self, wb, fmt):
        """Hoja 1: Resumen ejecutivo del vault."""
        ws = wb.add_worksheet("📊 Resumen")
        ws.set_tab_color("#00d4aa")
        ws.hide_gridlines(2)
        ws.set_background("#050a0e")

        vault = self.data.vault
        total_spent = sum(e.total_amount_usdc for e in self.data.expenses)

        # Título
        ws.set_row(0, 40)
        ws.merge_range("A1:F1", f"🏦 KipuFi — {vault.name}", fmt["title"])

        ws.merge_range("A2:F2",
            f"Exportado: {self.data.fetched_at.strftime('%d/%m/%Y %H:%M')}  |  "
            f"Red: Stellar {'Testnet' if 'testnet' in os.getenv('STELLAR_NETWORK','testnet') else 'Mainnet'}  |  "
            f"Contrato: {os.getenv('CONTRACT_ID','N/A')[:20]}...",
            wb.add_format({"font_color": "#7a9aa8", "bg_color": "#050a0e", "align": "center"})
        )

        # KPIs (fila 4-5)
        ws.set_row(3, 15)
        ws.set_row(4, 50)
        ws.set_row(5, 20)

        kpis = [
            ("VAULT TOTAL", vault.total_deposited_usdc),
            ("YIELD GENERADO", vault.total_yield_usdc),
            ("TOTAL GASTADO", total_spent),
            ("PENDIENTE LIQUIDAR", sum(s.amount_usdc for s in self.data.settlements)),
        ]

        cols = ["A", "B", "C", "D"]
        for col, (label, value) in zip(cols, kpis):
            ws.merge_range(f"{col}4:{col}4", label, fmt["kpi_label"])
            ws.merge_range(f"{col}5:{col}5", value, fmt["kpi_value"])

        # Tabla de miembros
        ws.write("A7", "MIEMBRO", fmt["header"])
        ws.write("B7", "DEPOSITADO (USDC)", fmt["header"])
        ws.write("C7", "BALANCE NETO", fmt["header"])
        ws.write("D7", "ESTADO", fmt["header"])

        ws.set_column("A:A", 20)
        ws.set_column("B:D", 18)
        ws.set_column("E:F", 14)

        for i, m in enumerate(self.data.members):
            row = 7 + i
            ws.write(row, 0, m.address[:16] + "...", fmt["cell"])
            ws.write(row, 1, m.deposited_usdc, fmt["usdc"])
            bal_fmt = fmt["positive"] if m.net_balance_usdc >= 0 else fmt["negative"]
            ws.write(row, 2, m.net_balance_usdc, bal_fmt)
            status = "✅ ACREEDOR" if m.net_balance_usdc > 0 else ("🔴 DEUDOR" if m.net_balance_usdc < 0 else "✓ SALDADO")
            ws.write(row, 3, status, fmt["cell"])

    def _sheet_balances(self, wb, fmt):
        """Hoja 2: Balances detallados por miembro."""
        ws = wb.add_worksheet("💰 Balances")
        ws.set_tab_color("#0096ff")
        ws.hide_gridlines(2)

        headers = ["Address", "Depositado", "Balance Neto", "Total Pagado", "Estado", "% del Vault"]
        widths   = [35, 18, 18, 18, 14, 14]

        for col, (h, w) in enumerate(zip(headers, widths)):
            ws.write(0, col, h, fmt["header"])
            ws.set_column(col, col, w)

        total_deposited = self.data.vault.total_deposited_usdc or 1  # evitar div/0

        for i, m in enumerate(self.data.members):
            row = i + 1
            pct = (m.deposited_usdc / total_deposited) * 100
            bal_fmt = fmt["positive"] if m.net_balance_usdc >= 0 else fmt["negative"]
            status = "ACREEDOR" if m.net_balance_usdc > 0 else ("DEUDOR" if m.net_balance_usdc < 0 else "SALDADO")

            ws.write(row, 0, m.address, fmt["cell"])
            ws.write(row, 1, m.deposited_usdc, fmt["usdc"])
            ws.write(row, 2, m.net_balance_usdc, bal_fmt)
            ws.write(row, 3, m.total_paid_usdc, fmt["usdc"])
            ws.write(row, 4, status, fmt["cell"])
            ws.write(row, 5, f"{pct:.1f}%", fmt["cell"])

    def _sheet_expenses(self, wb, fmt):
        """Hoja 3: Historial completo de gastos."""
        ws = wb.add_worksheet("🧾 Gastos")
        ws.set_tab_color("#f59e0b")
        ws.hide_gridlines(2)

        headers = ["ID", "Descripción", "Pagado Por", "Monto Total", "Parte c/u", "# Personas", "Fecha"]
        widths   = [6, 28, 20, 16, 16, 12, 14]

        for col, (h, w) in enumerate(zip(headers, widths)):
            ws.write(0, col, h, fmt["header"])
            ws.set_column(col, col, w)

        for i, e in enumerate(self.data.expenses):
            row = i + 1
            ws.write(row, 0, e.id, fmt["cell"])
            ws.write(row, 1, e.description, fmt["cell"])
            ws.write(row, 2, e.paid_by[:16] + "...", fmt["cell"])
            ws.write(row, 3, e.total_amount_usdc, fmt["usdc"])
            ws.write(row, 4, e.share_per_person_usdc, fmt["usdc"])
            ws.write(row, 5, e.split_count, fmt["cell"])
            ws.write(row, 6, e.datetime.strftime("%Y-%m-%d"), fmt["cell"])

        # Fila de totales
        if self.data.expenses:
            total_row = len(self.data.expenses) + 1
            ws.write(total_row, 1, "TOTAL", fmt["header"])
            ws.write(total_row, 3, sum(e.total_amount_usdc for e in self.data.expenses), fmt["usdc"])

    def _sheet_settlements(self, wb, fmt):
        """Hoja 4: Plan de liquidación pendiente."""
        ws = wb.add_worksheet("⚡ Liquidación")
        ws.set_tab_color("#f43f5e")
        ws.hide_gridlines(2)

        ws.merge_range("A1:E1",
            "⚡ Plan de Liquidación Automática — Soroban Smart Contract",
            wb.add_format({"bold": True, "font_size": 13, "font_color": "#00d4aa",
                           "bg_color": "#050a0e", "align": "center"})
        )

        headers = ["De (Deudor)", "→", "Para (Acreedor)", "Monto (USDC)", "Estado"]
        widths   = [35, 3, 35, 18, 12]

        for col, (h, w) in enumerate(zip(headers, widths)):
            ws.write(1, col, h, fmt["header"])
            ws.set_column(col, col, w)

        for i, s in enumerate(self.data.settlements):
            row = i + 2
            ws.write(row, 0, s.from_address, fmt["cell"])
            ws.write(row, 1, "→", fmt["cell"])
            ws.write(row, 2, s.to_address, fmt["cell"])
            ws.write(row, 3, s.amount_usdc, fmt["usdc"])
            ws.write(row, 4, "PENDIENTE", fmt["cell"])

        if not self.data.settlements:
            ws.merge_range("A3:E3", "✅ No hay deudas pendientes — el vault está saldado",
                          wb.add_format({"font_color": "#22c55e", "bg_color": "#0c1419",
                                         "align": "center", "font_size": 12}))

    def _sheet_analysis(self, wb, fmt):
        """Hoja 5: Análisis estadístico con gráfico de torta."""
        ws = wb.add_worksheet("📈 Análisis")
        ws.set_tab_color("#a855f7")
        ws.hide_gridlines(2)

        vault = self.data.vault
        expenses = self.data.expenses

        ws.write("A1", "ESTADÍSTICAS DEL VAULT", fmt["header"])

        stats = [
            ("Total depositado (USDC)", vault.total_deposited_usdc),
            ("Yield acumulado (USDC)", vault.total_yield_usdc),
            ("APY estimado (%)", (vault.total_yield_usdc / vault.total_deposited_usdc * 100) if vault.total_deposited_usdc else 0),
            ("Total gastos registrados", len(expenses)),
            ("Gasto promedio (USDC)", sum(e.total_amount_usdc for e in expenses) / len(expenses) if expenses else 0),
            ("Gasto máximo (USDC)", max((e.total_amount_usdc for e in expenses), default=0)),
            ("Gasto mínimo (USDC)", min((e.total_amount_usdc for e in expenses), default=0)),
            ("Transferencias para liquidar", len(self.data.settlements)),
        ]

        for i, (label, value) in enumerate(stats):
            row = i + 1
            ws.write(row, 0, label, fmt["cell"])
            ws.set_column(0, 0, 32)
            if isinstance(value, float):
                ws.write(row, 1, value, fmt["usdc"])
            else:
                ws.write(row, 1, value, fmt["cell"])
            ws.set_column(1, 1, 18)

        # Gráfico de torta (depositos por miembro)
        chart = wb.add_chart({"type": "pie"})

        # Datos para el gráfico
        ws.write("D1", "Miembro", fmt["header"])
        ws.write("E1", "Depositado", fmt["header"])
        for i, m in enumerate(self.data.members):
            ws.write(i + 1, 3, m.address[:12] + "...", fmt["cell"])
            ws.write(i + 1, 4, m.deposited_usdc, fmt["cell"])

        chart.add_series({
            "name": "Depósitos por Miembro",
            "categories": ["📈 Análisis", 1, 3, len(self.data.members), 3],
            "values":     ["📈 Análisis", 1, 4, len(self.data.members), 4],
        })
        chart.set_title({"name": "Distribución de Depósitos"})
        chart.set_style(10)

        ws.insert_chart("D10", chart, {"x_scale": 1.5, "y_scale": 1.5})


# ── CLI principal ─────────────────────────────────────────────────────────────

def export_vault_data(format: str = "both") -> dict:
    """
    Función principal de exportación. Llama esta función desde main.py.

    Args:
        format: "csv" | "excel" | "both"

    Returns:
        dict con paths de archivos generados
    """
    client = KipuFiClient()
    data = KipuFiData(client).fetch_all()
    data.print_summary()

    results = {}

    if format in ("csv", "both"):
        csv_exporter = CSVExporter(data)
        results["csv"] = csv_exporter.export_all()

    if format in ("excel", "both"):
        excel_exporter = ExcelExporter(data)
        results["excel"] = excel_exporter.export()

    return results
