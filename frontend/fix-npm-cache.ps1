# 修复 npm 缓存权限问题
# 使用方法：在 PowerShell 中运行此脚本

Write-Host "正在修复 npm 缓存配置..." -ForegroundColor Yellow

# 1. 设置缓存目录到用户目录
$cacheDir = "$env:USERPROFILE\.npm-cache"
Write-Host "设置缓存目录为: $cacheDir" -ForegroundColor Green

# 设置全局缓存
npm config set cache "$cacheDir" --global
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ 全局缓存配置已设置" -ForegroundColor Green
} else {
    Write-Host "⚠️  全局缓存配置设置失败，尝试本地配置" -ForegroundColor Yellow
}

# 设置本地缓存
npm config set cache "$cacheDir"
if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ 本地缓存配置已设置" -ForegroundColor Green
}

# 2. 验证配置
Write-Host "`n验证配置..." -ForegroundColor Yellow
$currentCache = npm config get cache
Write-Host "当前缓存目录: $currentCache" -ForegroundColor Cyan

# 3. 创建缓存目录（如果不存在）
if (-not (Test-Path $cacheDir)) {
    New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null
    Write-Host "✅ 缓存目录已创建: $cacheDir" -ForegroundColor Green
} else {
    Write-Host "✅ 缓存目录已存在: $cacheDir" -ForegroundColor Green
}

# 4. 检查是否可以直接安装
Write-Host "`n尝试安装依赖..." -ForegroundColor Yellow
Write-Host "如果仍然失败，请以管理员身份运行 PowerShell，然后运行此脚本" -ForegroundColor Yellow

Write-Host "`n配置完成！现在可以运行: npm install" -ForegroundColor Green
