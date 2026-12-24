# FEATURE_MAP: PayrollZA
<!-- For AI agents. Read this before searching. Paths are repo-relative; `file::name` = symbol in file. -->
<!-- Keep it true: when a feature changes, update its block in the same commit, then run `python scripts/check_feature_map.py`. -->
<!-- map-ignore: -->
<!-- Block keys: does, entry, consts (tunable values), files, flow, tests, status, gotchas. map-ignore only skips coverage; every path here, tests included, is still checked. -->
**Values:** all constants and settings with readers, copies, tests and UNREAD flags: `TUNABLES.md` (from `scripts/gen_tunables.py`; CI fails if stale). Check it before changing a value.

**What:** South African statutory payroll: a FastAPI service that computes monthly PAYE/UIF/SDL from versioned SARS JSON tables, validates SA IDs and serves an EMP201/EMP501 deadline calendar; plus a React demo client that runs payrolls through the API and keeps all employee/run data in browser localStorage.
**Stack:** API: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, Postgres 16, `holidays` lib, pytest, ruff. Web: React 19, Vite 8, Tailwind 4, TypeScript, lucide-react, `node --test` via tsx.
**Run:** API `cd api && docker compose up --build` (port 8000, runs `alembic upgrade head` first) or `uvicorn api.app.main:app --reload --port 8000` from repo root. Web `cd web && npm install && npm run dev` (port 3000).
**Test:** API `PYTHONPATH=. pytest -v api/tests` + `ruff check api` (both in CI). Web `cd web && npm test` (`src/utils/*.test.ts`) and `npm run lint` (tsc); not in CI.
**State on disk:** Postgres volume `postgres_data` (schema only; no route writes to it). Browser localStorage keys prefixed `payrollza_` (`web/src/utils/storage.ts::STORAGE_PREFIX`). Env: `DATABASE_URL`, `ENVIRONMENT` (`api/app/config.py::Settings`), `VITE_API_URL`, `DISABLE_HMR`.

## Index
| ID | Feature | Status | Entry |
|---|---|---|---|
| F1 | PAYE/UIF/SDL engine (API) | done, ETI stub | `api/app/engine.py::calculate_payroll` |
| F2 | SARS tax tables as data | done (2026/27 only) | `api/app/tax_tables/2026_27.json` |
| F3 | SA ID validation (API) | done | `api/app/engine.py::validate_sa_id` |
| F4 | HTTP routes + schemas | done | `api/app/main.py::app` |
| F5 | Compliance calendar (EMP201/EMP501 .ics) | done, no web UI | `api/app/compliance.py::generate_compliance_calendar_ics` |
| F6 | Config, DB, models, migrations | schema only, unused by routes | `api/app/database.py::get_db` |
| F7 | Web shell, tabs, API health badge | done | `web/src/App.tsx::App` |
| F8 | Web API client | done | `web/src/utils/api.ts::calculatePayrollApi` |
| F9 | Payroll run + seal + CSV/bank export | done | `web/src/components/PayrollRunView.tsx::PayrollRunView` |
| F10 | Payslip view | done | `web/src/components/PayslipModal.tsx::PayslipModal` |
| F11 | Employees + smart CSV import | done | `web/src/components/EmployeesView.tsx::EmployeesView` |
| F12 | SARS reports (EMP201/501, IRP5, UI-19, COIDA, BCEA) | done, formats unvalidated | `web/src/components/SarsComplianceView.tsx::SarsComplianceView` |
| F13 | Browser storage, seed data, audit log | done (demo) | `web/src/utils/storage.ts::storage` |
| F14 | RBAC, masking, SHA-256 seal | done (client-side only) | `web/src/utils/security.ts::hasPermission` |
| F15 | Client-side tax engine (duplicate) | done | `web/src/utils/taxEngine.ts::calculatePayroll` |
| F16 | Map checker | done | `scripts/check_feature_map.py` |

