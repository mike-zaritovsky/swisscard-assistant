// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

/** Mirrors shopping_agent/types.py and the Swisscard components in api/presentation.py. */

/** A card from data/cards.json. `price` is the annual fee in CHF; absent when the website states none. */
export interface Card {
  product_id: string;
  title: string;
  brand?: string | null;
  price?: number | null;
  currency?: string;
  image_url?: string | null;
  category?: string | null;
  labels?: string[];
  /** network, annual_fee, bonus_program, insurance, page_en, page_de, … */
  attributes?: Record<string, string>;
  short_description?: string | null;
}

export interface CardDetails extends Card {
  long_description?: string | null;
  specs?: Record<string, string>;
}

// --- Presentation payloads, as streamed after server enrichment ---

export interface ProductsPayload {
  title?: string;
  layout?: "carousel" | "grid" | "list";
  items: { product: Card; reason?: string | null }[];
}

export interface ComparisonPayload {
  title?: string;
  entries: {
    product_id: string;
    product: Card;
    pros?: string[];
    cons?: string[];
    best_for?: string | null;
  }[];
  dimensions?: string[];
  recommended_product_id?: string | null;
}

export interface PlanPayload {
  title: string;
  intro?: string;
  steps: { label: string; detail?: string | null; products: Card[] }[];
}

export interface GuidePayload {
  title: string;
  sections: { heading: string; body: string }[];
  related_products?: Card[];
  sources?: string[];
}

export interface SourcesPayload {
  sources: { url: string; title: string; site?: string }[];
}

export interface ContactPayload {
  topic: "card_blocking" | "customer_service" | "app_support" | "merchants";
  phone?: string | null;
  urgent?: boolean;
  title: string;
  hours?: string | null;
  lines?: string[];
  link?: { label: string; url: string };
  app_link?: { label: string; url: string };
  note?: string;
}
