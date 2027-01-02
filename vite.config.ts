import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { defineConfig, runnerImport, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { checkPrices, type ClientMarkets, type LandingPriceModule } from './scripts/check_prices.mjs'
import { checkPack, checkTexts } from './scripts/check_texts.mjs'
import { checkStyles, describeRegistry, describePlates } from './scripts/check_styles.mjs'
import { checkLandingAssets, renderLanding } from './scripts/check_landing_assets.mjs'
import { SLIM_FILES, slimPySource } from './scripts/py_source_slim.mjs'

// The legal texts for the order confirmation email (src/legal/plain.ts legalMailPack: the terms of sale and the
// withdrawal information with the model form, per language, plus the seller's contact facts). Built from the same
// constants the legal pages print and written to /legal/order-mail.json, where api/_lib/pay.py can read them from its
// own deployment. Loaded through Vite's module runner, so this file never imports app code itself
// (tsconfig.node.json checks only this file, with Node's module rules).
function legalMail(): Plugin {
  return {
    name: 'snapeyes-legal-mail',
    apply: 'build',
    async generateBundle() {
      const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
      const source = JSON.stringify((await load('./src/legal/plain.ts')).legalMailPack())
      // the file itself is checked before it is written: every edition complete, and no dash, slip or untranslated English
      // in a Lithuanian or Hungarian text (scripts/check_texts.mjs checkPack)
      const problems = checkPack(JSON.parse(source), await load('./src/shared/legal.ts'), await load('./src/shared/markets.ts'))
      if (problems.length) this.error(`legal pack check failed (${problems.length}):\n  ${problems.join('\n  ')}`)
      this.emitFile({ type: 'asset', fileName: 'legal/order-mail.json', source })
    },
  }
}

// Every price lives in api/_lib/markets.py (the server charges from it; src/shared/markets.ts reads it for every page).
// Before a build: that file is sound, the site's own reading of it (loaded through Vite's module runner, as the legal
// pack is) gives the server's prices for every market, eye count and style, and no other file holds a price of its
// own, and the new landing prints only the visitor's own ladder (scripts/check_prices.mjs; `npm run check:prices` runs the
// same checks alone). Any problem stops the build.
function priceCheck(): Plugin {
  return {
    name: 'snapeyes-price-check',
    apply: 'build',
    async buildStart() {
      const { module } = await runnerImport<ClientMarkets>('./src/shared/markets.ts', { configFile: false, logLevel: 'silent' })
      // the new landing's price texts (src/landing/priceText.ts) are run against every price ladder, variants included
      const landing = (await runnerImport<LandingPriceModule>('./src/landing/priceText.ts', { configFile: false, logLevel: 'silent' })).module
      const problems = checkPrices(process.cwd(), module, landing)
      if (problems.length) this.error(`price check failed (${problems.length}):\n  ${problems.join('\n  ')}`)
    },
  }
}

// The texts: the Lithuanian and Hungarian dictionaries and legal texts have the shape of the English ones, no string holds
// an en or em dash or untranslated English, every edition of the legal texts is complete (its languages, its prices in
// its currency, its contract languages), the consent version is a real date and the server's (scripts/check_texts.mjs;
// `npm run check:texts` runs it alone). Any problem stops the build.
function textCheck(): Plugin {
  return {
    name: 'snapeyes-text-check',
    apply: 'build',
    async buildStart() {
      const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
      const problems = await checkTexts(load, process.cwd())
      if (problems.length) this.error(`text check failed (${problems.length}):\n  ${problems.join('\n  ')}`)
    },
  }
}

// Every style id, name, layout and the price class lives in api/_lib/styles_registry.py (src/shared/styles.ts reads it for every page;
// api/_lib/catalogue.py for the server). Before a build: both literals are sound, no other file writes a style id, the copy
// dictionaries keyed by style id and the layout names match it, the site's price rule agrees with the registry's price classes, and the
// terms of sale name the price classes (scripts/check_styles.mjs; `npm run check:styles` runs it alone). The registry hash is printed.
function styleCheck(): Plugin {
  return {
    name: 'snapeyes-style-check',
    apply: 'build',
    async buildStart() {
      const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
      const problems = await checkStyles(process.cwd(), load)
      if (problems.length) this.error(`style check failed (${problems.length}):\n  ${problems.join('\n  ')}`)
      console.log(describeRegistry(process.cwd()))
      const plates = describePlates(process.cwd())
      if (plates) console.log(plates)
    },
  }
}

// The landing page's pictures (public/assets/landing, written by scripts/build_landing_assets.py) against their manifest
// (src/landing/assets.ts): content hashes, sizes, nothing unused or missing, the byte budgets, the immutable cache headers of
// vercel.json (scripts/check_landing_assets.mjs; `npm run check:assets` runs it alone). The release gate (scripts/landing_gate.mjs: the page must never promise what
// the engine cannot sell) renders the style gallery and the price table in every state of the run-time catalogue (src/landing/shell/gate.tsx) and reads the markup against
// the registry: a promise it finds broken is a notice, an error for a production build (VERCEL_ENV=production) or with LANDING_GATE=strict. A missing tile picture and
// any other problem stop every build.
function assetCheck(): Plugin {
  return {
    name: 'snapeyes-landing-assets-check',
    apply: 'build',
    async buildStart() {
      const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
      const rendered = await renderLanding(load, process.cwd())
      const { problems, notices } = checkLandingAssets(process.cwd(), await load('./src/landing/assets.ts'), await load('./src/landing/assets.data.ts'), await load('./src/landing/tileStyle.ts'), rendered)
      for (const n of notices) this.warn(n)
      if (problems.length) this.error(`landing assets check failed (${problems.length}):\n  ${problems.join('\n  ')}`)
    },
  }
}

// The landing page's first screen, prerendered into index.html (BUILD_PLAN section 4, step 1). Without it the first paint waits for
// the whole React bundle (about 2 s of LCP on a phone over slow 4G instead of about 1.3 s): with it the browser paints the notice
// bar, the header and the hero, with the LCP picture already preloaded, before a line of script has run.
//   * lp:shell (body): the first screen of the default market, rendered by the very components the live page uses
//     (src/landing/SiteTopView.tsx, HeroView.tsx, called by src/landing/shell/render.tsx), inside <div id="shell">, in English (langPages below gives each
//     edition its own language's); the others follow as <script type="text/html" id="tpl-xx"> and a swap script puts the visitor's language in place
//     before the first paint. src/main.tsx takes the shell away the moment React has put the page in its place (createRoot, not
//     hydrateRoot: the live page renders more than the first screen, so there is nothing to hydrate against). The prices in it are
//     held back (invisible) like every price of the page until the server has answered.
//   * lp:head: (1) the decision script (src/landing/shell/scripts.ts): which language and market will this visitor read, written from
//     the tables of src/shared/lang.ts and src/shared/markets.ts and proven equal to detectLang and detectMarket by
//     scripts/check_shell.mjs. (2) The preload of the new hero picture.
//     (3) The early ask of the two API answers the page needs (scripts.ts prefetchScript), so the offer of another currency, when the
//     server suggests one, is part of the first render and pushes nothing down.
//   * the title, description and share texts come from the English copy (src/landing/copy/en.json meta), as they do at run time.
// Loaded through Vite's module runner, like the other build steps, so this file imports no app code itself.
function heroShell(): Plugin {
  type Parts = { html: string; templates: Record<string, string>; preload: string; decision: string; swap: string; prefetch: string; counter: string; pixel: string; bar: string; menu: string; meta: { title: string; description: string; shareDescription: string } }
  let built: Promise<Parts> | null = null
  const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
  async function make(): Promise<Parts> {
    const markets = await load('./src/shared/markets.ts')
    const lang = await load('./src/shared/lang.ts')
    const shell = await load('./src/landing/shell/render.tsx')
    const scripts = await load('./src/landing/shell/scripts.ts')
    const market: string = markets.DEFAULT_MARKET
    const all = Object.keys(markets.MARKETS)
    const rule = {
      defaultMarket: market,
      selectable: markets.SELECTABLE,
      allowed: Object.fromEntries(all.map((m) => [m, lang.marketLangs(m)])),
      own: Object.fromEntries(all.map((m) => [m, lang.marketDefaultLang(m)])),
    }
    const langs = lang.LANGS.filter((l: string) => lang.langAllowed(l, market))
    const out = shell.renderShell({ langs })
    return {
      html: out.html,
      templates: out.templates,
      preload: out.preload,
      decision: scripts.decisionScript(rule),
      // the markets whose edition has fewer languages than the site (the Australian one): the swap keeps only their language buttons
      swap: scripts.swapScript(market, Object.fromEntries(all.filter((m) => lang.marketLangs(m).length < lang.LANGS.length).map((m) => [m, lang.marketLangs(m)]))),
      prefetch: scripts.prefetchScript,
      counter: scripts.counterScript,
      // the Meta pixel (the owner's decision of 2026-11-25): '' when the build names no dataset id, and then no script is written
      pixel: scripts.pixelScript(META_PIXEL_ID),
      bar: scripts.barScript,
      menu: scripts.menuScript,
      meta: out.meta,
    }
  }
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return {
    name: 'snapeyes-hero-shell',
    configureServer(server) {
      // the shell follows the files it is made from while the dev server runs
      server.watcher.on('change', (f) => {
        if (/\/src\/(landing|shared)\/|markets\.py$/.test(f.split('\\').join('/'))) built = null
      })
    },
    async transformIndexHtml(html, ctx) {
      if (ctx.path !== '/index.html') return html
      built ??= make()
      const p = await built.catch((e) => {
        built = null
        throw e
      })
      if (!html.includes('<!-- lp:head -->') || !html.includes('<!-- lp:shell -->')) throw new Error('index.html lost its lp:head or lp:shell marker')
      return html
        .replace(/<title>[\s\S]*?<\/title>/, () => `<title>${esc(p.meta.title)}</title>`)
        .replace(/(<meta name="description" content=")[^"]*(")/, (_, a, b) => `${a}${esc(p.meta.description)}${b}`)
        .replace(/(<meta property="og:title" content=")[^"]*(")/, (_, a, b) => `${a}${esc(p.meta.title)}${b}`)
        .replace(/(<meta property="og:description" content=")[^"]*(")/, (_, a, b) => `${a}${esc(p.meta.shareDescription)}${b}`)
        .replace(/(<meta name="twitter:title" content=")[^"]*(")/, (_, a, b) => `${a}${esc(p.meta.title)}${b}`)
        .replace(/(<meta name="twitter:description" content=")[^"]*(")/, (_, a, b) => `${a}${esc(p.meta.shareDescription)}${b}`)
        .replace('<!-- lp:head -->', () => `<script>${p.decision}</script>\n    <script>${p.prefetch}</script>\n    <script>${p.counter}</script>\n    ${p.pixel ? `<script>${p.pixel}</script>\n    ` : ''}${p.preload}`)
        .replace('<!-- lp:shell -->', () => {
          const blocks = Object.entries(p.templates).map(([l, h]) => `<script type="text/html" id="tpl-${l}">${h}</script>`).join('\n    ')
          return `<div id="shell" class="lp-shell" data-l="en">${p.html}</div><!-- shell end -->\n    ${blocks}\n    <script>${p.swap}</script>\n    <script>${p.bar}</script>\n    <script>${p.menu}</script>`
        })
    },
  }
}

// The page's own script starts after the LCP picture (build only, BUILD_PLAN section 5). Left in the head, the module script and its 8
// modulepreload links (React, the old sections: about 120 kB on the wire) compete with the picture for the phone's 1.6 Mbit/s: measured
// over slow 4G the picture arrived at about 1.5 s with them and about 0.9 s without. The first screen is static and needs no script, so
// this takes them out of the final HTML and adds an inline loader (src/landing/shell/scripts.ts loaderScript) that starts them as soon as
// the hero picture has loaded. A visitor the shell is not for loads them at once.
function lateMainScript(): Plugin {
  return {
    name: 'snapeyes-late-main-script',
    apply: 'build',
    transformIndexHtml: {
      order: 'post',
      async handler(html, ctx) {
        if (ctx.path !== '/index.html' || !ctx.bundle) return html
        const main = /<script type="module"[^>]*\ssrc="([^"]+)"[^>]*><\/script>\s*/.exec(html)
        if (!main) throw new Error('dist index.html: the module script was not found')
        const preloads = [...html.matchAll(/<link rel="modulepreload"[^>]*\shref="([^"]+)"[^>]*>\s*/g)].map((m) => m[1])
        // the chunk of each language's words (src/landing/copy/<lang>.json, loaded by the page on demand): the loader starts the visitor's own
        // one together with the page's script, instead of when the page's script asks for it a round trip later
        const langChunks: Record<string, string> = {}
        for (const l of ['de', 'lt', 'hu', 'hr', 'fi', 'et', 'lv', 'fr']) {
          const chunk = Object.values(ctx.bundle).find((c) => c.type === 'chunk' && (c.facadeModuleId ?? '').split('\\').join('/').endsWith(`/landing/copy/${l}.json`))
          if (chunk) langChunks[l] = `/${chunk.fileName}`
        }
        const scripts = await runnerImport<any>('./src/landing/shell/scripts.ts', { configFile: false, logLevel: 'silent' })
        return html
          .replace(main[0], '')
          .replace(/<link rel="modulepreload"[^>]*>\s*/g, '')
          .replace('<div id="root"></div>', () => `<div id="root"></div>\n    <script>${scripts.module.loaderScript(main[1], preloads, langChunks)}</script>`)
      },
    },
  }
}

// The landing page in each of its languages (scripts/lib/langheads.mjs has the why). A crawler does not run the page's script, so the
// share tags of the HTML it is sent are the whole card: this writes one HTML file per language under dist/lp/ (en, de, lt, hu, hr, fi, et, lv, fr), each with
// its own title, description, og:*, twitter:*, og:locale, og:url, canonical, share picture and <html lang>, its own first screen, its product data and the
// whole page as plain text in its language (src/landing/shell/staticText.tsx), made from the final index.html,
// and takes dist/index.html away. vercel.json rewrites / (?lang=de, ?lang=lt, ?lang=hu, ?lang=hr, ?lang=fi, ?lang=et, ?lang=lv, ?lang=fr, the market's own language, else English) to the right
// file. There must be no dist/index.html: Vercel looks in the file system BEFORE the rewrites, so an index.html would answer / itself and
// the rewrites for the language links would never fire. The checks that read the landing's HTML read dist/lp/en.html (scripts/lib/langheads.mjs).
function langPages(): Plugin {
  return {
    name: 'snapeyes-lang-pages',
    apply: 'build',
    async writeBundle(options) {
      const dir = options.dir
      if (!dir) return
      const load = async (p: string) => (await runnerImport<any>(p, { configFile: false, logLevel: 'silent' })).module
      const heads = await load('./scripts/lib/langheads.mjs')
      const lang = await load('./src/shared/lang.ts')
      const source = join(dir, 'index.html')
      const final = readFileSync(source, 'utf8')
      mkdirSync(join(dir, heads.LANDING_DIR), { recursive: true })
      // what the site sells and for how much, for the plain text and the product data: the default market's ladder and every style whose ceiling is live
      const markets = await load('./src/shared/markets.ts')
      const market = markets.DEFAULT_MARKET
      const ladder = markets.priceList(market)
      const { landingPrices } = await load('./src/landing/priceText.ts')
      const prices = Object.fromEntries((lang.LANGS as string[]).map((l) => [l, landingPrices(ladder, market, l)]))
      const answer = (await load('./scripts/lib/stubapi.mjs')).checkoutAnswer(process.cwd(), { open: true, prints: true })
      const texts = await (await load('./src/landing/shell/staticText.tsx')).renderStatic({ answer, tokens: Object.fromEntries(Object.entries(prices).map(([l, p]: [string, any]) => [l, p.tokens])) })
      for (const l of lang.LANGS as string[]) writeFileSync(join(dir, heads.landingFile(l)), heads.editionOf(final, heads.headData(process.cwd(), lang, l, ladder), texts[l]))
      rmSync(source)
      // the advice pages (src/guides/guides.json): plain HTML files with no script of the site, one per address
      const guides = await load('./scripts/lib/guides.mjs')
      const { GIFT_AMOUNTS } = await load('./src/shared/gift.ts')
      for (const g of guides.readGuides(process.cwd())) {
        const p = prices[g.lang]
        writeFileSync(join(dir, `${g.slug}.html`), guides.renderGuide(g, guides.readGuides(process.cwd()), {
          black: p.black, art: p.art, two: p.price2, further: p.price, max: String(answer.orderable_max_eyes), giftMin: p.fmt(GIFT_AMOUNTS[0]), giftMax: p.fmt(GIFT_AMOUNTS[GIFT_AMOUNTS.length - 1]),
        }))
      }
      // the page of an unknown address (Vercel serves dist/404.html with status 404): the template and the words in the five languages (src/notfound), no framework
      const words = JSON.stringify(JSON.parse(readFileSync('./src/notfound/notfound.json', 'utf8')))
      writeFileSync(join(dir, '404.html'), readFileSync('./src/notfound/notfound.html', 'utf8').replace('/*WORDS*/null', () => words))
    },
  }
}

// The Python files the pages read as text (src/shared/styles.ts and src/shared/layouts.ts import api/_lib/styles_registry.py and
// api/_lib/layout_names.py with ?raw) reach every page, the landing too. Their docstrings and comments are for the people who change them
// and for the server: the pages get each file without them and with its literal in compact JSON (scripts/py_source_slim.mjs, which proves
// on every load that a page reads the same constants and the same literal, or stops the build). The dev server does the same, so a page
// never sees another text in dev than in production; the server, the build's checks and the tests read the files themselves.
// 2026-10-20: about 4.5 kB of gzip off the landing's JavaScript (scripts/check_budget.mjs).
function pySourceSlim(): Plugin {
  const files = Object.entries(SLIM_FILES).map(([rel, literal]) => ({ rel, literal, path: join(process.cwd(), rel).split('\\').join('/') }))
  return {
    name: 'snapeyes-py-source-slim',
    enforce: 'pre',
    load(id) {
      if (!id.endsWith('?raw')) return null
      const path = id.slice(0, -'?raw'.length).split('\\').join('/')
      const f = files.find((x) => x.path.toLowerCase() === path.toLowerCase())
      if (!f) return null
      this.addWatchFile(path)
      return `export default ${JSON.stringify(slimPySource(readFileSync(path, 'utf8'), f.rel, f.literal))}`
    },
  }
}

// The Meta pixel's dataset id (the owner's decision of 2026-11-25). It lives in ONE place, api/_lib/meta.py PIXEL_ID, which the server reads too; the build's
// environment variable META_PIXEL_ID overrides it (Vercel gives the build the project's variables), and an empty value switches the pixel off on every page.
// A value that is not a plain number switches it off too, with a warning. The pages get it as __META_PIXEL_ID__ (src/shared/metaPixel.ts PIXEL_ID) and the
// landing's head as an inline script (src/landing/shell/scripts.ts pixelScript). The access token of the Conversions API is the server's alone and never here.
function metaPixelId(): string {
  const own = /^PIXEL_ID = "([0-9]*)"/m.exec(readFileSync('./api/_lib/meta.py', 'utf8'))?.[1] ?? ''
  const env = process.env.META_PIXEL_ID
  const v = env === undefined ? own : env.replace(/^\uFEFF/, '').trim()
  if (v && !/^[0-9]{5,20}$/.test(v)) {
    console.warn('META_PIXEL_ID is not a plain number: the Meta pixel is off in this build')
    return ''
  }
  return v
}
const META_PIXEL_ID = metaPixelId()

// https://vite.dev/config/
export default defineConfig({
  define: { __META_PIXEL_ID__: JSON.stringify(META_PIXEL_ID) },
  plugins: [
    pySourceSlim(),
    react(),
    tailwindcss(),
    priceCheck(),
    textCheck(),
    styleCheck(),
    assetCheck(),
    legalMail(),
    heroShell(),
    lateMainScript(),
    langPages(),
  ],
  build: {
    rollupOptions: {
      input: {
        main: 'index.html',
        try: 'try.html',
        // the legal pages (one entry, src/legal/main.tsx; vercel.json cleanUrls serves them at /privacy etc.)
        privacy: 'privacy.html',
        terms: 'terms.html',
        withdrawal: 'withdrawal.html',
        imprint: 'imprint.html',
        // the order page (src/order/main.tsx): /order?o=&k=[&s=] from the Stripe success page and the emails
        order: 'order.html',
        // the gift voucher page (src/gift/main.tsx): /gift, buying a voucher and, after the payment, its code (api/_lib/voucher.py)
        gift: 'gift.html',
        // the owner's admin panel (src/admin/main.tsx): /admin, noindex, not linked from the public site
        admin: 'admin.html',
      },
    },
  },
  server: {
    proxy: {
      // local Python stand-in for the Vercel functions: python scripts/dev_api.py. The source files the site itself
      // imports from api/ (src/shared/markets.ts reads api/_lib/markets.py, src/shared/styles.ts reads
      // api/_lib/styles_registry.py and src/shared/layouts.ts reads api/_lib/layout_names.py, all as text) are served by Vite, not proxied
      '/api': {
        target: 'http://localhost:5050',
        bypass: (req) => (req.url && /^\/api\/_lib\/(markets|styles_registry|layout_names)\.py\?/.test(req.url) ? req.url : undefined),
      },
    },
  },
})