## Where to change X
| To change | Edit | Also touch |
|---|---|---|
| Tax brackets, rebates, thresholds, UIF ceiling, SDL rate | `api/app/tax_tables/2026_27.json` (values in F2) | `web/src/utils/taxEngine.ts::SARS_2027_CONFIG` (hand copy; feeds `web/src/utils/storage.ts::LocalTenantStorage` `seedInitialPayrollRun`), `api/tests/test_engine.py` (anchors 1878600 -> 648519.00, 1878601 -> 648519.45; rebates 17820/27585/30834 by age 25/65/75), `web/src/utils/taxEngine.test.ts` |
| Add a new tax year | new JSON in `api/app/tax_tables/`, path in `api/app/engine.py::load_tax_table` (hardcodes 2026_27) | `web/src/utils/taxEngine.ts::SARS_2027_CONFIG`, `web/src/utils/sarsReports.ts::generateIrp5Certificates` year arg in `web/src/components/SarsComplianceView.tsx` |
| Rebate/threshold age cut-offs (65, 75) | inline in `api/app/engine.py::calculate_rebates` and `api/app/engine.py::get_tax_threshold` | `web/src/utils/taxEngine.ts::SARS_2027_CONFIG` (`rebateAgeThresholds`) |
| Allowed age range (16-100) / negative-gross check | inline in `api/app/engine.py::calculate_payroll` | `api/tests/test_api.py`, `api/tests/test_engine.py` |
| Rounding rule | `api/app/engine.py::round_cents` | web rounds with `Math.round(x*100)/100` everywhere |
| Implement ETI (make it cut employer cost) | `api/app/engine.py::calculate_eti` (stub -> 0.00) + `api/app/engine.py::calculate_payroll` (`total_employer_cost = gross + uif_employer + sdl`, add `- eti`) | reference `web/src/utils/taxEngine.ts::calculateEti` (F15); `web/src/utils/storage.ts::LocalTenantStorage` `seedInitialPayrollRun` (forces `eti: 0`, adds `etiAmount` back to `totalEmployerCost`: remove both); already wired: `api/app/schemas.py::PayrollCalculationResponse` `eti_amount` -> `web/src/utils/api.ts::PayrollCalculation` `etiAmount` -> slip `eti` in `web/src/components/PayrollRunView.tsx`; tests `web/src/utils/taxEngine.test.ts` calculateEti cases, add API ones in `api/tests/test_engine.py` |
| New API endpoint | `api/app/main.py`, schema in `api/app/schemas.py` | `api/tests/test_api.py`, client fn in `web/src/utils/api.ts` |
| CORS origins | inline `allow_origins=["*"]` in `api/app/main.py` | none |
| EMP201 due day | inline literal 7 (int, day of next month) in `api/app/compliance.py::emp201_due_date` (`date(next_year, next_month, 7)` -> `adjust_to_last_business_day`), no named constant. readers: `api/app/compliance.py::generate_compliance_calendar_ics` (12 events) | copies: web hardcodes "7th" in `web/src/components/DashboardView.tsx` (deadline tile + header comment) and `web/src/components/SarsComplianceView.tsx` ("Payment Due Date: 7th of the following month"). tests: `api/tests/test_compliance.py` parametrized cases assume the 7th (e.g. 2026-11 -> 2026-12-07) |
| EMP501 due dates | `api/app/compliance.py::EMP501_INTERIM_DUE_MONTH` 10 / `EMP501_INTERIM_DUE_DAY` 31 (31 Oct, start year) and `EMP501_ANNUAL_DUE_MONTH` 5 / `EMP501_ANNUAL_DUE_DAY` 31 (31 May, end year) (int month/day), marked `TODO(verify)`. readers: `api/app/compliance.py::emp501_periods` (rolls back via `adjust_to_last_business_day`: weekends, ZA holidays + `api/app/tax_tables/holiday_overrides.json`; period bounds inline: interim 1 Mar-31 Aug, annual 1 Mar-end Feb) -> `generate_compliance_calendar_ics` -> `GET /compliance/calendar.ics` (`api/app/main.py::get_compliance_calendar`) | copies: `web/src/utils/sarsReports.ts` hardcodes period text "March - August 2026" / "March 2026 - February 2027". tests: `api/tests/test_compliance.py::test_emp501_periods_schedule` pins nominal 2026-10-31 -> due 2026-10-30 and 2027-05-31 |
| Public-holiday corrections | `api/app/tax_tables/holiday_overrides.json` (`added` object, `removed` list) | `api/tests/test_compliance.py` |
| Calendar reminders (3 days, 1 day) | inline triggers `-P3D`, `-P1D` in `api/app/compliance.py::_event_lines` | none |
| SDL exemption (R500k) | per-request flag `sdl_exempt` in `api/app/engine.py::calculate_sdl`; web flag `Tenant.isSdlExempt` (`web/src/types/index.ts`) | neither R500k threshold copy is read (F2 gotcha) |
| Record-retention period (5 years) | inline twice in `web/src/utils/security.ts::checkRetentionCompliance` (`setFullYear(... + 5)`, `yearsRetained <= 5`) | `web/src/utils/security.test.ts` "checkRetentionCompliance: verifies 5-year SARS statutory retention rules" |
| Missing-bank-details fallback | `web/src/utils/bankExport.ts::buildBankBatchRows` (F9 gotcha) | `web/src/components/EmployeesView.tsx`, seed in `web/src/utils/storage.ts` |
| DB tables/columns | `api/app/models.py` | new revision in `api/alembic/versions/` (hand-written, see `001_initial_tables.py`) |
| API base URL used by web | env `VITE_API_URL`, default in `web/src/utils/api.ts::API_URL` | none |
| Tabs / nav | `web/src/components/Navbar.tsx::TABS` | switch in `web/src/App.tsx::App` |
| Role permissions (run payroll: owner, admin, payroll_officer; not auditor, employee) | `web/src/utils/security.ts::PERMISSIONS_MATRIX` | `web/src/utils/security.test.ts` |
| Bank EFT file layouts | `web/src/utils/bankExport.ts::generateBankBatchFile` | `web/src/utils/bankExport.test.ts`, format list in `web/src/components/BankBatchExportModal.tsx` |
| Minimum wage / COIDA ceiling and rate | `web/src/utils/sarsReports.ts::auditBceaCompliance` (`NMW_HOURLY_RATE` 27.58), `web/src/utils/sarsReports.ts::generateCoidaReturn` (`ANNUAL_COIDA_CEILING` 568959, `assessmentRatePercent` 1.35) | 195 monthly hours also inline in `web/src/utils/sarsReports.ts::generateUi19Submission`; no tests |
| Demo company/employees | `web/src/utils/storage.ts::INITIAL_TENANTS`, `web/src/utils/storage.ts::INITIAL_EMPLOYEES` | `web/src/utils/taxEngine.test.ts` (checks seeded IDs); clear browser localStorage to reseed |

