/**
 * Single source of truth for platform head chrome (PWA, extensions.js, OG),
 * shared by the Vite plugin and Nitro middleware. Plain ESM so `node --test`
 * and the Nitro bundler can both consume it.
 */
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

export const DEFAULT_APP_NAME = "Creamy Chronicles";
export const OG_SERVICE_URL_DEFAULT = "https://og.grok.me";
export const OG_SITE_REL_PATH = "src/lib/og/site.json";

const SHARE_META_KEYS = new Set([
  "og:title",
  "og:description",
  "og:image",
  "og:image:width",
  "og:image:height",
  "og:type",
  "og:url",
  "og:site_name",
  "twitter:card",
  "twitter:title",
  "twitter:image",
  "twitter:description",
  "x:game:image",
  "x:game:image:width",
  "x:game:image:height",
]);

export function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

/** Inverse of escapeHtml. Decode &amp; last so a single pass undoes one encode. */
function unescapeHtml(value) {
  return String(value)
    .replaceAll("&lt;", "<")
    .replaceAll("&gt;", ">")
    .replaceAll("&quot;", '"')
    .replaceAll("&#39;", "'")
    .replaceAll("&amp;", "&");
}

/** 6-digit hex for the og.grok.me placeholder, or "" if site.color is missing/invalid. */
function placeholderCardColor(site = {}) {
  const raw = String(site.color ?? "").trim();
  const hex = raw.startsWith("#") ? raw.slice(1) : raw;
  return /^[0-9a-fA-F]{6}$/.test(hex) ? hex : "";
}

/**
 * "wild-race.grok.me" → "Wild Race". Only published app hosts encode the
 * display name in the first label. Preview / guest hosts are image origins
 * only — slugifying them produced internal names like "Hds Abc 3000 Xy".
 */
export function appNameFromHost(hostHeader) {
  const host = String(hostHeader ?? "")
    .split(",")[0]
    .trim()
    .split(":")[0]
    .toLowerCase();
  if (!host.endsWith(".grok.me")) {
    return DEFAULT_APP_NAME;
  }
  const slug = host.split(".")[0] ?? "";
  if (!slug || slug === "www" || !/^[a-z0-9-]{1,63}$/.test(slug)) {
    return DEFAULT_APP_NAME;
  }
  return (
    slug
      .split("-")
      .filter(Boolean)
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join(" ") || DEFAULT_APP_NAME
  );
}

/** True for Vercel system domains. Envoy rewrites origin Host to these; they SSO-protect `/og.jpg`. */
function isVercelSystemHost(host) {
  return (
    host === "vercel.app" ||
    host.endsWith(".vercel.app") ||
    host === "vercel.com" ||
    host.endsWith(".vercel.com")
  );
}

/** Hostname suitable for absolute og:image URLs. Preview guests (X-Forwarded-Host) are allowed. */
export function publicAppHost(hostHeader) {
  const host = String(hostHeader ?? "")
    .split(",")[0]
    .trim()
    .split(":")[0]
    .toLowerCase();
  if (!host || !/^[a-z0-9.-]+$/.test(host) || !host.includes(".")) return "";
  if (/^\d{1,3}(?:\.\d{1,3}){3}$/.test(host)) return "";
  if (isVercelSystemHost(host)) return "";
  return host;
}

/**
 * Published apps always use `VITE_PUBLIC_HOSTNAME` (the grok.me host the
 * deployer injects). Live preview has no such env, so fall back to the
 * request host / X-Forwarded-Host. Never prefer request Host on a published
 * app — Envoy rewrites it to `*.vercel.app`.
 */
export function resolvePublicHost(hostHeader) {
  return (
    publicAppHost(process.env?.VITE_PUBLIC_HOSTNAME) || publicAppHost(hostHeader)
  );
}

