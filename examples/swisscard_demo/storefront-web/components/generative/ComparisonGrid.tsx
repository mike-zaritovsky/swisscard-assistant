// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import { tr } from "web-shared";
import { annualFee } from "@/lib/cards";
import type { ComparisonPayload } from "@/lib/types";
import { CardImage, CardLink } from "../CardTile";

function TermRow({ sign, text }: { sign: "+" | "−"; text: string }) {
  return (
    <div className="grid grid-cols-[1.1rem_1fr] text-[14px] leading-snug text-(--ink)">
      <span aria-hidden className={sign === "+" ? "font-bold text-(--accent)" : "text-(--ink-soft)"}>
        {sign}
      </span>
      <span>{text}</span>
    </div>
  );
}

/** present_comparison: two to four cards side by side, the recommended one outlined. */
export default function ComparisonGrid({ payload, partial }: { payload: ComparisonPayload; partial?: boolean }) {
  const entries = payload.entries ?? [];
  return (
    <section className="border border-(--line) bg-(--card) p-4">
      {payload.title ? <h3 className="font-heading mb-3 text-[18px] font-bold text-(--navy)">{payload.title}</h3> : null}
      <div className="grid gap-3 sm:grid-cols-2">
        {entries.map((entry) => {
          const recommended = payload.recommended_product_id === entry.product_id;
          return (
            <div
              key={entry.product_id}
              className={`flex flex-col gap-2.5 border p-3.5 ${recommended ? "border-2 border-(--accent)" : "border-(--line)"}`}
            >
              {recommended ? (
                <div className="-mt-1 text-[11.5px] font-bold uppercase tracking-[0.08em] text-(--accent)">{tr("Recommended")}</div>
              ) : null}
              <div className="flex items-center gap-3">
                <CardImage card={entry.product} className="h-12 w-[76px] shrink-0" />
                <div className="min-w-0">
                  <div className="font-heading text-[15px] font-bold leading-snug text-(--navy)">{tr(entry.product.title)}</div>
                  <div className="text-[13px] text-(--ink-2)">{annualFee(entry.product)}</div>
                </div>
              </div>
              {entry.best_for ? (
                <div className="bg-(--well) px-2.5 py-1.5 text-[13px] text-(--ink)">
                  <span className="font-semibold">{tr("Best for:")}</span> {entry.best_for}
                </div>
              ) : null}
              <div className="flex flex-col gap-1">
                {(entry.pros ?? []).map((pro) => (
                  <TermRow key={pro} sign="+" text={pro} />
                ))}
                {(entry.cons ?? []).map((con) => (
                  <TermRow key={con} sign="−" text={con} />
                ))}
              </div>
              <div className="mt-auto pt-1">
                <CardLink card={entry.product} className="w-full" />
              </div>
            </div>
          );
        })}
        {partial ? <div className="ac-skeleton h-48" /> : null}
      </div>
      {payload.dimensions?.length ? (
        <p className="mt-3 text-[12.5px] text-(--ink-soft)">
          {tr("Compared on:")} {payload.dimensions.join(" · ")}
        </p>
      ) : null}
    </section>
  );
}
