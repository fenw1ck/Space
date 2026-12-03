// Artifact manifest and loading.
//
// The browser loads only prebuilt, validated artifacts listed in
// data/manifest.json. Each artifact is checked against its SHA-256 hash
// before use, so a stale or partly deployed file is rejected, not displayed.

export class ManifestError extends Error {
  constructor(message) {
    super(message);
    this.name = "ManifestError";
  }
}

export const MANIFEST_SCHEMA_VERSION = "1.0.0";
const REQUIRED_ENTRY_FIELDS = ["id", "path", "sha256", "bytes", "kind", "coverage"];

function hex(buffer) {
  return Array.from(new Uint8Array(buffer), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Validate a parsed manifest object and return it with an index by id. */
export function parseManifest(manifest) {
  if (manifest?.schema_version !== MANIFEST_SCHEMA_VERSION) {
    throw new ManifestError(`Unsupported manifest schema_version: ${manifest?.schema_version}`);
  }
  if (!Array.isArray(manifest.artifacts)) throw new ManifestError("Manifest has no artifacts list");
  const byId = new Map();
  for (const entry of manifest.artifacts) {
    for (const field of REQUIRED_ENTRY_FIELDS) {
      if (entry[field] === undefined) throw new ManifestError(`Artifact ${entry.id ?? "?"} is missing ${field}`);
    }
    if (!/^[0-9a-f]{64}$/.test(entry.sha256)) throw new ManifestError(`Artifact ${entry.id} has a malformed sha256`);
    if (byId.has(entry.id)) throw new ManifestError(`Duplicate artifact id ${entry.id}`);
    byId.set(entry.id, entry);
  }
  return { ...manifest, byId };
}

/** Fetch and parse the manifest. */
export async function loadManifest(url, { fetchImpl = globalThis.fetch } = {}) {
  const response = await fetchImpl(url, { cache: "no-cache" });
  if (!response.ok) throw new ManifestError(`Manifest unavailable (HTTP ${response.status})`);
  return parseManifest(await response.json());
}

/**
 * Fetch one artifact, verify its byte size and SHA-256, and parse it as JSON.
 * `baseUrl` is the directory the manifest paths are relative to.
 */
export async function loadArtifact(manifest, id, { baseUrl = "./", fetchImpl = globalThis.fetch } = {}) {
  const entry = manifest.byId.get(id);
  if (!entry) throw new ManifestError(`Artifact ${id} is not in the manifest`);
  const response = await fetchImpl(new URL(entry.path, new URL(baseUrl, globalThis.location?.href ?? "file:///")).href, { cache: "no-cache" });
  if (!response.ok) throw new ManifestError(`Artifact ${id} unavailable (HTTP ${response.status})`);
  const buffer = await response.arrayBuffer();
  if (buffer.byteLength !== entry.bytes) {
    throw new ManifestError(`Artifact ${id} is ${buffer.byteLength} bytes; manifest says ${entry.bytes}`);
  }
  const digest = hex(await globalThis.crypto.subtle.digest("SHA-256", buffer));
  if (digest !== entry.sha256) throw new ManifestError(`Artifact ${id} failed its SHA-256 check`);
  return { entry, data: JSON.parse(new TextDecoder().decode(buffer)) };
}

/**
 * Whether an artifact's time coverage includes a TDB Julian Date. Artifacts
 * without a time interval (for example a static table) report "not_time_bound".
 */
export function coverageAt(entry, jdTdb) {
  const c = entry.coverage;
  if (c.start_jd_tdb === undefined || c.end_jd_tdb === undefined) return "not_time_bound";
  return jdTdb >= c.start_jd_tdb && jdTdb <= c.end_jd_tdb ? "covered" : "outside_coverage";
}
