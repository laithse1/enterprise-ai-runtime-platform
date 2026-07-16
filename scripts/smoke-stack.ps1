$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

function Wait-ForHttp {
    param(
        [string]$Name,
        [string]$Uri,
        [int]$Attempts = 30
    )

    for ($i = 1; $i -le $Attempts; $i++) {
        try {
            $response = Invoke-RestMethod -Uri $Uri -TimeoutSec 3
            Write-Host "$Name ready: $Uri"
            return $response
        }
        catch {
            Start-Sleep -Seconds 2
        }
    }

    throw "$Name did not become ready at $Uri"
}

Wait-ForHttp -Name "AI Gateway" -Uri "http://localhost:8000/health" | Out-Null
Wait-ForHttp -Name "RAG Runtime" -Uri "http://localhost:8010/health" | Out-Null

$chatBody = @{
    tenant_id = "tenant-a"
    user_id = "smoke-user"
    model = "mock-chat"
    messages = @(
        @{
            role = "user"
            content = "Say the stack is healthy."
        }
    )
    temperature = 0.2
    max_tokens = 80
    metadata = @{
        workflow = "docker-stack-smoke"
    }
} | ConvertTo-Json -Depth 8

$chat = Invoke-RestMethod `
    -Method Post `
    -Uri "http://localhost:8000/v1/chat/completions" `
    -Headers @{ "X-API-Key" = "tenant-a-key" } `
    -ContentType "application/json" `
    -Body $chatBody

Write-Host "Gateway chat provider: $($chat.provider)"

$page = Invoke-WebRequest "http://localhost:5173" -UseBasicParsing -TimeoutSec 5
Write-Host "Web Console status: $($page.StatusCode)"
Write-Host "Docker stack smoke test passed."
