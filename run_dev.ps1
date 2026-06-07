$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
uvicorn industrial_sales_agent.app:app --reload

