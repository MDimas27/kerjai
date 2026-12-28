---
name: "KERJAI Operating Standard"
description: "Calm, trustworthy, neutral-light enterprise SaaS design system for KERJAI — Hybrid AI Smart Office & Agentic Operating System."
---

## Overview

KERJAI is an opinionated Hybrid AI Smart Office & Agentic Operating System built for Indonesian small-to-medium enterprises across distribution, services, trade, and light manufacturing. Its interface must feel calm, structured, and dependable for non-technical office staff, managers, and business owners.

The visual language follows a **Corporate / Modern** direction with disciplined **Minimalism**: neutral light surfaces, clear typographic hierarchy, restrained cobalt-slate accents, and predictable operational patterns. It deliberately avoids sci-fi aesthetics, decorative gradients, dense legacy ERP clutter, or chatbot-only navigation.

## Colors

The palette pairs a deep, authoritative **Corporate Cobalt-Slate** (`#003661` / `#1B4D7E`) primary with cool neutral surfaces (`#F9F9FE` to `#FFFFFF`) so operational tables, approval cards, and AI summaries remain legible for long work sessions. Status hues (`success`, `warning`, `error`, `info`) are strictly reserved for operational states and always paired with text labels and icons—never used as decoration or as the sole status indicator.

```yaml
colors:
  success: "#146C2E"
  on-success: "#FFFFFF"
  success-container: "#DCFCE7"
  on-success-container: "#0F5122"
  warning: "#854D0E"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#713F12"
  info: "#0369A1"
  on-info: "#FFFFFF"
  info-container: "#E0F2FE"
  on-info-container: "#075985"
  light:
    primary: "#003661"
    on-primary: "#FFFFFF"
    primary-container: "#D2E4FF"
    on-primary-container: "#001C37"
    secondary: "#505F75"
    on-secondary: "#FFFFFF"
    secondary-container: "#D4E4FD"
    on-secondary-container: "#223145"
    tertiary: "#4F2C00"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FFDCBD"
    on-tertiary-container: "#2C1600"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#93000A"
    background: "#F9F9FE"
    on-background: "#1A1C1F"
    surface: "#F9F9FE"
    surface-dim: "#D9DADE"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F3F3F8"
    surface-container: "#EDEDF2"
    surface-container-high: "#E8E8EC"
    surface-container-highest: "#E2E2E7"
    on-surface: "#1A1C1F"
    surface-variant: "#DEE2EC"
    on-surface-variant: "#42474F"
    outline: "#727780"
    outline-variant: "#C2C7D0"
    inverse-surface: "#2F3034"
    inverse-on-surface: "#F0F0F5"
    inverse-primary: "#A1C9FF"
  dark:
    primary: "#A1C9FF"
    on-primary: "#00325A"
    primary-container: "#1B4D7E"
    on-primary-container: "#D2E4FF"
    secondary: "#B8C8E0"
    on-secondary: "#223145"
    secondary-container: "#3B4A5E"
    on-secondary-container: "#D4E4FD"
    tertiary: "#FDB972"
    on-tertiary: "#492900"
    tertiary-container: "#6F4000"
    on-tertiary-container: "#FFDCBD"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#111317"
    on-background: "#E2E2E7"
    surface: "#111317"
    surface-dim: "#111317"
    surface-bright: "#37393D"
    surface-container-lowest: "#0C0E12"
    surface-container-low: "#1A1C1F"
    surface-container: "#1E2023"
    surface-container-high: "#282A2E"
    surface-container-highest: "#333538"
    on-surface: "#E2E2E7"
    surface-variant: "#42474F"
    on-surface-variant: "#C2C7D0"
    outline: "#8C919A"
    outline-variant: "#42474F"
    inverse-surface: "#E2E2E7"
    inverse-on-surface: "#2F3034"
    inverse-primary: "#336093"
```

## Typography

A three-role sans-and-mono system balances approachable authority with high data legibility. **Mulish** gives section headings and KPI figures clean geometric clarity, **Instrument Sans** keeps dense operational tables, forms, and Bahasa Indonesia copy effortless to scan, and **Spline Sans Mono** renders reference IDs (`REQ-2026-000123`), timestamps, policy versions, and financial amounts with `tabular-nums` alignment.

```yaml
typography:
  display-lg:
    fontFamily: "Mulish"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Mulish"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Mulish"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Mulish"
    fontSize: 22px
    fontWeight: 700
    lineHeight: 28px
    letterSpacing: -0.15px
  headline-sm:
    fontFamily: "Mulish"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-sm:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0.1px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-md:
    fontFamily: "Spline Sans Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
  mono-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0px
```

## Layout & Spacing

KERJAI uses a **Desktop-First Responsive App Shell** (`1280px`–`1440px` desktop baseline) with a persistent 240px left navigation sidebar, a 64px workspace identity header, and a fluid main content canvas constrained to comfortable reading and table widths. On tablet and mobile viewports, the sidebar collapses into a slide-over drawer while critical flows (Approvals, Work Inbox) stack into single-column cards. Spacing follows a strict 4px/8px grid.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy relies on **tonal surface layering and subtle 1px structural borders** (`outline-variant`) rather than heavy drop shadows. The app shell sits on `surface-container-low` (`#F3F3F8`), while primary cards, tables, and action panels sit on `surface-container-lowest` (`#FFFFFF`) with crisp `outline-variant` hairlines. Modals and confirmation dialogs use a soft ambient shadow and scrim to isolate high-consequence decisions such as approvals and AI action confirmations.

## Shapes

Corners are disciplined and structured—soft enough to feel modern and approachable, yet crisp enough for enterprise tables and forms. Nested elements step their radius down cleanly (`lg` card → `md` inner container → `DEFAULT` button/input).

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 10px
  lg: 12px
  xl: 16px
  full: 9999px
```

## Motion & Micro-interaction

Motion is brisk, functional, and understated. Hover and focus transitions respond immediately (`100ms`), while drawers, modals, and confirmation cards enter smoothly (`220ms`) and exit quickly (`150ms`). Nothing loops or bounces decoratively, and `prefers-reduced-motion` is respected.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Language & Tone:** Bahasa Indonesia is the primary interface language. Copy is calm, direct, accountable, and free of hype or technical jargon.
- **Capitalisation:** Sentence case for headings, form labels, and table headers; clear verb-first action labels (e.g., *Buat Pengajuan*, *Setujui Permintaan*, *Minta Revisi*, *Kirim Pengajuan*) rather than generic *Submit* or *OK*.
- **AI Transparency:** Every AI-generated summary or draft is explicitly labeled (*Ringkasan AI*) with source links, and data-mutating AI actions always require human confirmation.
- **Numbers & Dates:** Use Indonesian formatting (`Rp 12.500.000`, `22 Des 2026, 09:30 WIB`) with `tabular-nums` on all figures and timestamps.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`

## Do's and Don'ts

- **Do** keep persistent sidebar navigation + workspace header across all operational screens so users always see their active workspace identity.
- **Do** pair every status color with an icon and clear Indonesian text label (`Menunggu Persetujuan`, `Perlu Revisi`, `Disetujui`, `Ditolak`).
- **Do** clearly label demo/sample data when used in mockups.
- **Don't** use neon glow, heavy multi-stop gradients, glassmorphism, or sci-fi dashboard styling.
- **Don't** design a chatbot-only interface; AI Assistant is one module alongside structured operational views.
- **Don't** invent features outside the PRD (no custom ERP modules, no arbitrary AI-generated HTML, no bypassing backend approval/policy controls).
