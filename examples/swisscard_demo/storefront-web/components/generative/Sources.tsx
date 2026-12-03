// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import { tr } from "web-shared";
import type { SourcesPayload } from "@/lib/types";

/** present_sources: the pages the answer is based on, so the visitor can check it and read on. */
export default function Sources({ payload }: { payload: SourcesPayload }) {
  const sources = payload.sources ?? [];
  if (!sources.length) return null;
  return (
    <section aria-label={tr("Sources")} className="border-t border-(--line) pt-3">
      <div className="mb-2 text-[12px] font-bold uppercase tracking-[0.08em] text-(--ink-soft)">{tr("Sources")}</div>
      <ol className="flex flex-col gap-1.5">
        {sources.map((source, index) => (
          <li key={source.url}>
            <a
              href={source.url}
              target="_blank"
              rel="noopener noreferrer"
              className="group flex items-start gap-2.5 text-[14px] leading-snug"
            >
              <span className="mt-px grid h-[20px] min-w-[20px] place-items-center bg-(--accent-soft) text-[11.5px] font-bold text-(--accent-ink)">
                {index + 1}
              </span>
              <span className="min-w-0">
                <span className="text-(--link) underline-offset-2 group-hover:underline">{source.title}</span>
                {source.site ? <span className="ml-1.5 text-[12.5px] text-(--ink-soft)">{source.site}</span> : null}
              </span>
            </a>
          </li>
        ))}
      </ol>
    </section>
  );
}
