// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

/** One entry per presentation tool the Swisscard assistant has. */

import { type GenerativeBlockProps, UnknownBlock } from "web-shared";
import type { ComparisonPayload, ContactPayload, GuidePayload, PlanPayload, ProductsPayload, SourcesPayload } from "@/lib/types";
import CardList from "./CardList";
import ComparisonGrid from "./ComparisonGrid";
import ContactCard from "./ContactCard";
import GuideCard, { PlanCard } from "./GuideCard";
import Sources from "./Sources";

export default function GenerativeBlock({ block, status }: GenerativeBlockProps) {
  const partial = status !== "final";
  switch (block.component) {
    case "products":
      return <CardList payload={block.payload as ProductsPayload} partial={partial} />;
    case "comparison":
      return <ComparisonGrid payload={block.payload as ComparisonPayload} partial={partial} />;
    case "guide":
      return partial ? null : <GuideCard payload={block.payload as GuidePayload} />;
    case "plan":
      return partial ? null : <PlanCard payload={block.payload as PlanPayload} />;
    case "sources":
      return partial ? null : <Sources payload={block.payload as SourcesPayload} />;
    case "contact":
      return partial ? null : <ContactCard payload={block.payload as ContactPayload} />;
    default:
      return partial ? null : <UnknownBlock component={block.component} />;
  }
}