## F1 PAYE/UIF/SDL engine (API)
does: monthly gross -> annualise x12 -> bracket tax -> minus age rebates (zero if at/below age threshold) -> /12; UIF on gross capped at ceiling; SDL flat rate unless exempt; returns full breakdown dict.
entry: `api/app/engine.py::calculate_payroll`
consts: all rates from `api/app/engine.py::TAX_TABLE`; ages 65/75 inline in `calculate_rebates`/`get_tax_threshold`; age 16-100 and gross >= 0 inline in `calculate_payroll`; `total_employer_cost` = gross + uif_employer + sdl (no ETI term).
files: `api/app/engine.py` (`round_cents`, `calculate_annual_tax_before_rebates`, `calculate_annual_paye`, `calculate_uif`, `calculate_sdl`, `calculate_eti`)
flow: `api/app/main.py::calculate_employee_payroll` -> `calculate_payroll` -> `calculate_annual_paye` -> `calculate_annual_tax_before_rebates` + `calculate_rebates`; `calculate_uif`; `calculate_sdl` -> dict -> `PayrollCalculationResponse`
tests: `api/tests/test_engine.py` (bracket +-R1 boundaries, anchors, UIF cap, SDL, rebates), `api/tests/test_api.py`
status: done; ETI is a stub returning 0.
gotchas: `taxable_income_annual` = annual gross (no pension/medical-aid deductions even though `api/app/models.py::Employee` has those columns). Net pay = gross - PAYE - UIF employee only. Below-threshold returns marginal rate still. `ValueError` -> HTTP 400. `ruff check api` flags DTZ011 (`date.today()`) at line 186 of `api/app/engine.py` on main, so CI lint may already fail; unfixed.

