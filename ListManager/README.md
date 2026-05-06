## Vicidial Performance & List Optimizer (VPLO)

VPLO is a desktop Python application (Tkinter) that ingests multiple Vicidial exports,
correlates campaign/list/agent signals, and generates an actionable optimization plan.

### What VPLO does

- Parses 4 Vicidial report types:
  - `AST_LISTS_*` (block-based per-list detail stats)
  - `AGENT_PERFORMACE_DETAIL*` (agent wait averages)
  - `AST_PAUSE_CODE_BREAKDOWN*` (READY vs PAUSE behavior)
  - `AST_OUTBOUNDsummary_interval*` (hourly trend intervals)
- Flags toxic lists and operational risks.
- Produces recommendations such as:
  - `DEACTIVATE`
  - `INCREASE_DELAY_7200S`
  - `MANAGEMENT_INTERVENTION`

### North Star targets

- Agent wait target: `< 15s`
- List health target: `> 1.0%` human answer
- Freshness target: `> 500` NEW leads
- Recycle target: NA delay `>= 7200s`

### Package layout

- `vplo/models.py` - dataclasses for parsed data, KPIs, and recommendations
- `vplo/parsers.py` - parsers for all supported Vicidial reports
- `vplo/engine.py` - cross-report rules and campaign evaluation
- `vplo/ui.py` - Tkinter UI with 4 tabs
- `vplo/main.py` - application entry point

### GUI tabs

- Dashboard
- List Auditor
- Agent/Pause Monitor
- Optimization Log

### Run the app

From the workspace root:

```bash
python -m ListManager.vplo.main
```

### Typical workflow

1. Open VPLO.
2. Load all 4 report files.
3. Click `Run Analysis`.
4. Review:
   - Dashboard status (green/yellow/red)
   - List Auditor for toxic/deactivation candidates
   - Agent/Pause Monitor for staffing-vs-dialer signals
   - Optimization Log for a daily action plan

### Sample data

Example report files are available under:

- `ListManager/reportsTemplates/`

These are useful for parser validation and demo runs.

### Quick Start

1. Export the 4 required reports from Vicidial (see section below).
2. Save all files in one local folder (CSV format).
3. Launch VPLO:

```bash
python -m ListManager.vplo.main
```

4. In VPLO, load each report using the matching button:
   - Load `AST_LISTS`
   - Load `AGENT_PERFORMANCE_DETAIL`
   - Load `AST_PAUSE_CODE_BREAKDOWN`
   - Load `AST_OUTBOUNDsummary_interval`
5. Click `Run Analysis`.
6. Use the `Optimization Log` tab as the daily action checklist.

### Required Reports to Download

Download these exact report categories from Vicidial each run:

1. **Per List Detail Stats**
   - Expected filename pattern: `AST_LISTS_*`
   - Must contain repeated `LIST ID:` blocks and status breakdown counts.
2. **Agent Performance Detail**
   - Expected filename pattern: `AGENT_PERFORMACE_DETAIL*`
   - Must include the `WAITAVG` column.
3. **Pause Code Breakdown**
   - Expected filename pattern: `AST_PAUSE_CODE_BREAKDOWN*`
   - Must include `NONPAUSE`, `PAUSE`, and `READY`.
4. **Outbound Summary Interval**
   - Expected filename pattern: `AST_OUTBOUNDsummary_interval*`
   - Must include `INTERVAL BREAKDOWN` rows.

Recommended schedule:
- Daily at 8:30 AM (yesterday view)
- Daily at 1:00 PM (same-day pivot)
- Weekly (7-day trend review)

### Troubleshooting

- **Run button shows missing report warning**
  - Ensure all 4 files are loaded before analysis.
- **Parser error**
  - Confirm CSV export format was used and the file is not manually edited.
- **No toxic lists shown but performance feels bad**
  - Verify Agent report includes valid `WAITAVG` data and current campaign period.
- **Freshness appears too low**
  - Some exports may not include explicit `NEW`; VPLO uses `READY` as fallback in list status breakdown.
- **File won’t parse after opening in spreadsheet app**
  - Re-export from Vicidial and load raw CSV directly.
