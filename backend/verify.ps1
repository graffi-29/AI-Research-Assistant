$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8000/api"


Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " AI RESEARCH ASSISTANT SYSTEM TEST" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan


Write-Host ""
Write-Host "1. HEALTH" -ForegroundColor Yellow

$health =
    Invoke-RestMethod `
    -Uri "$base/health"

$health |
    ConvertTo-Json -Depth 10


if (
    $health.status -ne "healthy"
) {

    throw "Health check failed."

}


Write-Host ""
Write-Host "2. CONFIG" -ForegroundColor Yellow

$config =
    Invoke-RestMethod `
    -Uri "$base/config"

$config |
    ConvertTo-Json -Depth 10


Write-Host ""
Write-Host "3. PAPERS" -ForegroundColor Yellow

$papers =
    Invoke-RestMethod `
    -Uri "$base/papers"

$papers |
    ConvertTo-Json -Depth 10


Write-Host ""
Write-Host "4. SEARCH STATUS" -ForegroundColor Yellow

$status =
    Invoke-RestMethod `
    -Uri "$base/search/status"

$status |
    ConvertTo-Json -Depth 10


if (
    -not $status.healthy
) {

    throw "Vector store is unhealthy."

}


if (
    [int]$status.total_chunks -le 0
) {

    Write-Host ""
    Write-Host `
        "WARNING: total_chunks is 0." `
        -ForegroundColor Yellow

    Write-Host `
        "Upload a PDF and rebuild the index." `
        -ForegroundColor Yellow

}


Write-Host ""
Write-Host "5. SEMANTIC SEARCH" -ForegroundColor Yellow

$searchBody = @{

    query =
        "What is the main objective of this research paper?"

    top_k = 5

} |
ConvertTo-Json


$search =
    Invoke-RestMethod `

    -Uri "$base/search" `

    -Method POST `

    -ContentType "application/json" `

    -Body $searchBody


$search |
    ConvertTo-Json -Depth 10


if (
    [int]$search.count -le 0
) {

    Write-Host `
        "WARNING: search returned zero results." `
        -ForegroundColor Yellow

}


Write-Host ""
Write-Host "6. AI ASSISTANT" -ForegroundColor Yellow

$askBody = @{

    question =
        "What is the main objective of this research paper?"

    top_k = 5

} |
ConvertTo-Json


$answer =
    Invoke-RestMethod `

    -Uri "$base/assistant/ask" `

    -Method POST `

    -ContentType "application/json" `

    -Body $askBody


$answer |
    ConvertTo-Json -Depth 10


if (
    $answer.grounded -ne $true
) {

    Write-Host `
        "WARNING: answer is not grounded." `
        -ForegroundColor Yellow

}


Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " SYSTEM TEST COMPLETED" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green