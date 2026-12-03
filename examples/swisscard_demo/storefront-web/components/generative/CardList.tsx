// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import type { ProductsPayload } from "@/lib/types";
import CardTile from "../CardTile";

/** present_products: the recommended cards, best fit first. Scrolls sideways in the narrow panel. */
export default function CardList({ payload, partial }: { payload: ProductsPayload; partial?: boolean }) {
  const items = payload.items ?? [];
  return (
    <section>
      {payload.title ? <h3 className="font-heading mb-2.5 text-[18px] font-bold text-(--navy)">{payload.title}</h3> : null}
      <div className="panel-scroll -mx-1 flex snap-x gap-3 overflow-x-auto px-1 pb-2 sm:grid sm:grid-cols-2 sm:overflow-visible">
        {items.map((item) => (
          <CardTile key={item.product.product_id} card={item.product} reason={item.reason} />
        ))}
        {partial ? <div className="ac-skeleton h-[360px] w-[248px] shrink-0 sm:w-auto" /> : null}
      </div>
    </section>
  );
}
