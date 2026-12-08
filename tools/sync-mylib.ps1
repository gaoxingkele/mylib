# Run under the repository owner's Windows account. Only committed main history is exchanged.
[CmdletBinding()]
param(
    [string]$Repository = 'D:\aicoding\mylib',
    [string]$ExpectedOrigin = 'https://github.com/gaoxingkele/mylib.git',
    [string]$GitExe = 'git.exe',
    [string]$StatusFile
)

$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'Never'

function Invoke-RepoGit {
    param([string[]]$Options)
    $output = & $GitExe -C $Repository -c submodule.recurse=false @Options
    if ($LASTEXITCODE -ne 0) {
        throw "git $($Options[0]) failed (exit $LASTEXITCODE)"
    }
    $output
}

try {
    $branch = Invoke-RepoGit @('symbolic-ref', '--quiet', '--short', 'HEAD')
    if ($branch -ne 'main') { throw 'Checkout is not on main' }
    $fetchUrl = @(Invoke-RepoGit @('remote', 'get-url', '--all', 'origin'))
    $pushUrl = @(Invoke-RepoGit @('remote', 'get-url', '--push', '--all', 'origin'))
    if ($fetchUrl.Count -ne 1 -or $pushUrl.Count -ne 1 -or
        $fetchUrl[0] -ne $ExpectedOrigin -or $pushUrl[0] -ne $ExpectedOrigin) {
        throw 'Unexpected origin fetch or push destination'
    }

    $gitDir = Invoke-RepoGit @('rev-parse', '--absolute-git-dir')
    foreach ($marker in 'MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-apply','rebase-merge','sequencer','BISECT_LOG','index.lock') {
        if (Test-Path -LiteralPath (Join-Path $gitDir $marker)) { throw "Busy checkout: $marker" }
    }

    Invoke-RepoGit @('fetch', '--quiet', '--no-tags', '--no-recurse-submodules', 'origin', 'refs/heads/main:refs/remotes/origin/main')
    $counts = (Invoke-RepoGit @('rev-list', '--left-right', '--count', 'refs/heads/main...refs/remotes/origin/main')) -split '\s+'
    $ahead = [int]$counts[0]
    $behind = [int]$counts[1]
    if ($ahead -and $behind) { throw 'Diverged main branches; manual reconciliation needed' }
    if ($behind) {
        if (Invoke-RepoGit @('status', '--porcelain=v1', '--untracked-files=no')) { throw 'Incoming changes deferred: tracked changes in checkout' }
        Invoke-RepoGit @('merge', '--quiet', '--ff-only', '--no-overwrite-ignore', 'refs/remotes/origin/main')
        $action = "pulled $behind commit(s)"
    } elseif ($ahead) {
        Invoke-RepoGit @('push', '--quiet', 'origin', 'refs/heads/main:refs/heads/main')
        $action = "pushed $ahead commit(s)"
    } else {
        $action = 'up to date'
    }
    $result = "OK: $action"
    $exitCode = 0
} catch {
    $result = "STOP: $($_.Exception.Message)"
    $exitCode = 1
}

$status = "$(Get-Date -Format o) $result"
if ($StatusFile) { Set-Content -LiteralPath $StatusFile -Value $status -Encoding UTF8 }
Write-Output $status
exit $exitCode