export function isInstallQuery(url) {
  const query = String(url ?? "").split("?", 2)[1] ?? "";
  const params = new URLSearchParams(query);
  const install = params.get("install");
  const platform = (params.get("platform") ?? "").toLowerCase();
  return (install === "1" || install === "true") && platform === "ios";
}

/** Paths that can carry an app document (vs assets / API / internals). */
export function isDocumentPath(pathname) {
  const path = String(pathname ?? "");
  return (
    !path.startsWith("/__grok/") &&
    !path.startsWith("/api/") &&
    !path.startsWith("/@") &&
    !path.startsWith("/node_modules") &&
    !/\.[a-z0-9]+$/i.test(path)
  );
}

export function acceptsHtml(accept) {
  const value = String(accept ?? "");
  return value === "" || value.includes("text/html") || value.includes("*/*");
}

/** The same URL without the install-tutorial params (used as the app link). */
export function stripInstallParams(url) {
  const [path = "/", query = ""] = String(url ?? "/").split("?", 2);
  const params = new URLSearchParams(query);
  params.delete("install");
  params.delete("platform");
  const rest = params.toString();
  return rest ? `${path}?${rest}` : path;
}

export function renderInstallPageHtml(template, { host, url } = {}) {
  return String(template)
    .replaceAll("{{APP_NAME}}", escapeHtml(appNameFromHost(host)))
    .replaceAll("{{APP_URL}}", escapeHtml(stripInstallParams(url)));
}

export function renderWebManifest(hostHeader) {
  const name = appNameFromHost(hostHeader);
  return JSON.stringify(
    {
      name,
      short_name: name,
      id: "/",
      start_url: "/",
      scope: "/",
      display: "standalone",
      description:
        "Creamy Chronicles at Forest Ridge: a short tactics slice. Move, shoot, and hold the timber line.",
      background_color: "#12160f",
      theme_color: "#12160f",
      icons: [
        {
          src: "/__grok/icon-180.png",
          sizes: "180x180",
          type: "image/png",
        },
        {
          src: "/__grok/icon-192.png",
          sizes: "192x192",
          type: "image/png",
        },
        {
          src: "/__grok/icon-512.png",
          sizes: "512x512",
          type: "image/png",
          purpose: "any maskable",
        },
      ],
    },
    null,
    2,
  );
}

export function grokPwaHeadTags(appName = DEFAULT_APP_NAME) {
  return [
    // Standalone display comes from the manifest ("display": "standalone");
    // the legacy *-web-app-capable metas it replaces are deliberately absent.
    ["manifest", '<link rel="manifest" href="/__grok/manifest.webmanifest">'],
    ["apple-touch-icon", '<link rel="apple-touch-icon" href="/__grok/icon-180.png">'],
    [
      "apple-mobile-web-app-title",
      `<meta name="apple-mobile-web-app-title" content="${escapeHtml(appName)}">`,
    ],
    [
      "apple-mobile-web-app-status-bar-style",
      '<meta name="apple-mobile-web-app-status-bar-style" content="black">',
    ],
    ["theme-color", '<meta name="theme-color" content="#000000">'],
  ];
}

export const GROK_EXTENSIONS_SCRIPT_SRC = "https://grok.com/grok-app-builder/extensions.js";

export function readGrokProjectId() {
  const fromProcess = typeof process !== "undefined" ? process.env?.VITE_PROJECT_ID : "";
  return String(fromProcess ?? "").trim();
}

export function readGrokExtensionsEnabled() {
  const fromProcess = typeof process !== "undefined" ? process.env?.VITE_GROK_EXTENSIONS : "";
  return String(fromProcess ?? "").trim() !== "0";
}

export function readXCreator() {
  const fromProcess = typeof process !== "undefined" ? process.env?.X_CREATOR : "";
  return String(fromProcess ?? "").trim();
}

export function readXCreatorId() {
  const fromProcess = typeof process !== "undefined" ? process.env?.X_CREATOR_ID : "";
  return String(fromProcess ?? "").trim();
}

