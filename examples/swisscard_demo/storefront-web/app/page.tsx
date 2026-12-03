// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

"use client";

import { useEffect, useMemo, useState } from "react";
import { detectLanguage, getLocale, type Locale, setLocale, tr, useAgentTurn, useLocale, useSession } from "web-shared";
import AssistantShell from "@/components/AssistantShell";
import "@/lib/i18n-de";
import { api, UNREACHABLE } from "@/lib/api";

const LOCALE_KEY = "swisscard-assistant-locale";

/** One conversation; "New chat" remounts it, which starts a fresh session. */
function Conversation({ onNewChat }: { onNewChat: () => void }) {
  const session = useSession(api);
  const turn = useAgentTurn(api, { ...session, unreachable: UNREACHABLE });
  // A message clearly written in the other language switches the interface (and the
  // assistant's reply language) with it.
  const chat = useMemo(
    () => ({
      ...turn,
      send: (text: string) => {
        const written = detectLanguage(text);
        if (written && written !== getLocale()) setLocale(written);
        api.pageExtra = { ui_language: getLocale() };
        return turn.send(text);
      },
    }),
    [turn],
  );
  return <AssistantShell chat={chat} onNewChat={onNewChat} />;
}

export default function AssistantPage() {
  const [conversation, setConversation] = useState(0);
  const locale = useLocale();
  // The language comes from `?lang=en|de` (the embed passes the host page's language), else
  // the choice remembered in this browser; read after mount, so the server render (always
  // English) and the first client render agree.
  useEffect(() => {
    const asked = new URLSearchParams(window.location.search).get("lang");
    let saved: string | null = null;
    try {
      saved = window.localStorage.getItem(LOCALE_KEY);
    } catch {}
    const chosen = asked ?? saved;
    if (chosen === "en" || chosen === "de") setLocale(chosen as Locale);
  }, []);
  useEffect(() => {
    api.pageExtra = { ui_language: locale };
    document.documentElement.lang = locale;
    document.title = tr("Swisscard AI Assistant");
    try {
      window.localStorage.setItem(LOCALE_KEY, locale);
    } catch {}
  }, [locale]);

  return <Conversation key={conversation} onNewChat={() => setConversation((n) => n + 1)} />;
}
