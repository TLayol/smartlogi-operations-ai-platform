# SmartLogi Logistics Operations Platform (Stage 1 Web Edition)

## Product Overview
SmartLogi is a single-company Vietnamese domestic logistics operations web platform covering three core operational lines:
1. **Domestic Freight Transportation (`TRANSPORT`)** — single-pickup, single-delivery dedicated trips with fleet dispatch and electronic POD.
2. **Self-Drive Commercial Vehicle Rental (`RENTAL`)** — fixed-window vehicle allocation sharing one unified fleet calendar with freight trips (`BR-07..BR-09`).
3. **Short-Term Transshipment Warehouse (`WAREHOUSE`)** — lot-and-line-item inventory tracking by fixed count units (`KIEN`, `THUNG`, `PALLET` — `BR-10..BR-12`).

## Audience & Surfaces
- **Public Website (`/` — Persuade & Read mode):** Prospective B2B and individual Vietnamese shippers seeking service scope, reference capacity, quote submission (`PUB-02`), token-based order progress tracking (`PUB-04`), and active public policies (`POL-COM-001`, `POL-PUB-001/002`, `FAQ-*`). Must work cleanly down to 390px mobile.
- **Internal Operations Portal (`/portal/*` — Operate mode):** Six internal staff roles (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`) performing high-precision operational workflows at 1366×768+ desktop viewports. Strict backend RBAC, tabular financial VND figures, immutable audit logs, and zero speculative automation.

## Brand & Design Principles
- **Industrial Reliability:** Calm, structured, unmistakable Vietnamese operational typography and maritime-steel clarity. Never flashy SaaS gradients or decorative clutter.
- **Truthful Operations:** Reference capacity/rates are clearly distinguished from locked quotes; status badges carry strict semantic meaning; every financial figure uses aligned tabular numerals (`VND`, `Asia/Ho_Chi_Minh`).
- **Accessibility & Craft:** Minimum WCAG AA 4.5:1 contrast on every surface, logical heading outlines (`h1 → h2 → h3`), comfortable 65–75ch reading measure on policies and prose, and full keyboard focus visibility.