export function grokXCreatorHeadTags(creator = readXCreator(), creatorId = readXCreatorId()) {
  const name = String(creator ?? "").trim();
  const id = String(creatorId ?? "").trim();
  if (!name || !id) return [];
  return [
    `<meta property="x:creator" content="${escapeHtml(name)}">`,
    `<meta property="x:creator:id" content="${escapeHtml(id)}">`,
  ];
}

/** Platform "Created with Grok" banner — injected into every HTML document. */
export function grokExtensionsHeadTags(projectId = readGrokProjectId()) {
  const id = escapeHtml(projectId);
  const tags = [];
  if (projectId) {
    tags.push(`<meta name="grok-project-id" content="${id}">`);
  }
  if (!readGrokExtensionsEnabled()) return tags;
  tags.push(
    `<script src="${GROK_EXTENSIONS_SCRIPT_SRC}"${
      projectId ? ` data-project-id="${id}"` : ""
    } defer></script>`,
  );
  return tags;
}

export function readOgSite(cwd = process.cwd()) {
  try {
    const raw = readFileSync(join(cwd, OG_SITE_REL_PATH), "utf8");
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
  } catch {
    return {};
  }
}

/** Public path of an on-disk share card, or "" if neither file exists. */
export function ogCardPublicPath(cwd = process.cwd()) {
  if (existsSync(join(cwd, "public/og.jpg"))) return "/og.jpg";
  if (existsSync(join(cwd, "public/og.png"))) return "/og.png";
  return "";
}

function detectCustomOgCard(cwd = process.cwd(), site = {}) {
  if (ogCardPublicPath(cwd)) return true;
  // Vercel runtime has no public/: trust a bake that already saw the file.
  return siteHasCustomCard(site) || Boolean(String(site.image ?? "").trim());
}

/** Snapshot for Vite/Nitro to bake into the server bundle (Vercel has no workspace FS). */
export function snapshotOgIdentity(cwd = process.cwd()) {
  const site = { ...readOgSite(cwd) };
  const disk = ogCardPublicPath(cwd);
  if (disk) {
    site.card = "custom";
    site.image = disk;
  } else {
    // site.json `card=custom` without a file must not bake a 404 /og.jpg URL.
    if (siteHasCustomCard(site)) delete site.card;
    if (site.image) delete site.image;
  }
  if (existsSync(join(cwd, "public/x-banner.jpg"))) {
    site.banner = site.banner || "/x-banner.jpg";
  }
  return { site };
}

export function customOgAssetPath(cwd = process.cwd()) {
  return ogCardPublicPath(cwd) || "/og.jpg";
}

export function ogServiceUrl() {
  const fromEnv = String(process.env?.VITE_OG_SERVICE_URL ?? "").trim();
  return (fromEnv || OG_SERVICE_URL_DEFAULT).replace(/\/+$/, "");
}

export function titleFromDocument(html) {
  const match = String(html ?? "").match(/<title\b[^>]*>([^<]*)<\/title>/i);
  return match ? unescapeHtml(match[1]).trim() : "";
}

export function resolveOgTitle(
  site = {},
  appName = DEFAULT_APP_NAME,
  host = "",
  documentTitle = "",
) {
  const fromSite = String(site.title ?? "").trim();
  if (fromSite) return fromSite;
  const fromDoc = String(documentTitle ?? "").trim();
  if (fromDoc) return fromDoc;
  const fromHost = appNameFromHost(host);
  if (fromHost && fromHost !== DEFAULT_APP_NAME) return fromHost;
  const fromArg = String(appName ?? "").trim();
  return fromArg || DEFAULT_APP_NAME;
}

export function siteHasCustomCard(site = {}) {
  return String(site.card ?? "").toLowerCase() === "custom";
}

/**
 * Preview: public/og.jpg|png on disk.
 * Vercel: the bake (`card=custom` / `image`) because the function cannot stat public/.
 * Otherwise empty — caller emits the og.grok.me placeholder.
 */
