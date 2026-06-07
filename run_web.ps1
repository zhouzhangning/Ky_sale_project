$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
python -m industrial_sales_agent.web
