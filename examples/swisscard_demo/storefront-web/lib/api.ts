// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

import { AgentApi } from "web-shared";
import type { Card } from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const api = new AgentApi(API_URL, "/api");

export const UNREACHABLE =
  "Couldn't reach the Swisscard assistant API on port 8000. Start it with " +
  "`uvicorn swisscard_demo.api.main:app --app-dir examples --port 8000` and try again.";

export async function fetchCards(): Promise<Card[] | null> {
  const data = await api.get<{ products: Card[] }>("/products", { limit: "100" });
  return data?.products ?? null;
}