export function resolveOgCardAsset(site = {}, cwd = process.cwd()) {
  return ogCardPublicPath(cwd) || (detectCustomOgCard(cwd, site) ? String(site.image ?? "").trim() || "/og.jpg" : "");
}

/** Stamp `card=custom` when public/og.jpg or public/og.png is on disk. */
function applyCustomCardFromFs(site, cwd) {
  const disk = ogCardPublicPath(cwd);
  if (!disk) return site;
  return { ...site, card: "custom", image: disk };
}

export function grokOgHeadTags({
  host = "",
  appName = DEFAULT_APP_NAME,
  site = {},
  documentTitle = "",
  cwd = process.cwd(),
} = {}) {
  const title = resolveOgTitle(site, appName, host, documentTitle);
  const publicHost = resolvePublicHost(host);
  const tags = [
    `<meta name="twitter:card" content="summary_large_image">`,
    `<meta property="og:title" content="${escapeHtml(title)}">`,
  ];
  const description = String(site.description ?? "").trim();
  if (description) {
    tags.push(`<meta property="og:description" content="${escapeHtml(description)}">`);
  }
  if (String(site.type ?? "").toLowerCase() === "x:game") {
    tags.push(`<meta property="og:type" content="x:game">`);
  }
  if (publicHost) {
    const asset = resolveOgCardAsset(site, cwd);
    const custom = Boolean(asset);
    let image = custom
      ? `https://${publicHost}${asset.startsWith("/") ? asset : `/${asset}`}`
      : `${ogServiceUrl()}/v1/card.png?host=${encodeURIComponent(publicHost)}&title=${encodeURIComponent(title)}`;
    const color = !custom ? placeholderCardColor(site) : "";
    if (color) image += `&color=${encodeURIComponent(color)}`;
    tags.push(`<meta property="og:image" content="${escapeHtml(image)}">`);
    tags.push(`<meta property="og:image:width" content="1200">`);
    tags.push(`<meta property="og:image:height" content="630">`);
    const banner = String(site.banner ?? "").trim();
    if (banner) {
      const bannerUrl = `https://${publicHost}${banner.startsWith("/") ? banner : `/${banner}`}`;
      tags.push(`<meta property="x:game:image" content="${escapeHtml(bannerUrl)}">`);
      tags.push(`<meta property="x:game:image:width" content="1200">`);
      tags.push(`<meta property="x:game:image:height" content="264">`);
    }
  }
  return tags;
}