## F2 SARS tax tables as data
does: brackets (`threshold_from`/`threshold_to`/`base_tax`/`rate`, last `threshold_to` null), `rebates`, `tax_thresholds`, `uif`, `sdl` as decimal strings.
consts: 7 brackets, upper edges 245100/383100/530200/695800/887000/1878600/null, rates 0.18/0.26/0.31/0.36/0.39/0.41/0.45, base_tax 0/44118/79998/125599/185215/259783/666339; `rebates` primary 17820, secondary 9765 (65+), tertiary 3249 (75+); `tax_thresholds` under_65 99000, age_65_to_74 153250, age_75_and_over 171300; `uif` employee_rate/employer_rate 0.01, monthly_ceiling 17712.00, max_monthly_deduction 177.12; `sdl.rate` "0.01", `sdl.annual_exemption_threshold` "500000.00". Tax year 2026/2027, 2026-03-01..2027-02-28.
entry: `api/app/engine.py::load_tax_table` (default path hardcoded to `2026_27.json`)
files: `api/app/tax_tables/2026_27.json`
gotchas: `TAX_TABLE` is read once at import; restart the server after edits. `uif.max_monthly_deduction` and `sdl.annual_exemption_threshold` are in the JSON but the engine never reads them; SDL exemption is only the request's `sdl_exempt` flag (web sends `tenant.isSdlExempt`). Web copy `SARS_2027_CONFIG.sdl` (rate 0.01, `annualPayrollThreshold` 500000) is also never read for the threshold. Keep values as strings (Decimal).

## F3 SA ID validation (API)
does: strips spaces, checks 13 digits, decodes YYMMDD (century pivot: yy > current yy -> 1900s), DHA Luhn check digit, age, gender (digits 6-9 >= 5000 = M), citizen (digit 10 == 0).
entry: `api/app/engine.py::validate_sa_id`
tests: `api/tests/test_engine.py::test_sa_id_validation`, `api/tests/test_api.py`
gotchas: never raises; returns `is_valid` False + `error` string. Same logic duplicated in `web/src/utils/taxEngine.ts::validateSouthAfricanId`.

## F4 HTTP routes + schemas
does: `GET /health` (DB ping), `POST /payroll/calculate`, `POST /sa-id/validate`, `GET /compliance/calendar.ics?year=`.
entry: `api/app/main.py::app`
consts: CORS `allow_origins=["*"]` inline; year range 1900-2200 inline in `api/app/main.py::get_compliance_calendar`.
files: `api/app/main.py` (`health_check`, `calculate_employee_payroll`, `validate_identity_number`, `get_compliance_calendar`), `api/app/schemas.py` (`PayrollCalculationRequest`, `PayrollCalculationResponse`, `SaIdValidationRequest`, `SaIdValidationResponse`, `HealthResponse`)
tests: `api/tests/test_api.py`, `api/tests/test_compliance.py`
gotchas: Decimals serialise as strings; web converts with `Number()`. `/health` returns 200 even when DB is "disconnected".

