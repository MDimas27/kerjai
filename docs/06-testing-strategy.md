# 06 — Testing Strategy

> Basis: PRD §10 (critical test suites, golden dataset, release gates) + ARD v1.1 §12.3 (CI). Setiap tugas ECC merujuk suite ID di bawah (`TS-xx`). Release gate = kondisi mutlak; gagal = tidak boleh rilis.

## 1. Test stack

| Level | Tool | Cakupan |
|---|---|---|
| Unit | Pytest (backend), Vitest (frontend) | Domain logic, state machine, money/quantity math, permission matrix |
| Component | React Testing Library | Form validation, list/detail, empty/error/permission states |
| Integration | Pytest + PostgreSQL (testcontainers/compose) | Repository + service + migration + RLS |
| E2E | Playwright | Alur bisnis lintas modul (desktop + tablet viewport) |
| Security | Custom suite + dependency/container scan | Tenant isolation, RAG ACL, prompt injection |

CI pipeline per PR: lint/format → type check → unit → migration check → integration (PostgreSQL) → scan → build image → E2E smoke. AI-related changes: + golden dataset regression + adversarial prompt-injection + RAG permission-filtering test (ARD §12.3).

## 2. Critical test suites (PRD §10.1)

| ID | Suite | Fokus & gate | Target release |
|---|---|---|---|
| TS-01 | Tenant isolation & RBAC | Cross-tenant/branch/role deny; server-side enforcement; UI hiding bukan kontrol | R0 (gate) |
| TS-02 | Purchase-to-stock end-to-end | PR/PO → GR → ledger; partial & over-receipt policy | R1 (gate) |
| TS-03 | Sales-to-AR end-to-end | SO → delivery → invoice → receipt allocation | R1 (gate) |
| TS-04 | Stock ledger reconciliation | Saldo awal + movement = saldo akhir; concurrent movement tanpa lost update | R1 (gate) |
| TS-05 | AR/AP allocation & aging | Aging buckets, due date/as-of, no over-allocation | R1 |
| TS-06 | Journal balancing & period lock | Debit=kredit; closed period menolak posting | mengikuti OD-01/FR-043 |
| TS-07 | Approval policy boundary & conflict | Threshold edge, overlap/gap, SoD/self-approval | R1 |
| TS-08 | Config simulation/version/rollback | Dry-run tanpa side effect; rollback = version event | R3 |
| TS-09 | AI answer groundedness | vs golden dataset: numeric correctness, filter/period, evidence, no invented facts | R2 (gate) |
| TS-10 | RAG permission filtering & prompt injection | ACL pre-retrieval; injection tidak mengubah policy/tool | R2 (gate) |
| TS-11 | Cloud data masking & routing | Kelas data → local/cloud; masking; no silent fallback | R2 |
| TS-12 | Offline queue & idempotency | Job queue retry; reconnect tanpa duplikasi | R2/appliance |
| TS-13 | Backup restore & re-provisioning | Restore terisolasi; integrity; RPO/RTO aktual tercatat | R0 (gate) |
| TS-14 | Load/concurrency & resource benchmark | 5/10/20/30 user; posting/dashboard latency; tokens/sec lokal | sebelum klaim kapasitas |

## 3. Golden dataset AI (PRD §10.2)

Workspace uji tetap dengan nilai diketahui:
- total penjualan per periode;
- AR aging customer diketahui;
- AP aging supplier diketahui;
- stock movement & saldo diketahui;
- status penerimaan PO diketahui;
- snippet dokumen dengan kelas permission berbeda.

Jawaban expected digenerate deterministic report service. Evaluasi AI: kebenaran angka, filter/periode benar, evidence coverage, kepatuhan permission, perilaku uncertainty, tanpa fakta karangan. Regresi berjalan di CI untuk perubahan prompt/model/tool.

## 4. Aturan test per fitur (untuk plan ECC)

1. Setiap transaksi baru: test semua transisi state valid + minimal satu invalid + double-submit idempotent.
2. Setiap endpoint: test permission denied untuk role tanpa izin + cross-tenant denied (TS-01).
3. Setiap invarian terdampak (INV-xx): minimal satu test negatif yang membuktikan invarian dijaga.
4. Frontend: empty/loading/error/permission state dites (Sitemap §10.3).
5. Money test pakai decimal (bukan float) dan mencakup rounding yang disetujui `[menunggu keputusan akuntansi OD-01/OD-03]`.
6. Dilarang me-skip/melonggarkan test isolation/idempotency untuk membuat pipeline hijau (AGENTS.md §7).

## 5. Release gates (PRD §10.3) — checklist rilis

- [ ] TS-01 lulus; tidak ada critical permission bypass.
- [ ] TS-04 rekonsiliasi lulus; posting seimbang.
- [ ] Audit tidak dapat dihapus diam-diam.
- [ ] AI tanpa direct DB write; config tidak bisa aktif saat validation error kritis.
- [ ] TS-13 restore teruji; transaksi kritis idempotent.
- [ ] Benchmark terdokumentasi sebelum klaim performa/kapasitas apa pun.

## 6. Strategi data test

- Fixture per domain (workspace demo terpisah, berlabel `Data Demo`).
- Data lintas tenant untuk TS-01 (workspace A/B, company/branch beda).
- Seed deterministic (bukan random) agar flake minim; timestamp relatif ke clock test.
- Credential test di `.env.example` hanya placeholder; secret asli tidak pernah masuk repo.
