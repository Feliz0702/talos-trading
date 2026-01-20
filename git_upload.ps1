# ============================================
# Talos Crypto Trading System v2.0
# GitHub Upload Script (Windows PowerShell)
# ============================================

$ErrorActionPreference = "Stop"

Write-Host "============================================"
Write-Host "Talos Crypto - GitHub Upload Tool"
Write-Host "============================================"
Write-Host ""

# Check Git
if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Git is not installed." -ForegroundColor Red
    Write-Host "Please install Git: https://git-scm.com/downloads"
    exit 1
}

Write-Host "Git is installed." -ForegroundColor Green
Write-Host ""

# Get User Input
Write-Host "Please provide the following information:"
Write-Host ""

$GITHUB_USERNAME = Read-Host "GitHub Username"
if ([string]::IsNullOrWhiteSpace($GITHUB_USERNAME)) {
    Write-Host "Error: Username cannot be empty." -ForegroundColor Red
    exit 1
}

$REPO_NAME = Read-Host "Repository Name (Default: talos-crypto-v2)"
if ([string]::IsNullOrWhiteSpace($REPO_NAME)) { $REPO_NAME = "talos-crypto-v2" }

$IS_PRIVATE_INPUT = Read-Host "Private Repository? (y/n, Default: y)"
if ([string]::IsNullOrWhiteSpace($IS_PRIVATE_INPUT)) { $IS_PRIVATE_INPUT = "y" }
$IS_PRIVATE = ($IS_PRIVATE_INPUT.ToLower() -eq "y")

Write-Host ""
Write-Host "--------------------------------------------"
Write-Host "Configuration Summary"
Write-Host "--------------------------------------------"
Write-Host "GitHub Username: $GITHUB_USERNAME"
Write-Host "Repository Name: $REPO_NAME"
Write-Host "Private: $IS_PRIVATE"
Write-Host ""
$CONFIRM = Read-Host "Is this correct? (y/n)"

if ($CONFIRM.ToLower() -ne "y") {
    Write-Host "Operation cancelled." -ForegroundColor Yellow
    exit 0
}

# Check Sensitive Files
Write-Host ""
Write-Host "Checking for sensitive files..."

$SENSITIVE_FILES = @(".env", "config/secrets.yaml", "*.key", "*.pem")
$FOUND_SENSITIVE = $false

foreach ($pattern in $SENSITIVE_FILES) {
    if (Test-Path $pattern) {
        Write-Host "Warning: Found sensitive file: $pattern" -ForegroundColor Red
        $FOUND_SENSITIVE = $true
    }
}

if ($FOUND_SENSITIVE) {
    Write-Host ""
    Write-Host "Warning: Sensitive files detected!" -ForegroundColor Yellow
    $CONTINUE = Read-Host "Continue upload anyway? (y/n)"
    if ($CONTINUE.ToLower() -ne "y") {
        Write-Host "Operation cancelled." -ForegroundColor Yellow
        exit 0
    }
}

# Initialize Git
Write-Host ""
Write-Host "Initializing Git repository..."

if (Test-Path ".git") {
    Write-Host "Git repository already exists." -ForegroundColor Yellow
    $REINIT = Read-Host "Re-initialize? (y/n)"
    if ($REINIT.ToLower() -eq "y") {
        Remove-Item -Recurse -Force .git
        git init
        Write-Host "Git repository re-initialized." -ForegroundColor Green
    }
} else {
    git init
    Write-Host "Git repository initialized." -ForegroundColor Green
}

# Configure Git
Write-Host ""
Write-Host "Configuring Git..."

$current_name = git config user.name
if ([string]::IsNullOrWhiteSpace($current_name)) {
    $GIT_USER_NAME = Read-Host "Git User Name"
    git config user.name "$GIT_USER_NAME"
}

$current_email = git config user.email
if ([string]::IsNullOrWhiteSpace($current_email)) {
    $GIT_USER_EMAIL = Read-Host "Git User Email"
    git config user.email "$GIT_USER_EMAIL"
}

Write-Host "Git configuration complete." -ForegroundColor Green

# Create Directories
Write-Host ""
Write-Host "Creating project structure..."

$dirs = @("data", "models", "logs", "config", "src")
foreach ($d in $dirs) {
    if (!(Test-Path $d)) {
        New-Item -ItemType Directory -Path $d | Out-Null
    }
}

$keep_files = @("data/.gitkeep", "models/.gitkeep", "logs/.gitkeep")
foreach ($f in $keep_files) {
    if (!(Test-Path $f)) {
        New-Item -ItemType File -Path $f | Out-Null
    }
}

# Create .gitignore
if (!(Test-Path ".gitignore")) {
    Write-Host "Creating .gitignore..."
    $gitignore_content = @(
        "__pycache__/",
        "*.py[cod]",
        "venv/",
        ".env",
        "logs/",
        "data/*.db",
        "models/*.pkl",
        ".vscode/"
    )
    $gitignore_content | Set-Content -Path ".gitignore"
}

# Add and Commit
Write-Host ""
Write-Host "Adding files to Git..."
git add .
Write-Host "Files added." -ForegroundColor Green

Write-Host ""
Write-Host "Creating initial commit..."
$commit_msg = "Initial commit: Talos Crypto Trading System v2.0"
git commit -m $commit_msg
Write-Host "Initial commit complete." -ForegroundColor Green

# GitHub Repository
Write-Host ""
Write-Host "Handling GitHub repository..."

if (Get-Command gh -ErrorAction SilentlyContinue) {
    Write-Host "Using GitHub CLI..."
    $visibility = if ($IS_PRIVATE) { "--private" } else { "--public" }
    gh repo create "$REPO_NAME" $visibility --source=. --remote=origin --push
    Write-Host "Success: Repository created and pushed." -ForegroundColor Green
} else {
    Write-Host "GitHub CLI not found." -ForegroundColor Yellow
    Write-Host "Please create the repository manually at: https://github.com/new"
    Write-Host "Then run these commands:"
    Write-Host "git remote add origin https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
    Write-Host "git branch -M main"
    Write-Host "git push -u origin main"
    Write-Host ""
    
    $REPO_CREATED = Read-Host "Have you created the repository on GitHub? (y/n)"
    if ($REPO_CREATED.ToLower() -eq "y") {
        git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
        git branch -M main
        git push -u origin main
        Write-Host "Push complete." -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "============================================"
Write-Host "All tasks completed!" -ForegroundColor Green
Write-Host "============================================"
Write-Host ""
