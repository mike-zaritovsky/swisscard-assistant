// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

"use client";

import { useMemo } from "react";
import { type AgentTurn, ActivityLine, Chat as ChatPage, tr } from "web-shared";
import { Composer } from "web-shared/Composer";
import { FrameContext } from "web-shared/storefront/frame";
import GenerativeBlock from "./generative";
import HomeView from "./HomeView";
import LanguageSwitch from "./LanguageSwitch";

const ASSISTANT = "Swisscard AI Assistant";
const WIDE = new Set(["comparison", "products"]);

function Spark({ size = 18 }: { size?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} fill="currentColor" aria-hidden>
      <path d="M10 2.5l1.9 5.6 5.6 1.9-5.6 1.9L10 17.5l-1.9-5.6L2.5 10l5.6-1.9z" />
      <path d="M18.5 13.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z" />
    </svg>
  );
}

/**
 * The assistant as the swisscard.ch side panel shows it: the brand bar, the conversation (the
 * home until the first message), and the composer with the scope note under it.
 */
export default function AssistantShell({ chat, onNewChat }: { chat: AgentTurn; onNewChat: () => void }) {
  const frame = useMemo(
    () => ({ chat, assistantName: ASSISTANT, ask: (text: string) => void chat.send(text), closePanel: () => {} }),
    [chat],
  );
  return (
    <FrameContext.Provider value={frame}>
      <div className="flex h-dvh flex-col bg-(--ground) text-(--ink)">
        <header className="flex h-[64px] shrink-0 items-center gap-3 border-b border-(--line) bg-(--chrome) px-4 sm:px-6">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/swisscard-logo.svg" alt="Swisscard" className="h-[26px] w-auto" />
          <span className="flex items-center gap-1.5 border-l border-(--line) pl-3 text-[14px] font-semibold text-(--navy)">
            <span className="text-(--accent)">
              <Spark size={16} />
            </span>
            {tr("AI Assistant")}
          </span>
          <div className="ml-auto flex items-center gap-2">
            {chat.items.length ? (
              <button type="button" onClick={onNewChat} className="btn-ghost" title={tr("Start a new conversation")}>
                {tr("New chat")}
              </button>
            ) : null}
            <LanguageSwitch />
          </div>
        </header>

        <main className="min-h-0 flex-1">
          <ChatPage
            chat={chat}
            home={<HomeView />}
            wide={WIDE}
            renderPending={(item) => <ActivityLine item={item} />}
            renderBlock={(segment) => <GenerativeBlock block={segment.block} status={segment.status} />}
          />
        </main>

        <div className="relative shrink-0 bg-(--ground) px-4 pb-3 pt-2 sm:px-6">
          <div aria-hidden className="pointer-events-none absolute inset-x-0 -top-6 h-6 bg-linear-to-b from-transparent to-(--ground)" />
          <Composer
            send={(text) => void chat.send(text)}
            ready={chat.ready}
            busy={chat.busy}
            label={tr("Message the Swisscard AI Assistant")}
            placeholder={tr("Ask about cards, services, or security…")}
            className="composer mx-auto max-w-[760px]"
          />
          <p className="mx-auto mt-2 max-w-[760px] text-center text-[11.5px] leading-snug text-(--ink-soft)">
            {tr("Answers are based on the Swisscard websites and can contain errors. The assistant has no access to your account.")}
          </p>
        </div>
      </div>
    </FrameContext.Provider>
  );
}
