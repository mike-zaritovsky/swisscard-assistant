// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import type { GuidePayload, PlanPayload } from "@/lib/types";
import CardTile from "../CardTile";

/** present_guide: steps or short sections, numbered when they read as steps. */
export default function GuideCard({ payload }: { payload: GuidePayload }) {
  const sections = payload.sections ?? [];
  return (
    <section className="border border-(--line) bg-(--card) p-4">
      <h3 className="font-heading text-[18px] font-bold text-(--navy)">{payload.title}</h3>
      <ol className="mt-3 flex flex-col gap-3">
        {sections.map((section, index) => (
          <li key={index} className="grid grid-cols-[28px_1fr] gap-3">
            <span className="grid h-7 w-7 place-items-center bg-(--accent) text-[13px] font-bold text-white">{index + 1}</span>
            <div>
              <div className="text-[15px] font-bold text-(--navy)">{section.heading.replace(/^\d+[.)]\s*/, "")}</div>
              <p className="mt-0.5 text-[14.5px] leading-relaxed text-(--ink)">{section.body}</p>
            </div>
          </li>
        ))}
      </ol>
      {payload.related_products?.length ? (
        <div className="panel-scroll mt-4 flex gap-3 overflow-x-auto border-t border-(--line) pt-4">
          {payload.related_products.map((card) => (
            <CardTile key={card.product_id} card={card} />
          ))}
        </div>
      ) : null}
    </section>
  );
}

/** present_plan, which this assistant rarely needs: steps with the cards attached. */
export function PlanCard({ payload }: { payload: PlanPayload }) {
  return (
    <GuideCard
      payload={{
        title: payload.title,
        sections: (payload.steps ?? []).map((step) => ({ heading: step.label, body: step.detail ?? "" })),
        related_products: (payload.steps ?? []).flatMap((step) => step.products ?? []),
      }}
    />
  );
}
