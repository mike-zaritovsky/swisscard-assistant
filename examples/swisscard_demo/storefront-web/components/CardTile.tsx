// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

"use client";

import { tr } from "web-shared";
import { annualFee, cardPage, siteOf } from "@/lib/cards";
import type { Card } from "@/lib/types";

/** The card's picture as the Swisscard sites show it; a plain card shape when there is none. */
export function CardImage({ card, className = "" }: { card: Card; className?: string }) {
  if (card.image_url) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={card.image_url} alt={card.title} className={`object-contain ${className}`} />;
  }
  return (
    <div className={`grid place-items-center bg-(--well) ${className}`} aria-hidden>
      <div className="aspect-[8/5] w-3/4 rounded-[6px] bg-linear-to-br from-(--navy) to-(--accent) opacity-80" />
    </div>
  );
}

/** Opens the card's own page (where the application is) in a new tab. */
export function CardLink({ card, className = "" }: { card: Card; className?: string }) {
  const href = cardPage(card);
  if (!href) return null;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={`btn-outline inline-flex items-center justify-center gap-1.5 ${className}`}
      title={siteOf(href)}
    >
      {tr("View card")}
      <span aria-hidden>→</span>
    </a>
  );
}

export default function CardTile({ card, reason }: { card: Card; reason?: string | null }) {
  const labels = (card.labels ?? []).slice(0, 3);
  return (
    <article className="flex w-[248px] shrink-0 snap-start flex-col border border-(--line) bg-(--card) sm:w-auto">
      <div className="bg-(--well) px-6 py-4">
        <CardImage card={card} className="mx-auto h-[118px] w-full" />
      </div>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="text-[12px] font-semibold uppercase tracking-[0.06em] text-(--ink-soft)">{card.brand}</div>
        <h4 className="font-heading text-[17px] font-bold leading-snug text-(--navy)">{tr(card.title)}</h4>
        <div className="text-[14px] font-semibold text-(--ink)">{annualFee(card)}</div>
        {reason ? (
          <p className="border-l-[3px] border-(--accent) pl-2.5 text-[14px] leading-snug text-(--ink)">{reason}</p>
        ) : card.short_description ? (
          <p className="line-clamp-3 text-[14px] leading-snug text-(--ink-2)">{card.short_description}</p>
        ) : null}
        {labels.length ? (
          <div className="flex flex-wrap gap-1.5">
            {labels.map((label) => (
              <span key={label} className="bg-(--accent-soft) px-2 py-0.5 text-[12px] text-(--accent-ink)">
                {tr(label)}
              </span>
            ))}
          </div>
        ) : null}
        <div className="mt-auto pt-2">
          <CardLink card={card} className="w-full" />
        </div>
      </div>
    </article>
  );
}
