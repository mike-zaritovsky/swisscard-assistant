// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

"use client";

import { type Locale, setLocale, useLocale } from "web-shared";

const OPTIONS: { id: Locale; label: string; name: string }[] = [
  { id: "de", label: "DE", name: "Deutsch" },
  { id: "en", label: "EN", name: "English" },
];

/** DE | EN, as the site's own language menu; the assistant answers in the chosen language from the next message. */
export default function LanguageSwitch() {
  const locale = useLocale();
  return (
    <div role="radiogroup" aria-label="Language / Sprache" className="flex items-center text-[13px] font-bold">
      {OPTIONS.map((option, index) => (
        <span key={option.id} className="flex items-center">
          {index ? <span className="px-1 text-(--line-strong)">|</span> : null}
          <button
            type="button"
            role="radio"
            aria-checked={locale === option.id}
            title={option.name}
            onClick={() => setLocale(option.id)}
            className={`px-1 py-1 transition-colors ${locale === option.id ? "text-(--navy) underline decoration-2 underline-offset-4" : "text-(--ink-soft) hover:text-(--navy)"}`}
          >
            {option.label}
          </button>
        </span>
      ))}
    </div>
  );
}
