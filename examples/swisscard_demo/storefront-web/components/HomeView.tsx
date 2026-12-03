// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

"use client";

import { tr, useStoreFrame } from "web-shared";

/** The example questions from the use cases, grouped as the website groups its topics. */
const GROUPS: { title: string; questions: string[] }[] = [
  {
    title: "Cards and features",
    questions: [
      "Which credit card is right for everyday payments?",
      "Which insurance is included with my credit card?",
      "Can I pay with my smartphone or smartwatch?",
      "What is Click to Pay?",
    ],
  },
  {
    title: "Service",
    questions: [
      "My card was stolen. What do I do?",
      "How can I pay my card statement?",
      "Can I receive my statement in e-banking?",
      "How do I register for the Swisscard app?",
      "I got an SMS asking me to confirm my card details. Is that from Swisscard?",
    ],
  },
  {
    title: "About Swisscard",
    questions: ["Who is behind Swisscard?", "How can my shop accept American Express?"],
  },
];

export default function HomeView() {
  const { ask, chat } = useStoreFrame();
  const disabled = !chat || chat.busy || !chat.ready;
  return (
    <div className="flex flex-col gap-6 pt-2">
      <div className="ac-reveal">
        <h1 className="font-heading text-[30px] font-bold leading-tight text-(--navy)">{tr("How can we help?")}</h1>
        <p className="mt-2 max-w-[60ch] text-[16px] leading-relaxed text-(--ink)">
          {tr("Ask a question in your own words. The answer comes from the Swisscard websites, with links to the pages it is based on.")}
        </p>
      </div>
      {GROUPS.map((group, g) => (
        <section key={group.title} className="ac-reveal" style={{ animationDelay: `${80 + g * 60}ms` }}>
          <h2 className="mb-2 text-[12.5px] font-bold uppercase tracking-[0.08em] text-(--ink-soft)">{tr(group.title)}</h2>
          <div className="grid gap-2 sm:grid-cols-2">
            {group.questions.map((question) => (
              <button
                key={question}
                type="button"
                disabled={disabled}
                onClick={() => ask(tr(question))}
                className="group flex items-center justify-between gap-3 border border-(--line) bg-(--card) px-4 py-3 text-left text-[15px] leading-snug text-(--ink) transition hover:border-(--accent) hover:text-(--accent-strong) disabled:opacity-50"
              >
                <span>{tr(question)}</span>
                <span aria-hidden className="text-(--accent) transition group-hover:translate-x-0.5">
                  →
                </span>
              </button>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
