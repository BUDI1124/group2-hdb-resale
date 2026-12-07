# Purpose: fill Start date / Target date for every story on the Group 2 Sprint Board,
#          so the Roadmap view shows the 3 sprints from 16 Nov to 11 Dec 2026.
# Input:   GitHub CLI (gh) logged in as BUDI1124 with the "project" scope
# Output:  two date fields on the project ("Start date", "Target date"), filled for issues #1-#18
#
# Run from any folder:
#   gh auth refresh -s project            # once, adds the project permission
#   .\set_roadmap_dates.ps1

param(
    [string]$Owner = "BUDI1124",
    [string]$ProjectTitle = "Group 2 Sprint Board"
)
$ErrorActionPreference = "Stop"

# Sprint 1 (16-22 Nov): setup + API | Sprint 2 (23 Nov-1 Dec): clean + analyse | Sprint 3 (1-11 Dec): Power BI + slides
$plan = @{
    1  = @("2026-11-16", "2026-11-18")   # Set up repo structure, README and .env template
    2  = @("2026-11-16", "2026-11-18")   # Agree business questions and Definition of Done
    3  = @("2026-11-18", "2026-11-21")   # Build reusable API client
    4  = @("2026-11-19", "2026-11-22")   # Retrieve all resale transactions
    5  = @("2026-11-19", "2026-11-22")   # Retrieve HDB Resale Price Index
    6  = @("2026-11-20", "2026-11-24")   # Document endpoints, headers, parameters, schema
    7  = @("2026-11-23", "2026-11-26")   # Validate field types and value ranges
    8  = @("2026-11-23", "2026-11-26")   # Handle missing values and duplicates
    9  = @("2026-11-25", "2026-11-28")   # Standardise dates (ISO 8601) and strings
    10 = @("2026-11-26", "2026-11-30")   # Create derived metrics
    11 = @("2026-11-27", "2026-11-30")   # Merge transactions with RPI by quarter
    13 = @("2026-11-28", "2026-12-01")   # Write data dictionary
    12 = @("2026-11-30", "2026-12-04")   # Descriptive statistics and charts Q1-Q5
    14 = @("2026-12-01", "2026-12-03")   # Power BI data model
    15 = @("2026-12-02", "2026-12-05")   # DAX measures
    16 = @("2026-12-03", "2026-12-08")   # Report pages, slicers, drill-through
    17 = @("2026-12-07", "2026-12-09")   # Check Power BI totals against Python
    18 = @("2026-12-06", "2026-12-11")   # Findings, Deliverables Checklist, slides
}

# 1) find the project
$proj = (gh project list --owner $Owner --format json | ConvertFrom-Json).projects |
        Where-Object { $_.title -eq $ProjectTitle } | Select-Object -First 1
if (-not $proj) { throw "Project '$ProjectTitle' not found for $Owner" }
Write-Host "Project #$($proj.number): $($proj.title)"

# 2) make sure the two date fields exist
function Get-Fields { (gh project field-list $proj.number --owner $Owner --format json --limit 50 | ConvertFrom-Json).fields }
$fields = Get-Fields
foreach ($name in "Start date", "Target date") {
    if (-not ($fields | Where-Object { $_.name -eq $name })) {
        gh project field-create $proj.number --owner $Owner --name $name --data-type DATE | Out-Null
        Write-Host "Created field: $name"
    }
}
$fields  = Get-Fields
$startId = ($fields | Where-Object { $_.name -eq "Start date" }).id
$endId   = ($fields | Where-Object { $_.name -eq "Target date" }).id

# 3) set the dates on each issue
$items = (gh project item-list $proj.number --owner $Owner --format json --limit 200 | ConvertFrom-Json).items
foreach ($it in $items) {
    if ($it.content.type -ne "Issue") { continue }          # skip pull requests
    $num = [int]$it.content.number
    if (-not $plan.ContainsKey($num)) { continue }
    $d = $plan[$num]
    gh project item-edit --id $it.id --project-id $proj.id --field-id $startId --date $d[0] | Out-Null
    gh project item-edit --id $it.id --project-id $proj.id --field-id $endId   --date $d[1] | Out-Null
    Write-Host ("#{0,-3} {1} -> {2}  {3}" -f $num, $d[0], $d[1], $it.content.title)
}
Write-Host "Done. In the Roadmap view: Date fields -> Start date / Target date."
