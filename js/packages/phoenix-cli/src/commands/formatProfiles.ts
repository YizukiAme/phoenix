import { obscureApiKey } from "./auth";
import { formatTable } from "./formatTable";

export type OutputFormat = "pretty" | "json" | "raw";

export type ProfileListEntry = {
  name: string;
  endpoint?: string;
  apiKey?: string;
  project?: string;
  active: boolean;
};

export interface FormatProfilesOutputOptions {
  /**
   * Profiles to format.
   */
  profiles: ProfileListEntry[];
  /**
   * Output format. Defaults to `"pretty"`.
   */
  format?: OutputFormat;
}

export function formatProfilesOutput({
  profiles,
  format,
}: FormatProfilesOutputOptions): string {
  const selected = format || "pretty";
  if (selected === "raw") {
    return profiles.map((p) => JSON.stringify(p)).join("\n");
  }
  if (selected === "json") {
    return JSON.stringify({ profiles }, null, 2);
  }
  return formatProfilesPretty(profiles);
}

function formatProfilesPretty(profiles: ProfileListEntry[]): string {
  if (profiles.length === 0) {
    return "No profiles found";
  }

  const rows = profiles.map((p) => ({
    " ": p.active ? "*" : "",
    name: p.name,
    endpoint: p.endpoint ?? "",
    "api-key": p.apiKey ? obscureApiKey(p.apiKey) : "",
    project: p.project ?? "",
  }));

  return formatTable(rows);
}
