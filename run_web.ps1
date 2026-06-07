$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$port = if ($env:INDUSTRIAL_SALES_AGENT_PORT) { [int]$env:INDUSTRIAL_SALES_AGENT_PORT } else { 8765 }
python -m industrial_sales_agent.web --port $port
