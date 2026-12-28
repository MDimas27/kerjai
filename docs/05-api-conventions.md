# 05 — API Conventions

> Basis: ARD v1.1 §11 + PRD §3/§9. Bagian bertanda `[PROPOSAL-ADR]` belum dikunci — finalisasi lewat ADR sebelum implementasi; sampai saat itu diikuti sebagai konvensi default.

## 1. Prinsip umum

- REST/JSON, base path `/api/v1`, OpenAPI di-generate FastAPI (sumber kebenaran kontrak).
- Resource ID = UUID internal; nomor dokumen bisnis terpisah (INV-07).
- Timestamp ISO 8601 UTC; render sesuai timezone workspace (INV-01).
- Uang + currency eksplisit di payload (INV-02).
- Setiap endpoint melakukan otorisasi server-side (INV-25/26) — tidak ada trust dari client.
- Command endpoint eksplisit untuk transisi state; tidak ada endpoint update-status generik (INV-11).

## 2. Header wajib

| Header | Wajib pada | Fungsi |
|---|---|---|
| `Idempotency-Key` | Semua command posting/retry-sensitive (submit/approve/post/pay/allocate/import) | Mencegah duplikasi (INV-06); server simpan key + hash payload dalam window `[PROPOSAL-ADR: 24 jam]` |
| `X-Correlation-ID` | Semua request | Propagasi ke log, job, audit (FR-100; observability PRD §7.6); server buat bila tidak ada |
| `If-Match` | PATCH record editable | Optimistic concurrency (ETag/version) |

## 3. Endpoint pattern

```text
GET    /api/v1/{module}/{resources}          list (pagination + filter + sort)
POST   /api/v1/{module}/{resources}          create (draft)
GET    /api/v1/{module}/{resources}/{id}     detail
PATCH  /api/v1/{module}/{resources}/{id}     edit (hanya status Draft)
POST   /api/v1/{module}/{resources}/{id}/{command}   transisi state eksplisit
```

Command endpoint per transaksi (contoh Sales Order):

```text
POST /api/v1/sales/orders/{id}/submit
POST /api/v1/sales/orders/{id}/approve
POST /api/v1/sales/orders/{id}/reject        # body: reason (wajib)
POST /api/v1/sales/orders/{id}/request-revision
POST /api/v1/sales/orders/{id}/convert-to-delivery   # bila capability aktif
```

Transaksi posted: tidak ada PATCH/DELETE; koreksi via endpoint reversal/adjustment yang memerlukan reason + permission + audit (INV-03).

## 4. Pagination, filter, sort `[PROPOSAL-ADR]`

- List: `?page=1&page_size=25` (default 25, max 100) + cursor `?cursor=` untuk stream besar (ledger, audit).
- Filter konsisten: `?date_from=&date_to=&status=&company_id=&branch_id=&owner_id=`; setiap response list memuat echo filter yang diterapkan.
- Sort: `?sort=-created_at` (prefix `-` = desc); whitelist field sortable per resource.
- Response envelope list:

```json
{
  "data": [ ... ],
  "meta": { "page": 1, "page_size": 25, "total": 0, "filters_applied": {}, "as_of": "2026-12-27T00:00:00Z" }
}
```

## 5. Error envelope `[PROPOSAL-ADR]`

```json
{
  "error": {
    "code": "VALIDATION_FAILED | PERMISSION_DENIED | TENANT_SCOPE_VIOLATION | IDEMPOTENCY_CONFLICT | STATE_TRANSITION_INVALID | INSUFFICIENT_STOCK | UNMATCHED_INVOICE | ...",
    "message": "pesan manusiawi (Bahasa Indonesia untuk user-facing)",
    "details": [ { "field": "lines[0].quantity", "issue": "melebihi remaining_quantity" } ],
    "correlation_id": "…"
  }
}
```

Aturan: `PERMISSION_DENIED` tidak boleh membocorkan keberadaan/isi record; error domain menyebut field/aturan yang gagal (Sitemap §10.3).

## 6. Kontrak AI (`/api/v1/ai`)

```text
POST /api/v1/ai/conversations
POST /api/v1/ai/conversations/{id}/messages
GET  /api/v1/ai/conversations/{id}
GET  /api/v1/ai/messages/{id}/evidence
POST /api/v1/ai/drafts/{id}/confirm          # draft → alur ERP normal
```

Response message memuat payload kanonik PRD §9.5 / ARD §8.8:

`answer_text`, `answer_type` (fact|inference|recommendation), `metric_refs`, `record_refs`, `document_refs`, `filters`, `period`, `as_of`, `data_freshness`, `limitations`, `model_provider`, `policy_decision`, `usage_cost`, + `abstention_reason` bila abstain.

Batas: tidak ada endpoint AI yang menerima SQL/prompt bebas menuju DB; semua jawaban angka via metric/report service (INV-18/19); evidence dapat di-GET terpisah untuk audit.

## 7. Aturan audit & idempotency pada API

- Setiap command state-changing: audit event commit bersama transaksi (FR-100; ARD §6.4).
- Idempotency conflict → `409 IDEMPOTENCY_CONFLICT` dengan reference ke request asli.
- Retry-safe: client boleh retry POST idempotent; server menjamin efek tunggal (US-011 AC-5).
- Bukti dokumen/payment disimpan sebagai attachment terkait (Sitemap Flow D).

## 8. Versioning & compatibility

- Breaking change = versi baru (`/api/v2`) + deprecation window `[PROPOSAL-ADR: ≥1 release]`.
- Additive (field baru nullable) boleh dalam versi yang sama; client wajib toleran terhadap field tak dikenal.
- OpenAPI snapshot per release disimpan `docs/api/`.

## 9. Checklist endpoint baru (untuk plan/review ECC)

- [ ] Otorisasi + scope di dependency/permission layer, bukan di handler ad-hoc.
- [ ] Idempotency-Key di-hormati untuk command.
- [ ] X-Correlation-ID di-propagate ke log/audit/job.
- [ ] Validasi Pydantic v2 + domain invariant di service layer (bukan hanya schema).
- [ ] Audit event untuk mutasi sensitif.
- [ ] Error envelope + kode domain, tanpa bocor data.
- [ ] Test: happy path, permission denied (lintas role & tenant), idempotent double-submit, state transition invalid.
