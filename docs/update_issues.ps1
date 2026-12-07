# Purpose: bring the Group 2 issues and Sprint Board up to date (7 Dec 2026)
# Input:   GitHub CLI (gh) logged in as BUDI1124 with the "project" scope
# Output:  finished stories closed with a comment (the board moves them to Done);
#          stories still being worked on set to "In Progress"
#
# Run from the repo root:   .\docs\update_issues.ps1

param(
    [string]$Repo  = "BUDI1124/group2-hdb-resale",
    [string]$Owner = "BUDI1124",
    [string]$ProjectTitle = "Group 2 Sprint Board"
)

# 1) Close finished stories, each with a short note of where the work is
$done = [ordered]@{
    1  = "Repo structure, README and .env template in place."
    2  = "Business questions Q1-Q5 and Definition of Done agreed (README)."
    7  = "Field types and value ranges checked in 01_inspect (PR #20)."
    8  = "Missing values and duplicates handled: flagged, not dropped (01_inspect / 02_clean)."
    9  = "ISO dates and normalised strings in 02_clean (PR #21)."
    10 = "Derived metrics in 02_clean (PR #21); real price/sqm with CPI added 7 Dec."
    11 = "Transactions merged with the Resale Price Index by quarter in 02_clean (PR #21)."
    12 = "Descriptive statistics and charts for Q1-Q5 in 03_analysis (PR #22); findings in reports/findings.csv."
    13 = "Data dictionary in docs/data_dictionary.md (32 columns)."
    14 = "Power BI star schema with Date table and 6 relationships."
    15 = "32 DAX measures incl. median price/sqm, growth, YoY, rank, real growth."
    16 = "Report pages, synced slicers, town drill-through and tooltip built."
    17 = "Power BI matches Python on all 5 checks (deck slide 10)."
}
foreach ($n in $done.Keys) {
    $state = gh issue view $n --repo $Repo --json state --jq .state
    if ($state -eq "OPEN") {
        gh issue close $n --repo $Repo --comment $done[$n] | Out-Null
        Write-Host "Closed  #$n"
    } else {
        Write-Host "Already closed #$n"
    }
}

# 2) Set the stories still in progress on the board
$inProgress = @(6, 18)   # 6 = endpoint docs (check docs/api_endpoints.md), 18 = checklist + slides
$proj = (gh project list --owner $Owner --format json | ConvertFrom-Json).projects |
        Where-Object { $_.title -eq $ProjectTitle } | Select-Object -First 1
$status = (gh project field-list $proj.number --owner $Owner --format json | ConvertFrom-Json).fields |
          Where-Object { $_.name -eq "Status" }
$opt = $status.options | Where-Object { $_.name -eq "In Progress" }
$items = (gh project item-list $proj.number --owner $Owner --format json --limit 200 | ConvertFrom-Json).items
foreach ($n in $inProgress) {
    $it = $items | Where-Object { $_.content.type -eq "Issue" -and [int]$_.content.number -eq $n }
    if ($it) {
        gh project item-edit --id $it.id --project-id $proj.id --field-id $status.id --single-select-option-id $opt.id | Out-Null
        Write-Host "In Progress #$n"
    }
}
Write-Host "Done. Check the Board view: closed stories should now be in Done."