## F5 Compliance calendar
does: 12 EMP201 deadlines (7th of next month) + EMP501 interim (31 Oct) and annual (31 May next year), each rolled back to the last SA business day; RFC 5545 output with two VALARMs, CRLF, 75-octet folding.
entry: `api/app/compliance.py::generate_compliance_calendar_ics`
consts: `api/app/compliance.py::EMP501_INTERIM_DUE_MONTH` (10), `EMP501_INTERIM_DUE_DAY` (31), `EMP501_ANNUAL_DUE_MONTH` (5), `EMP501_ANNUAL_DUE_DAY` (31), `api/app/compliance.py::ICS_DTSTAMP` ("20260101T000000Z", keeps output deterministic), EMP201 day inline 7 in `emp201_due_date`, `api/app/compliance.py::DEFAULT_OVERRIDES_PATH`; fold width inline 75 in `_fold_line`.
files: `api/app/compliance.py` (`load_holiday_overrides`, `get_sa_holidays`, `is_sa_business_day`, `adjust_to_last_business_day`, `emp201_due_date`, `emp501_periods`, `_escape_text`), `api/app/tax_tables/holiday_overrides.json`
tests: `api/tests/test_compliance.py`
gotchas: overrides file missing = no overrides, malformed = raises (by design). `emp501_periods` accepts "2026/2027", "2026-27" or "2026". The web SARS tab does not call this endpoint.

## F6 Config, DB, models, migrations
does: settings from env/`.env`; lazy SQLAlchemy engine; ORM tables `tenants`, `employees`, `payroll_runs`, `payslips`, `audit_logs`, each with indexed `tenant_id`.
entry: `api/app/database.py::get_engine`, `api/app/database.py::get_db`, `api/app/database.py::check_database_health`
files: `api/app/config.py::Settings`, `api/app/database.py::Base`, `api/app/models.py` (`Tenant`, `Employee`, `PayrollRun`, `Payslip`, `AuditLog`), `api/alembic/env.py`, `api/alembic/versions/001_initial_tables.py`, `api/alembic/script.py.mako`, `api/alembic.ini`, `api/docker-compose.yml`, `api/Dockerfile`, `api/.env.example`, `api/requirements.txt`
status: schema exists; no route uses `get_db` or the models (web persists in localStorage).
gotchas: imports are `api.app.*`, so run from repo root with `PYTHONPATH=.` (Dockerfile sets `PYTHONPATH=/app`). `api/alembic/env.py` overrides the URL in `alembic.ini` with `settings.database_url`. Migration is hand-written; keep it in step with `api/app/models.py`.

## F7 Web shell, tabs, API health badge
does: single demo tenant from storage; tab switch dashboard/payroll/employees/sars; payslip modal; navbar pings `/health`.
entry: `web/src/main.tsx`, `web/src/App.tsx::App`
consts: `web/src/components/Navbar.tsx::TABS` (dashboard, payroll, employees, sars); ping every inline 15000 ms in `web/src/components/Navbar.tsx::Navbar`.
files: `web/index.html` (SEO meta + JSON-LD, font links), `web/src/index.css` (Tailwind theme, `.box-tactile` utilities), `web/src/components/Navbar.tsx`, `web/src/components/DashboardView.tsx` (stat cards, quick links via `onNavigateTab`, recent runs), `web/vite.config.ts`, `web/tsconfig.json`, `web/package.json`
gotchas: `@` alias = `web/`. `DISABLE_HMR=true` turns off HMR and file watching.

