// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import { formatMoney, getLocale, setDefaultCurrency, tr } from "web-shared";
import type { Card } from "./types";

// Every amount on the Swisscard sites is in Swiss francs.
setDefaultCurrency("CHF");

/** The annual fee as the card tile shows it: "No annual fee", "CHF 220 per year", or "See card page". */
export function annualFee(card: Card): string {
  if (card.price === 0) return tr("No annual fee");
  if (card.price == null) return tr("Annual fee: see card page");
  return tr("{fee} per year", { fee: formatMoney(card.price, card.currency ?? "CHF") });
}

/** The card's own page in the interface language, else the English one. */
export function cardPage(card: Card): string | undefined {
  const attrs = card.attributes ?? {};
  return (getLocale() === "de" ? attrs.page_de : undefined) ?? attrs.page_en ?? attrs.page_de;
}

/** The card's site, for the link label: "americanexpress.ch". */
export function siteOf(url: string | undefined): string {
  if (!url) return "";
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}