function stripGrokExtensionsScript(html) {
  return String(html).replace(
    /<script\b[^>]*\bsrc\s*=\s*["'][^"']*\/grok-app-builder\/extensions\.js[^"']*["'][^>]*>\s*<\/script>/gi,
    "",
  );
}

export function stripShareMetaTags(html) {
  return String(html).replace(/<meta\b[^>]*>/gi, (tag) => {
    const attrs = [...tag.matchAll(/\b(?:property|name)\s*=\s*["']([^"']+)["']/gi)];
    for (const match of attrs) {
      if (SHARE_META_KEYS.has(String(match[1]).toLowerCase())) return "";
    }
    return tag;
  });
}

function insertAfterHeadOpen(html, snippet) {
  if (/<head\b[^>]*>/i.test(html)) {
    return html.replace(/<head\b[^>]*>/i, (open) => `${open}${snippet}`);
  }
  if (/<html\b[^>]*>/i.test(html)) {
    return html.replace(/<html\b[^>]*>/i, (open) => `${open}<head>${snippet}</head>`);
  }
  return `<!doctype html><html><head>${snippet}</head>${html}`;
}

function insertBeforeHeadClose(html, snippet) {
  if (/<\/head>/i.test(html)) return html.replace(/<\/head>/i, `${snippet}</head>`);
  return insertAfterHeadOpen(html, snippet);
}

export function normalizeHeadContext(ctx = {}) {
  const cwd = ctx.cwd ?? process.cwd();
  // Middleware passes a baked `site`. Still consult the workspace so a
  // public/og.jpg generated after that snapshot (or missed by a wrong cwd)
  // wins over the og.grok.me placeholder. Vercel has no public/ to read, so
  // a correct bake is unchanged.
  const site = applyCustomCardFromFs(
    ctx.site !== undefined ? ctx.site : snapshotOgIdentity(cwd).site,
    cwd,
  );
  const appName = resolveOgTitle(site, ctx.appName ?? DEFAULT_APP_NAME, ctx.host ?? "");
  return {
    appName,
    projectId: ctx.projectId ?? readGrokProjectId(),
    creator: ctx.creator ?? readXCreator(),
    creatorId: ctx.creatorId ?? readXCreatorId(),
    host: ctx.host ?? "",
    cwd,
    site,
  };
}

export function injectGrokPwaHead(html, ctx = {}) {
  if (typeof html !== "string") return html;
  const { site, projectId, creator, creatorId, host, cwd } = normalizeHeadContext(ctx);
  const documentTitle = titleFromDocument(html);
  const appName = resolveOgTitle(
    site,
    ctx.appName ?? DEFAULT_APP_NAME,
    host,
    documentTitle,
  );
  let next = stripShareMetaTags(html);
  if (!readGrokExtensionsEnabled()) next = stripGrokExtensionsScript(next);

  const missing = grokPwaHeadTags(appName)
    .filter(([key]) => {
      if (key === "manifest") return !next.includes('href="/__grok/manifest.webmanifest"');
      if (key === "apple-touch-icon") return !next.includes('href="/__grok/icon-180.png"');
      return !next.includes(`name="${key}"`);
    })
    .map(([, tag]) => tag);

  next = insertAfterHeadOpen(
    next,
    grokOgHeadTags({ host, appName, site, documentTitle, cwd }).join(""),
  );

  if (readGrokExtensionsEnabled() && !next.includes("/grok-app-builder/extensions.js")) {
    missing.push(...grokExtensionsHeadTags(projectId));
  } else if (projectId && !next.includes('name="grok-project-id"')) {
    missing.push(`<meta name="grok-project-id" content="${escapeHtml(projectId)}">`);
  }
  if (
    projectId &&
    !next.includes('property="grok:app_id"') &&
    !next.includes("property='grok:app_id'")
  ) {
    missing.push(`<meta property="grok:app_id" content="${escapeHtml(projectId)}">`);
  }
  const creatorTags = grokXCreatorHeadTags(creator, creatorId);
  if (creatorTags.length > 0) {
    const hasCreator =
      next.includes('property="x:creator" content=') ||
      next.includes("property='x:creator' content=");
    if (!hasCreator) missing.push(creatorTags[0]);
    if (!next.includes('property="x:creator:id"')) missing.push(creatorTags[1]);
  }

  if (missing.length === 0) return next;
  return insertBeforeHeadClose(next, missing.join(""));
}

function findHeadClose(buf) {
  const at = buf.toString("latin1").search(/<\/head>/i);
  return at;
}

/**
 * Streaming head injector: buffers only until `</head>` (ASCII marker; never
 * appears inside a UTF-8 continuation byte), overwrites share-card metas,
 * then passes later chunks through so streaming SSR keeps streaming.
 */
export function createHeadInjector(ctx = {}) {
  const normalized = normalizeHeadContext(ctx);

  /** @type {Buffer[]} */
  let pending = [];
  let done = false;

  const apply = (html) =>
    injectGrokPwaHead(html, {
      appName: normalized.appName,
      projectId: normalized.projectId,
      creator: normalized.creator,
      creatorId: normalized.creatorId,
      host: normalized.host,
      cwd: normalized.cwd,
      site: normalized.site,
    });

  return {
    /** @param {Uint8Array | string} chunk @returns {Buffer[]} chunks ready to emit */
    push(chunk) {
      const buf = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
      if (done) return [buf];
      pending.push(buf);
      const joined = Buffer.concat(pending);
      const at = findHeadClose(joined);
      if (at === -1) return [];
      done = true;
      pending = [];
      const closeLen = joined.toString("latin1", at).match(/^<\/head>/i)[0].length;
      const head = apply(joined.subarray(0, at + closeLen).toString("utf8"));
      return [Buffer.concat([Buffer.from(head, "utf8"), joined.subarray(at + closeLen)])];
    },
    /** @returns {Buffer[]} whatever is still buffered (no `</head>` seen) */
    flush() {
      if (done || pending.length === 0) return [];
      const rest = Buffer.concat(pending);
      pending = [];
      done = true;
      return [Buffer.from(apply(rest.toString("utf8")), "utf8")];
    },
  };
}

/** PWA icons embedded so /__grok/icon-*.png serves even when the static
 * file is missing from a deploy (binary assets do not survive every
 * sync path). Generated from public/favicon.svg's design. */
const ICON_PNG_BASE64 = {
  180: "iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAIAAACyr5FlAAAEDElEQVR4nO3csY4cRRSG0TUiQQSWLOGHIERCpGTkyK/jiNdB5GSkCImQlyBGpAQtjZB3/9me7uqq29XnxPbs7apv7qy9lt+8e//2CV7y2egBqEscROIgEgeROIjEQSQOInEQiYNIHETiIBIHkTiIxEEkDiJxEImDSBxE4iASB5E4iMRBJA4icRCJg0gcROIgEgeROIjEQSQOInEQiYNIHETiIBIHkTiIxEEkDiJxEImDSBxE4iASB5E4iMRBJA4icRCJg0gcw3z51RejR3iFOMaoX8aTOMYqnog4BijexI04evukjMqhiKOryik8J47xyhYjjn7KRpCIo5P7ZdTsRhw91Lz7V4mjioIBVY+j4JE96ryPUDqO5VjPe7hPDw5f7UlLx3FT7dRWOunYN3XjONHfJDZU6jHrxvFcqYN71bmmfVHRONLJnuXE98xZ5xmLxnFHnbNL6k+4UsU4Xj3caU4/KfKA5eJYeS5Fju+5soNtUC6O9QpeQ8ORKjxdrTgePZEKJ3hTapgmasWxwXxXcjP80QrFsfkshh9ikRmaKxTHHmPv5rivPva5qsSx/xRGneOUO2NRIo5W5zvlPQ18qBJxNNT5KKfM8WZ8HM3Pt9uFzfeFPjE+jiN0OM25d8ZicByzfp/f3JDHmXNzLJS308g4Trr8r/Nn5mFxnPS7uYvsjMXMHys309xo5wcZE0f/22ryFaeJbKVLbI7FzqstUkbPMQbEMfCUT/2D3/4utDkW17zmbXrHUeFuTv3vzZ46ztM1jjqnvH6SOjP3d7mPlZs1t162jD6D9Yuj4EEXHKmU626OxZ0+iqfTYbxOcVQ+6BdnqzxwN1ffHIuT/ncPR8/5+aGvvnjxGf749bc1v/fbH75vO8yjA1SY4bgB7rM5zu3Q5XF4HGdZ0Tx3bBzK6OC4Q/axQnRgHNZGNwcdtc1BdFQc1kZnRxy4zUF0SBzWxhDNj719HMqYho+VqbR9ZzaOw9qYic0xm4bvz5ZxWBuTsTkm1Opd2uzfc/x/oJ8//tjqZRu+1HlnWDPAh59+af5122wOHyjVNLkRHytEDeKwNmrafy82B9HeOKyNynbejs1BtCsOa6O+PXe0PQ5lTM/Hyvw2v403xmFtXIHNcQnb3sxb4rA2LsLmuIoNb+mH47A2ruPhH9n/8/e/R8zBTkfcy5t37982f9E1/vrz9zW/7Otvvhs7QIUZjhvgPt9zEImDSBxE4iASB5E4iMRBJA4icRCJg0gcROIgEgeROIiG/cie+mwOInEQiYNIHETiIBIHkTiIxEEkDiJxEImDSBxE4iASB5E4iMRBJA4icRCJg0gcROIgEgeROIjEQSQOInEQiYNIHETiIBIHkTiIxEEkDiJxEImDSBxE/wHn2DhAdYw2xQAAAABJRU5ErkJggg==",
  192: "iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAIAAADdvvtQAAAEOklEQVR4nO3cv2pcRxjG4bVJY1wYBPJFpAwEt+7ch9xOqtxOcO8ubQikzE24DmldLKyFVlrtnnfOzDfnPE/lwtbOn99+xxKLXt29f3eApV6PXgBzExARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBEREQEQERERARAREREBEBERFQRW/v34xewrUEVM5E9RwEVM2pnlkyEhARARXyaOpMMYQEVMUUuZwTUAnP1VO/KgEREdB4l8dM8SEkoMGK9/EiAY10ZT2VIxMQkZkCqvxGXOCm7ZTd+zQBHU+w7DneajMbmSagkw0c/bIt1Nz4HAHN+DP+nZgjoHPzNpSsvOCuJwho3h/zn5txzZdNENAFc91Hk9VW23L1gF48r2oH+pxZ1nmr0gFt4Ae1ayi139IBXa/UmZ4rvrxE3YBuPfSyl7TGwupstm5AC9Q51pOCS2qraECLz33zF3ZSZKdFA0oUOdlDpZWsp2JA+blXuLkOa6iwzYoBNTH2cCtcbR/lAmp49Pu5xYFqBdT8yoc01PNFh79JagW0hs5HPPxGOysU0HpH3+1SNz/wzhUKaFV7GwzdVAloA9/0Dmx04EtXCaiPDTwlqykR0OzftlSoZ9QaxgfUf+dtX7FCPQOND2iITd76kE0NDmj2/3huMsSb7HQCHYXXX7Ce/ksaGVCFC/DBo9CuJ9DRxlLovJ1hAZW6ts18/rq/MQEVvIDrl1Rw8Y/0XKFH2HfXnHv9ejobEFDlO6i8tpt024gJ9NiFo99MXg31DmiKO3hykVOs/KE+CzaBnuZXWl3ph54v9uQ1/P3lzyv/+c+fPjZczLntreTt/Zv/vv6fr+cCE4hIv4A8BYZY+9g7BaSerfII275V3709AjJ+NswEIrJ6QMZPBevdgglEZN2AjJ86VrqLFQNSzx54hO3IGm/ptQIyfnbCBNqX5m/sVQIyfvbDBNqdtm/v9gEZP7vS+ANlD+v547df2n7x5l9wsRlX8uvvn09/bvhBM48wIi0D8vCaSKvLMoGINAvI+JlOkyszgYi0Ccj4mVR+cSYQkQYBGT9TC68vDUg9O+cRRjQFooCMH0wgDodgFiwPyPjhYAJxsmwiLAzI+OHo1d37d2NX8O8/f135N3/86YOVdF7JizzCiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIjI+A+UMTUTiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiAiIiICICIiIgIgIiIiAiHwDsJc5xx2r5NkAAAAASUVORK5CYII=",
  512: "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",
};

export function iconPngBytes(size) {
  const b64 = ICON_PNG_BASE64[size];
  if (!b64) return null;
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes;
}

export function iconSizeFromPath(pathname) {
  const match = String(pathname ?? "").match(/^\/__grok\/icon-(180|192|512)\.png$/);
  return match ? Number(match[1]) : null;
}