## F8 Web API client
does: POST JSON to the API, maps snake_case strings to camelCase numbers, turns 400/422 into readable errors.
entry: `web/src/utils/api.ts::calculatePayrollApi`, `web/src/utils/api.ts::validateSaIdApi`, `web/src/utils/api.ts::checkApiHealth`
consts: `web/src/utils/api.ts::API_URL` (default http://localhost:8000)
files: `web/src/utils/api.ts` (`postJson`)

## F9 Payroll run + seal + export
does: pick period, one `POST /payroll/calculate` per active employee (`Promise.all`, sends `tenant.isSdlExempt`), build draft `PayrollRun` with summed totals; finalize = SHA-256 over totals -> status finalized -> saved; CSV export; bank EFT batch modal.
entry: `web/src/components/PayrollRunView.tsx::PayrollRunView` (`handleExecutePayroll`, `handleFinalizeRun`, `handleExportCsv`)
files: `web/src/components/BankBatchExportModal.tsx` (`handleDownloadBatch`), `web/src/utils/bankExport.ts` (`buildBankBatchRows`, `generateBankBatchFile`, formats `universal_csv`/`fnb_enterprise`/`standard_bank`/`nedbank_capitec`), `web/src/utils/sarsReports.ts::exportPayrollToCsv`, `web/src/utils/sarsReports.ts::downloadFile`
flow: `handleExecutePayroll` -> `web/src/utils/api.ts::calculatePayrollApi` xN (`Promise.all`) -> `api/app/main.py::calculate_employee_payroll` -> `api/app/engine.py::calculate_payroll` -> draft -> `handleFinalizeRun` -> `web/src/utils/security.ts::generateSha256Checksum` -> `onSaveRun` -> `web/src/utils/storage.ts::LocalTenantStorage` `savePayrollRun`
tests: `web/src/utils/bankExport.test.ts`
gotchas: needs role `canRunPayroll`. Run id is `run-<tenant>-<MMYYYY>`, so re-running a period overwrites it. `finalizedBy` is hardcoded "Current User". Bank files are download-only; nothing is sent to a bank. No bank details = silent fallback in `buildBankBatchRows`: a hard-coded dummy account '62849102948', branch '250655', bankName 'FNB / Standard Bank' go into the file. Same dummy account is the display fallback in `web/src/components/EmployeesView.tsx` (bank column) and the seed employee in `web/src/utils/storage.ts`; the add-employee handler hard-codes branch '250655' for every new employee.

## F10 Payslip view
does: printable payslip (`window.print`), masked ID, WhatsApp share link with gross/net text.
entry: `web/src/components/PayslipModal.tsx::PayslipModal` (`handlePrint`)
files: `web/src/components/PayslipModal.tsx`

## F11 Employees + smart CSV import
does: list/add/delete employees (masked ID/bank), live SA ID check via API on input, paste CSV text -> header detect -> per-column type guess -> user reassigns -> commit.
entry: `web/src/components/EmployeesView.tsx::EmployeesView` (`handleIdChange`, `handleSaveNewEmployee`, `handleAnalyzeSpreadsheet`, `handleColumnTypeReassign`, `handleCommitImport`)
files: `web/src/utils/importer.ts` (`parseCsvText`, `detectHeaderRow`, `classifyCellValue`, `detectColumns`, `buildEmployeesFromRows`)
consts: age column = integer 16-99, inline in `web/src/utils/importer.ts::classifyCellValue`.
gotchas: import validates IDs client-side with `web/src/utils/taxEngine.ts::validateSouthAfricanId`, the form uses the API. Needs role `canEditEmployees`.

## F12 SARS reports
does: sub-tabs EMP201 (PAYE+SDL+2% UIF, ETI offset), EMP501 recon over all runs, IRP5 certs, UI-19 file, COIDA W.As.8 estimate, BCEA wage/age audit, e@syFile CSV.
entry: `web/src/components/SarsComplianceView.tsx::SarsComplianceView` (`handleDownloadEmp201`, `handleDownloadUi19`, `handleDownloadEasyFile`)
files: `web/src/utils/sarsReports.ts` (`generateEmp201`, `generateEmp501Reconciliation`, `generateIrp5Certificates`, `generateUi19Submission`, `generateCoidaReturn`, `auditBceaCompliance`, `generateEasyFileCsv`, `generateEtiAuditSchedule` (no caller))
consts: `NMW_HOURLY_RATE` 27.58 (local in `auditBceaCompliance`, `standardMonthlyHours` default 195; 195 also inline in `generateUi19Submission`), `ANNUAL_COIDA_CEILING` 568959 and `assessmentRatePercent` 1.35 (local in `generateCoidaReturn`).
status: formats not validated against SARS specs; no tests.

## F13 Browser storage, seed data, audit log
does: localStorage (in-memory fallback) per tenant; seeds demo tenant + employees + a finalized March run on first load; every save appends an audit entry.
entry: `web/src/utils/storage.ts::storage` (singleton of `LocalTenantStorage`)
consts: `web/src/utils/storage.ts::STORAGE_PREFIX`, `INITIAL_TENANTS`, `INITIAL_EMPLOYEES`, `DEMO_USERS`, `SUBSCRIPTION_PLANS`; seed period inline '03/2026' in `seedInitialPayrollRun`; trial inline 30 days in `getTenantLicense`.
files: `web/src/utils/storage.ts` (`safeStorage`, `getEmployees`, `saveEmployee`, `deleteEmployee`, `getPayrollRuns`, `savePayrollRun`, `addAuditLog`, `exportTenantData`, `transferTenantOwnership`, `updateSubscription`), `web/src/types/index.ts` (all shared types)
gotchas: seed run uses the client engine `web/src/utils/taxEngine.ts::calculatePayroll`, not the API, then forces `eti: 0` and adds `etiAmount` back to `totalEmployerCost` to match the API. Seed data is only written when keys are missing. Role defaults to owner; `setCurrentUser`, `updateSubscription`, `exportTenantData`, `transferTenantOwnership`, `getTenantLicense` have no UI caller.

## F14 RBAC, masking, SHA-256 seal
does: role -> permission flags; ID/bank masking; SHA-256 via `crypto.subtle` (mock hash fallback); 5-year retention check; tenant-access guard; input sanitiser; audit entry builder.
entry: `web/src/utils/security.ts::hasPermission`, `web/src/utils/security.ts::generateSha256Checksum`
consts: `web/src/utils/security.ts::PERMISSIONS_MATRIX`; retention 5 years inline twice in `web/src/utils/security.ts::checkRetentionCompliance` (`+ 5` expiry, `<= 5` check).
files: `web/src/utils/security.ts` (`maskSouthAfricanId`, `maskBankAccount`, `validateTenantAccess`, `sanitizeInput`, `createAuditLog`)
tests: `web/src/utils/security.test.ts`
gotchas: all client-side; the API has no auth or tenant checks.

## F15 Client-side tax engine (duplicate)
does: float version of F1/F3 plus an implemented ETI and `calculateAgeFromDateOfBirth`.
entry: `web/src/utils/taxEngine.ts::calculatePayroll`
consts: `web/src/utils/taxEngine.ts::SARS_2027_CONFIG` (brackets, rebates, thresholds, uif, sdl = same numbers as F2; `rebateAgeThresholds` 65/75; eti minAge 18, maxAge 29, minSalary 2000, maxSalary 7500, maxIncentive 1500); ETI band split inline 4500 and factor 0.375 in `calculateEti`; age 16-100 inline in `calculatePayroll`.
files: `web/src/utils/taxEngine.ts`
tests: `web/src/utils/taxEngine.test.ts`
gotchas: used only by the seed run, importer ID check and age calc; real runs go through the API. Must match `api/app/tax_tables/2026_27.json` by hand. `calculatePayroll` subtracts ETI from `totalEmployerCost` (API does not). `calculateEti` comment says 75% below R4500 but code uses 0.375; tests: (4000,23) -> 1500, (5500,24) -> 1000, out of age/salary range -> 0.

## F16 Map checker
does: checks every backticked path/symbol here exists and every source file is mapped.
entry: `scripts/check_feature_map.py` (`python scripts/check_feature_map.py --strict`)

Repo files that are not code: `README.md`, `api/README.md` (endpoint examples), `.github/workflows/ci.yml` (ruff + no-skip grep + pytest; fails on any skip/xfail in `api/tests/`), `.gitattributes` (marks web/ as vendored for language stats only), `.gitignore`, `api/.gitignore`, `web/package-lock.json`, `AGENTS.md`, `CLAUDE.md`.
