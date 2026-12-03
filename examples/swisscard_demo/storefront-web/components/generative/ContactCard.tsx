// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import { tr } from "web-shared";
import type { ContactPayload } from "@/lib/types";

function PhoneIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
      <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2" />
    </svg>
  );
}

/** present_contact: an official contact card, authored on the server. The blocking line is urgent and red. */
export default function ContactCard({ payload }: { payload: ContactPayload }) {
  const urgent = Boolean(payload.urgent);
  const tel = payload.phone ? `tel:${payload.phone.replace(/[^+\d]/g, "")}` : null;
  return (
    <section
      className={`border-l-4 p-4 ${urgent ? "border-(--danger) bg-(--danger-soft)" : "border-(--accent) bg-(--well)"}`}
      aria-label={payload.title}
    >
      <div className={`text-[12px] font-bold uppercase tracking-[0.08em] ${urgent ? "text-(--danger)" : "text-(--ink-soft)"}`}>
        {urgent ? tr("Urgent") : tr("Contact")}
      </div>
      <h3 className="font-heading mt-1 text-[19px] font-bold leading-snug text-(--navy)">{payload.title}</h3>
      {payload.phone && tel ? (
        <a
          href={tel}
          className={`mt-3 flex items-center gap-3 px-4 py-3 text-white transition ${urgent ? "bg-(--danger) hover:brightness-110" : "bg-(--accent) hover:bg-(--accent-strong)"}`}
        >
          <PhoneIcon />
          <span className="flex flex-col">
            <span className="text-[22px] font-bold leading-tight tracking-[0.01em] tabular-nums">{payload.phone}</span>
            {payload.hours ? <span className="text-[13px] opacity-90">{payload.hours}</span> : null}
          </span>
        </a>
      ) : null}
      {payload.note ? <p className="mt-3 text-[14.5px] font-semibold text-(--ink)">{payload.note}</p> : null}
      {payload.lines?.length ? (
        <ul className="mt-3 flex flex-col gap-1.5 text-[14.5px] leading-snug text-(--ink)">
          {payload.lines.map((line) => (
            <li key={line} className="grid grid-cols-[14px_1fr] gap-1.5">
              <span aria-hidden className="text-(--ink-soft)">
                ›
              </span>
              <span>{line}</span>
            </li>
          ))}
        </ul>
      ) : null}
      {payload.link || payload.app_link ? (
        <div className="mt-3.5 flex flex-wrap gap-2">
          {payload.app_link ? (
            <a href={payload.app_link.url} target="_blank" rel="noopener noreferrer" className="btn-outline">
              {payload.app_link.label}
            </a>
          ) : null}
          {payload.link ? (
            <a href={payload.link.url} target="_blank" rel="noopener noreferrer" className="btn-outline">
              {payload.link.label}
            </a>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
