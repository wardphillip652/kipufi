"""
main.py
─────────────────────────────────────────────────────────────────────────────
Punto de entrada para el backend de KipuFi.
Puede usarse como CLI o como servidor API.

Uso:
  python main.py export          → Exporta CSV + Excel
  python main.py export --csv    → Solo CSV
  python main.py export --excel  → Solo Excel
  python main.py status          → Muestra estado del vault en consola
  python main.py api             → Inicia servidor FastAPI
  python main.py settle          → Ejecuta liquidación (pide confirmación)
─────────────────────────────────────────────────────────────────────────────
"""

import sys
import os
from dotenv import load_dotenv
from loguru import logger
from rich.console import Console

load_dotenv()
console = Console()

def cmd_status():
    """Muestra el estado completo del vault en consola."""
    from kipufi.stellar_client import KipuFiClient
    from kipufi.exporter import KipuFiData

    client = KipuFiClient()
    data = KipuFiData(client).fetch_all()
    data.print_summary()


def cmd_export(format: str = "both"):
    """Exporta datos del vault a CSV y/o Excel."""
    from kipufi.exporter import export_vault_data
    results = export_vault_data(format=format)

    console.print("\n[bold green]Exportación completada.[/]")
    if "csv" in results:
        for name, path in results["csv"].items():
            console.print(f"  CSV  [{name}]: {path}")
    if "excel" in results:
        console.print(f"  XLSX: {results['excel']}")


def cmd_settle():
    """Ejecuta la liquidación automática (con confirmación)."""
    from kipufi.stellar_client import KipuFiClient

    client = KipuFiClient()

    # Mostrar preview primero
    console.print("\n[bold yellow]⚡ Preview de liquidación:[/]")
    plan = client.preview_settlement()

    if not plan:
        console.print("[green]✅ No hay deudas pendientes. El vault ya está saldado.[/]")
        return

    for s in plan:
        console.print(f"  {s.from_address[:12]}... → {s.to_address[:12]}... [cyan]{s.amount_usdc:.2f} USDC[/]")

    console.print(f"\n[bold]Total: {len(plan)} transferencias[/]")
    confirm = input("\n¿Ejecutar liquidación en Stellar? (escribe 'SI' para confirmar): ")

    if confirm.strip().upper() != "SI":
        console.print("[dim]Liquidación cancelada.[/]")
        return

    tx_hash, settlements = client.settle()
    network = os.getenv("STELLAR_NETWORK", "testnet")
    console.print(f"\n[bold green]✅ Liquidación exitosa![/]")
    console.print(f"  TX Hash: [cyan]{tx_hash}[/]")
    console.print(f"  Explorer: https://stellar.expert/explorer/{network}/tx/{tx_hash}")


def cmd_api():
    """Inicia el servidor FastAPI."""
    import uvicorn
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))

    console.print(f"\n[bold cyan]🚀 KipuFi API iniciando...[/]")
    console.print(f"  URL:  http://localhost:{port}")
    console.print(f"  Docs: http://localhost:{port}/docs")
    console.print(f"  Red:  {os.getenv('STELLAR_NETWORK', 'testnet')}\n")

    uvicorn.run("kipufi.api:app", host=host, port=port, reload=True)


def main():
    commands = {
        "status":  cmd_status,
        "export":  lambda: cmd_export("both"),
        "csv":     lambda: cmd_export("csv"),
        "excel":   lambda: cmd_export("excel"),
        "settle":  cmd_settle,
        "api":     cmd_api,
    }

    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help", "help"):
        console.print("\n[bold cyan]KipuFi Backend — Python + Stellar SDK[/]")
        console.print("\n[bold]Comandos:[/]")
        console.print("  [cyan]status[/]   → Estado del vault en consola")
        console.print("  [cyan]export[/]   → Exporta CSV + Excel")
        console.print("  [cyan]csv[/]      → Solo exportar CSVs")
        console.print("  [cyan]excel[/]    → Solo exportar Excel")
        console.print("  [cyan]settle[/]   → Ejecutar liquidación")
        console.print("  [cyan]api[/]      → Iniciar servidor REST")
        console.print("\n[dim]Configura el contrato en .env antes de usar.[/]\n")
        return

    cmd = args[0]
    if cmd not in commands:
        console.print(f"[red]Comando desconocido: {cmd}[/]")
        console.print(f"Comandos disponibles: {', '.join(commands.keys())}")
        sys.exit(1)

    commands[cmd]()


if __name__ == "__main__":
    main()
