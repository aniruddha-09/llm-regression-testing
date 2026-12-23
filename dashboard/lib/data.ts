import { readFile } from "node:fs/promises";
import path from "node:path";
import type { RunFile, RunIndex } from "./types";

const dataDir = path.join(process.cwd(), "public", "data");

export async function loadIndex(): Promise<RunIndex> {
  try {
    const raw = await readFile(path.join(dataDir, "index.json"), "utf8");
    return JSON.parse(raw) as RunIndex;
  } catch {
    return { runs: [] };
  }
}

export async function loadRun(file: string): Promise<RunFile | null> {
  try {
    const raw = await readFile(path.join(dataDir, file), "utf8");
    return JSON.parse(raw) as RunFile;
  } catch {
    return null;
  }
}

export async function loadSummary(): Promise<Record<string, unknown> | null> {
  try {
    const raw = await readFile(path.join(dataDir, "summary.json"), "utf8");
    return JSON.parse(raw) as Record<string, unknown>;
  } catch {
    return null;
  }
}
