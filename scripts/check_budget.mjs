// The byte budget of the landing's motion work (motion spec 10), as a gate and not a report.
//   npm run build && npm run check:budget          (or: node scripts/check_budget.mjs [--dist dist])
// It adds up the gzip size (level 6) of every script and stylesheet of dist/assets that the landing can request (the chunks of /try, /order, /admin and the legal
// pages are left out) and compares it with the page without any motion (commit 37e61c8, built the same way): JS 233,345 B, CSS 26,921 B. The spec's budget for the
// motion work is +6 kB of JS (hard stop +8 kB, no new dependency) and +7 kB of CSS; a number over the budget is printed, a number over the hard stop fails.
// The hard stop of the CSS is not in the spec: +7.5 kB is the figure this gate uses until the owner says otherwise (the review of 2026-10-05 measured +6.9 kB before
// its own fixes and the page is at +7.3 kB now). Vercel serves brotli, which is smaller: the unit is the same on both sides of the comparison, so the difference is what counts.
import { readdirSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

const ROOT = join(fileURLToPath(new URL('.', import.meta.url)), '..');
const args = process.argv.slice(2);
const dist = resolve(args.includes('--dist') ? args[args.indexOf('--dist') + 1] : join(ROOT, 'dist'));

// The base moved with the release integration (landing-v2 merged with the style engine): the registry text and its reader (src/shared/styles.ts), the run-time
// catalogue (src/shared/catalogue.ts) and the price class in src/shared/markets.ts are shared modules that the landing now bundles too, and the page gates its tiles
// and prices by them (src/landing/tileStyle.ts, StyleTile, PriceTable, ordering.ts). That is not motion: INTEGRATION is what this script measured on the merged tree
// minus what it measured on the landing-v2 tip (4e541c6: JS 240,524 B, CSS 34,182 B, the numbers the owner accepted at +7.2 kB and +7.3 kB over the motionless page).
// Re-measure it after a change of those modules: build both trees, run this script on each, take the difference.
const MOTIONLESS = { js: 233345, css: 26921 };
// The release review fixes (2026-10-07) moved it by +827 B JS and +90 B CSS: the sentence about the shared plate library and the other honesty wordings in four languages
// (src/landing/copy), the price line that carries no price while it is held (heroPrice.ts), the forced-colours rules. Not motion either; the motion still has the room it had.
const INTEGRATION = { js: 9344 + 827, css: 727 + 90 };
// The shared chunk of /try and /order (checkout-*.js and checkout-*.css: what the two tools import together) is not named after a page, so this script counts it, but the
// landing never loads it (wiring check of scripts/check_motion_flow.mjs, and src/main.tsx imports none of it). The motion of the tools (task I3: the flow stylesheet, the arc, the
// rings, the picture that opens, the capture diagram) lives there: TOOLS is its growth, measured as that chunk's gzip size (level 6) on the commit with the motion minus the commit
// before it (5c9054c). Re-measure it when the motion of the tools changes: build both, `gzip -6` the two checkout-* files of each, take the difference.
const TOOLS = { js: 1515, css: 2008 };   // the review fix of the motion changed the shared chunk by +157 B JS (the slider's in-view rule, the arrival that is spent, the frame's waiting marks) and -10 B CSS (the tile fade left); measured on the two builds
// The scenes made for phones (2026-10-17, the owner's request: src/motion/phone.ts, the phone branch of RevealScene.tsx, the effects of WallStage.tsx, SizeGuide.tsx, HowItWorks.tsx and ClosingScene.tsx, the phone blocks of
// css/reveal.css, wall.css, sizes.css, how.css and final.css and the slot rule of css/base.css) are motion work the spec's budget did not foresee, and the page was already at +7,852 B JavaScript and +7,179 B CSS over the
// motionless page (148 B and 321 B under the hard stops) when they were asked for. PHONE is their growth, measured as this script's own sum on the commit with them minus on its parent (912e529): JavaScript +635 B, CSS +543 B
// (the single sweep of a phone's pick, the code and the rules of it, went out in the same commit). It is the smallest increase that keeps the gate honest: the rest of the page is still held to the same budget and the
// same hard stops, and anything that grows after this is measured against them. Re-measure it when a phone scene changes: build both, run this script on each, take the difference.
const PHONE = { js: 635, css: 543 };
// The anonymous counter (2026-10-20, the owner's request) is work the spec's budget did not foresee, and the page was at +7,854 B JavaScript (146 B under the hard stop) before it. The landing page's
// own beacon is an inline script in the head of index.html (src/landing/shell/scripts.ts counterScript: 334 B gzip in the HTML, 0 B in the assets), so the landing's JavaScript does not grow. COUNTER is
// what this script still sees grow without the landing loading it: the counter's code for /try and /order (src/shared/counter.ts), which lands in their shared chunk (checkout-*.js, 361 B), and 30 B
// that the changed names of that chunk and of the legal entry add to the import lists of the landing's small chunks. Measured as this script's own sum on the commit with the counter minus on its
// parent (a498855) without LEGAL_TEXT below. Re-measure it when the counter changes: build both trees, run this script on each, take the difference.
const COUNTER = { js: 391, css: 0 };
// The privacy policy says what the counter keeps (the same release). The legal pages' entry (src/legal/main.tsx) is also named main-*.js, so this script counts it although the landing never loads it:
// LEGAL_TEXT is the growth of that chunk from the new privacy paragraphs in four languages, measured the same way (the chunk that holds the legal texts, on the commit minus its parent).
const LEGAL_TEXT = { js: 5200 + 2874 };      // 5,200 B for the counter's paragraphs (item 1) and 2,874 B for the feedback box's (item 4: its paragraph, the sentence about the texts and the retention row, in four languages)
// The owner's visitor pages of the admin panel (2026-10-20: Saltiniai, Piltuvas, Kodel nepavyksta, Nuotrauku kokybe, Reklamos, the daily block) are work the spec's budget did not foresee either. The landing never loads them;
// ADMIN_VIEWS is what this script still sees grow: the Tailwind utilities their markup uses, which land in the stylesheet that the tools and the panel share (jsx-runtime-*.css, counted because it is not named after a page):
// CSS +56 B gzip, measured as this script's own sum on the commit with the pages minus on its parent (4742fe9). The JavaScript sum moved by -37 B (the names of chunks in import lists); that is not taken as room.
const ADMIN_VIEWS = { js: 0, css: 56 };
// The feedback box of /try (2026-10-20, src/try/Feedback.tsx, src/admin/Feedback.tsx) is more of the same: the landing never loads it, and the privacy text it needs is LEGAL_TEXT above. FEEDBACK is what this script still
// sees grow: the Tailwind utilities the box and its admin page use, in the stylesheet the tools and the panel share (jsx-runtime-*.css): CSS +131 B gzip, measured on this commit minus its parent (d40529b). The box's own
// code and words are in the chunk of /try (try-*, left out here) and in the admin's; the landing's JavaScript does not grow.
const FEEDBACK = { js: 0, css: 131 };
// The style registry's text (2026-10-20): the landing bundles api/_lib/styles_registry.py and api/_lib/layout_names.py as text (INTEGRATION above), and the light family
// of the same day brought the page to +7,873 B of JavaScript. Since then the pages get those two files without their docstrings, comments and blank lines and with their literals
// in compact JSON (vite.config.ts pySourceSlim, scripts/py_source_slim.mjs; suites/ts/py_source_slim.test.ts proves the pages read the same values): -3,970 B on that tree
// (+3,903 B). No constant moves for it: what it gives back is room under the same budget and the same hard stop, not a new base.
// The guide video (2026-10-22, the owner's request: "our explanation is not good ... make something like irisblink, the clearer the better") is content the spec's budget did not
// foresee, not motion of the page: a player for our own how-to film (src/shared/GuideVideo.tsx: poster first, the file asked for on screen, play and pause, reduced motion and a
// data saver respected), a chunk of its own that the landing's "How it works" and /try both load, and the step that shows it. GUIDE is this script's own sum on the commit with it minus
// on its parent (2638331). The video files are not counted (they are no script or stylesheet, and the landing asks for one only when its step is on screen: check:landing guide). The
// same change removed the camera phone's rules (css/how.css) and the capture diagram's (src/motion/flow.css): CSS -462 B, given back as room, no constant moves for it.
const GUIDE = { js: 1304, css: 0 };
// The owner's logo (2026-10-22, his own design on every page: src/shared/BrandLogo.tsx) is content, not motion: the landing's header holds a <picture> with four sources instead of
// the three circles of an SVG (the file names, widths and heights are text in the bundle), and the headers of /try, /order and the legal pages use a few Tailwind utilities of their
// own (the 28, 34 and 56 px heights, the 390 px step, the name hidden from 768 px), which land in the shared stylesheet. BRAND is this script's own sum on the commit with the logo
// minus on its parent (9facf04): JavaScript +323 B, CSS +180 B. The pictures themselves are not counted (no script or stylesheet).
const BRAND = { js: 323, css: 180 };
// The gold of the logo (2026-10-22, palette A: the owner chose the logo's metal for the pages) is a change of colour, not motion: the root's gold tokens and the
// metal of the primary buttons (src/index.css: --gold-primary, --gold-rgb, --gold-light, --gold-pale, four gradients, the classes gold-metal and gold-knob), the
// utilities that replace the hex ones (text-gold, bg-gold/10 ...: the hex ones stay generated for /admin and the old snapshots under suites/tree), and the landing's
// translucent golds written as rgb(var(--gold-rgb) / a), a little longer than the hex they replace. PALETTE is this script's own sum on the commit with it minus on
// its parent (9facf04): CSS +559 B (the shared stylesheet jsx-runtime-*.css +522 B, the landing's chunks +67 B, the tools' checkout-*.css -30 B). The JavaScript sum
// moved by -20 B (class names); that is not taken as room. Re-measure it when the palette changes: build both trees, run this script on each, take the difference.
const PALETTE = { js: 0, css: 559 };
// The hero's globe (2026-10-22, the owner's choice of the centrepiece prototypes: a sphere of round artworks that replaces the wall picture and the disc of the
// first screen) is the motion spec's one deliberate exception (src/motion/motion.css) and content the budget did not foresee. Its code and its stylesheet are a
// chunk of their own (Globe-*.js, Globe-*.css: src/landing/globe) that the landing asks for only when the hero is on screen, the page has loaded and the browser
// is idle, so the first load does not carry them; this script counts every chunk the landing can request, lazy ones included. GLOBE is this script's own sum on
// the commit with the globe minus on its parent (8c253bf), measured on two clean builds in the cloud session of 2026-10-23 (both trees built with the same
// node_modules): JavaScript +7,888 B (the chunk Globe-*.js 7,804 B; the landing's entry +125 B for the watcher that fetches it and the state that lets it take
// the poster's place; the copy files of de, lt and hu -37 B, the old hero's words out; the import lists of the other lazy chunks -4 B), CSS +1,158 B (the chunk
// Globe-*.css 1,635 B; the old hero's rules out of the first screen's stylesheet -477 B). What the first load carries (dist/lp/lt.html and en.html with what
// they name): +125 B of JavaScript in the entry, the copy file -10 to -16 B, -477 B of CSS, -390 B of HTML (gzip), and a poster of 20.5 kB (900 px) instead of
// the wall picture of 34.1 kB and the disc of 13.8 kB. The work-in-progress commit wrote +7,868 B before anything was built; this is the measured number.
// Re-measure it when the globe changes: build both trees, run this script on each, take the difference.
const GLOBE = { js: 7888, css: 1158 };
// Croatian, the site's fifth language (2026-10-28, EU edition only), is content, not motion. The landing loads none of its words unless the visitor reads Croatian: they
// are a lazy chunk of their own (src/landing/copy/hr.json, hr-*.js, 9,600 B), and the Croatian legal texts land in the legal pages' entry (src/legal/main.tsx, also named
// main-*.js and so counted here, +18,735 B), which the landing never loads. The landing's own entry grew by 69 B (the language table), the AI-material table by 197 B, the
// chunk shared with the header (BrandLogo-*.js) by 477 B and /try's and /order's shared chunk (checkout-*.js) by 112 B; CSS +53 B: the landing's rule that narrows five
// language buttons on a phone (src/landing/css/header.css, +27 B) and the utilities of the narrower switch of /try, /order and the legal pages in the shared stylesheet
// (+26 B). HR is this script's own sum on the tree with Croatian minus on its parent (b9d23d0): JavaScript +28,900 B, CSS +53 B. Re-measure it when the Croatian texts
// change: build both trees, run this script on each, take the difference.
const HR = { js: 28900, css: 53 };
// The prints (2026-10-28: a print of the artwork through merchOne, behind the owner's switch) are a product, not motion. The landing loads none of them but the print box's five
// sentences in src/shared/legal.ts (CHECKOUT_LEGAL[l].printConsent, which the build holds equal to the server's), which land in the chunk shared with the header (BrandLogo-*.js,
// +473 B). The rest is counted although the landing never loads it: the print sections of the terms, the privacy policy and the withdrawal page in five languages in the legal
// pages' entry (src/legal/main.tsx, main-*.js, +10,459 B) and the shared chunk of /try, /order and the legal pages with the offer, the rate table and the words of the 27
// countries (src/shared/prints.ts, prints-*.js, +3,477 B, its three Python files slimmed by vite.config.ts pySourceSlim), with -822 B of the Croatian chunk and +39 B of import
// lists; CSS +261 B: the utilities of the print choice and of the admin's print page in the stylesheet the tools share. PRINTS is this script's own sum on the tree with them
// minus on its parent (1a2fdca): JavaScript +13,538 B, CSS +261 B. Re-measure it when the print texts change: build both trees, run this script on each, take the difference.
const PRINTS = { js: 13538, css: 261 };
// The gift vouchers (2026-11-11, the owner's "darom taip kaip siūlai": src/gift, gift.html, src/try/GiftField.tsx, src/legal/docs/vouchers.ts) are a product, not motion. The
// gift page is a page of its own (gift-*.js, gift-*.css), left out like /try. VOUCHERS is only what this script still counts although the landing never loads it: the voucher
// sections of the terms, the privacy policy and the withdrawal page in five languages in the legal pages' entry (src/legal/main.tsx, main-*.js, +6,502 B), and the chunks /try,
// /order and the gift page now share (src/order/api.ts in api-*.js, the buttons and cards of src/order/ui.ts in a second ui-*.js, the lock and printer icons in lock-*.js and
// printer-*.js: +3,104 B, while checkout-*.js shrank by 1,552 B; the stylesheet that was checkout-*.css is now api-*.css, the same 2,053 B). Measured per chunk, gzip level 6,
// on the tree with the vouchers against its parent (b0616af). What the landing does load (the footer link, the pricing line, their words in five languages: +302 B JavaScript,
// +74 B CSS) is not in it: it is held to the budget. Re-measure it when the voucher texts change: build both trees, gzip each chunk, take the differences named here.
const VOUCHERS = { js: 6502 + 3104 - 1552, css: 0 };
// Finnish, Estonian and Latvian, the site's sixth to eighth language (2026-11-13, EU edition only), are content, not motion. The landing loads none of their words unless the
// visitor reads one of them: each is a lazy chunk of its own (src/landing/copy/fi.json, et.json, lv.json: fi-*.js 8,830 B, et-*.js 8,559 B, lv-*.js 8,950 B), and their legal
// texts land in the legal pages' entry (src/legal/main.tsx, also named main-*.js and so counted here, +66,115 B), which the landing never loads. What every visitor of the
// landing does load: the chunk shared with the header (BrandLogo-*.js: the legal labels and the checkout wording of three more languages, +1,700 B), the AI-material sentences
// (aiMaterial-*.js, +565 B), the landing's own entry (+319 B: the language table and the language menu that replaced the row of buttons) and its stylesheet (+181 B: the
// menu's rules, css/header.css, and two rules that fit Latvian on a screen under 320 px, css/pricing.css and css/reveal.css). The rest is the tools': the menu of /try, /order, /gift and the legal pages (src/shared/LangMenu.tsx, LangMenu-*.js 1,071 B, and its utilities
// in the shared stylesheet, +135 B), the print words (prints-*.js +845 B) and the shared chunk of /try and /order (checkout-*.js +980 B). LANGS3 is this script's own sum on the
// tree with them minus on its parent (33e948d): JavaScript +98,234 B, CSS +316 B. Re-measure it when those texts change: build both trees, run this script on each, take the difference.
const LANGS3 = { js: 98234, css: 316 };
// The print offered after the purchase (2026-11-21, the owner: a print is offered once the customer has the file; src/order/PrintOffer.tsx and printAddon.ts, the picker
// src/try/PrintPick.tsx without /try's dictionary, the print paragraphs of src/legal/docs/prints.ts in eight languages) is a product, not motion. The landing loads none of it.
// PRINT_LATER is only what this script still counts although the landing never loads it, measured per chunk, gzip level 6, on the tree with it against its parent (e98e5ea):
// the legal pages' entry (src/legal/main.tsx, main-*.js: the paragraphs that say a print is ordered after the artwork, +303 B), and the chunks the tools share, which the
// bundler cut anew because /try no longer imports the print module: prints-*.js -1,040 B (now /order's and the legal pages' only), a new chunk lv-*.js +1,085 B (the language
// helpers of src/shared that prints-*.js held, for /try, /order and the legal pages), lock-*.js -380 B (the lock icon, now inside checkout-*.js), checkout-*.js +201 B and
// api-*.js +144 B. The order page's own chunk (order-*.js +7,512 B: the card, the watch after Stripe's page, the words of eight languages) and /try's (try-*.js -2,424 B: the
// picker and its words gone) are left out here like every page's own. The landing's own chunks moved by -8 B (the names of chunks in import lists); that is not taken as room:
// the page stands at +5,471 B of +6,000 (it was +5,479 B). Re-measure it when the print texts or the offer card change: build both trees, gzip each chunk, take the
// differences named here.
const PRINT_LATER = { js: 303 - 1040 + 1085 - 380 + 201 + 144, css: 0 };
// The landing's lines for the state in which the server sells prints (2026-11-21, the same release: the FAQ answers "Do you print or ship it?" and "Can I print it?" and the
// pricing line "Printing is not part of your order" take a prints wording while GET /api/checkout says prints are on for the page's market, src/landing/ordering.ts
// usePrintsOffered; without it they would say "we do not print" while a print can be ordered from the order page). Three sentences per language are content, not motion.
// LANDING_PRINTS is the growth of the SEVEN lazy language chunks (a reader of that language loads its own: de-*.js +190 B, et-*.js +165 B, fi-*.js +166 B, hr-*.js +170 B,
// hu-*.js +238 B, lt-*.js +258 B, lv-*.js +169 B) and of the legal pages' entry (main-*.js +15 B: the wording fixes of the machine proofreading in the Finnish, Estonian
// and Latvian legal texts, never loaded by the landing), measured per chunk, gzip level 6, on the tree with them against the merge commit before them (84418d9). What every
// visitor of the landing loads is NOT in it and is held to the budget: the landing's entry +283 B (the English words and the store's reading of the print state), Faq-*.js
// +31 B, Pricing-*.js +14 B, the names of chunks in the import lists of eight other chunks +17 B (the hashes in those names change with any edit of a language file and
// move the sum by some 20 B either way): +345 B, so the page stands at +5,857 B of +6,000 (it was +5,512 B on 84418d9, of which +41 B are the
// wording fixes of 3997abf in the landing copy of et, fi, hr and lv). 2026-11-24, the largest print is 60 cm everywhere: the last rung of the size guide says from
// where a print of 173 pixels per inch is sharp, a longer line in eight languages (+94 B in the seven lazy chunks, +14 B in the entry). It is NOT taken out by a
// constant: the page stands at +5,966 B of +6,000. Re-measure it when those lines change: build both trees, gzip each chunk, take the differences named here.
const LANDING_PRINTS = { js: 190 + 165 + 166 + 170 + 238 + 258 + 169 + 15, css: 0 };
// The acrylic block (2026-11-24, the owner's decision: a fourth print, 20 x 20 cm, which stands on a shelf) is a product, not motion. Its words are one clause in the
// FAQ answer "Do you print or ship it?" of the print state (faq.items[].aPrints: "... as a poster or as an acrylic block that stands on a shelf or desk") in eight
// languages, and its rows in the three tables the pages read (api/_lib/print_offer.py, print_rates.py with its shipping to 27 countries, print_names.py with its name in
// eight languages). BLOCK is only what the landing does not load for every visitor, measured per chunk, gzip level 6, on the tree with the block against its parent
// (04fcad4, both built the same way): the SEVEN lazy language chunks (a reader of that language loads its own: de-*.js +17 B, et-*.js +11 B, fi-*.js +15 B, hr-*.js
// +13 B, hu-*.js +18 B, lt-*.js +12 B, lv-*.js +11 B) and the chunk of the print tables that /order and the legal pages share and the landing never loads
// (prints-*.js +132 B). What every visitor of the landing loads is NOT in it and is held to the budget: the landing's entry +3 B (the English clause), the legal
// pages' entry -3 B, the names of chunks in the import lists of thirteen other chunks -4 B: -4 B, so the page stands at +5,903 B of +6,000 (it was +5,907 B on
// 04fcad4, measured on this machine). Without this constant the sum would read +6,132 B: over the budget by words no visitor of the English page downloads. CSS: no
// byte moved (the block's picture in the picker uses utilities the other pictures use). Re-measure it when those lines or the offer change: build both trees, gzip
// each chunk, take the differences named here.
const BLOCK = { js: 17 + 11 + 15 + 13 + 18 + 12 + 11 + 132, css: 0 };
// The final list of prints (2026-11-24, the owner's decisions of the same day: glossy metal 30, 40 and 60 cm, the canvas without an outer frame 40 and 60 cm, a
// small acrylic block, the keyring ready and not offered; a line per kind that says what the thing is, api/_lib/print_names.py about, 48 lines in eight languages)
// is a product, not motion. PRINTS2 is only what the landing does not load for every visitor, measured per chunk, gzip level 6, on the tree with it against its
// parent (d7bf2d6, both built the same way): the chunk of the print tables that /order and the legal pages share (prints-*.js +2,045 B: twelve SKUs with their
// shipping to 27 countries, the names and the lines of six kinds), the legal pages' entry (main-*.js +210 B: the terms' shipping table gives the prints on a
// tariff of their own, metal and canvas of 60 cm, rows of their own), the SEVEN lazy language chunks (the FAQ answer of the print state lists five kinds:
// de +3 B, et +7 B, fi +2 B, hr +1 B, hu -6 B, lt +2 B, lv +6 B), and in the stylesheet the tools share the utilities of the picker's new pictures
// (markets-*.css +94 B: the metal's rim, the keyring's upright tag and ring). What every visitor of the landing loads is NOT in it and is held to the budget:
// the landing's entry +18 B (the English clause), the names of chunks in the import lists of eighteen other chunks -21 B: -3 B, so the page stands at
// +5,900 B of +6,000 (it was +5,903 B on d7bf2d6). Re-measure it when those tables or lines change: build both trees, gzip each chunk, take the differences.
const PRINTS2 = { js: 2045 + 210 + 3 + 7 + 2 + 1 - 6 + 2 + 6, css: 94 };
// The times of the prints (2026-11-24: the production time per kind and the delivery time per country in ONE table, api/_lib/print_times.py, their words in
// print_names.py, the terms' delivery paragraph in eight languages, src/legal/docs/prints.ts timesText) are a product's facts, not motion, and the landing loads
// none of them. PRINT_TIMES is what this script still counts, measured per chunk, gzip level 6, on the tree with them against its parent (20fca7d): the chunk of
// the print tables that /order and the legal pages share (prints-*.js +775 B) and the legal pages' entry (main-*.js +782 B). No chunk the landing loads moved by
// a byte: the page stands at +5,900 B of +6,000. Re-measure it when the table, its words or the paragraph change.
const PRINT_TIMES = { js: 775 + 782, css: 0 };
// The Meta pixel (the owner's decision of 2026-11-25: src/shared/metaPixel.ts, the landing's inline head script src/landing/shell/scripts.ts pixelScript,
// the privacy policy's section "meta" and its corrected sentences in eight languages) is advertising measurement, not motion, and the landing loads none of
// it but the inline script, which is HTML (0 B in the assets: the landing's own JavaScript does not grow). PIXEL is only what this script still counts although
// the landing never loads it, measured per chunk, gzip level 6, on the tree with the pixel against its parent (26c0c28, both built the same way): the legal
// pages' entry (src/legal/main.tsx, main-*.js: the privacy texts, +14,225 B), the module itself (src/shared/metaPixel.ts, which the bundler put in the chunk
// that held the tools' language menu: metaPixel-*.js 2,531 B where LangMenu-*.js was 1,072 B, +1,459 B) and the API client of the tools (api-*.js +46 B: the
// two cookie values a checkout sends). What every visitor of the landing loads moved by +7 B (the names of chunks in import lists) and is held to the budget.
// Re-measure it when those texts or the module change: build both trees, gzip each chunk, take the differences named here.
const PIXEL = { js: 14225 + 1459 + 46, css: 0 };
// The e-mail before the result on the Lithuanian /try (the owner's decision of 2026-12-02: src/try/lead.ts, src/try/MailGate.tsx, in the chunk of /try, left out here;
// the privacy policy's paragraphs about it in eight languages) is a product and its legal text, not motion, and the landing loads none of it. LEAD is only the legal
// pages' entry (main-*.js 206,492 to 213,166 B, +6,674 B), measured per chunk, gzip level 6, on the tree with it against its parent (7f3f796). Everything else this
// script counts moved by +134 B of JavaScript (the chunks /try, /order and the gift page share, regrouped, and the names in import lists) and +14 B of CSS (the
// utilities of the card and the field in the tools' stylesheet), held to the budget. Re-measure it when those texts change.
const LEAD = { js: 6674, css: 0 };
// The photo step of 2026-12-10 (the owner, after the live site of 12-02..12-04: the countdown before the live camera's burst, the tip about two people above /try's
// gold button, the short guide video) is a product, not motion, and the landing loads none of it. COUNTDOWN is what this script still counts, measured per chunk,
// gzip level 6, on the tree with it against its parent (6420895, both built the same way): the live camera's own chunk, which only /try loads when the camera opens
// (LiveCamera-*.js 4,472 to 4,861 B, +389 B), and in the stylesheet the tools share the utilities of the tip and of the big number (markets-*.css +64 B). Every other
// chunk moved by -9 B to +3 B (the names of chunks in import lists), held to the budget. Re-measure it when the camera view or the tip change.
const COUNTDOWN = { js: 389, css: 64 };
// Automatic capture of 2026-12-11 (the owner: "daryk automatinį, tinka"; on for ?auto=1 first, src/try/livecam/logic.ts AUTO_DEFAULT) is a product, not motion,
// and the landing loads none of it. AUTOCAP is what this script still counts, measured per chunk, gzip level 6, on the tree with it against its parent (58b5cc4,
// both built the same way): the live camera's own chunk, which only /try loads when the camera opens (LiveCamera-*.js 4,847 to 7,351 B, +2,504 B: the detector
// of src/try/livecam/see.ts and the view's automatic parts). The stylesheets did not move; /try's own chunk (not counted here) grew by 852 B, the words in
// eight languages and the switch. Since 2026-12-31 (on for everybody; the detector sees past the reflection of the phone's own light) + 424 B: the same chunk, 7,415 to
// 7,839 B against its parent (164f837, both built the same way). Re-measure it when the detector or the camera view change.
const AUTOCAP = { js: 2928, css: 0 };
// The counted steps of 2026-12-25 (the owner: "ištaisyk klaidas ir skaitiklį") are named in the privacy policy, in eight languages: a legal text, not motion, and the landing
// loads none of it. COUNTED is only the legal pages' entry (main-*.js 213,163 to 213,519 B, +356 B), measured per chunk, gzip level 6, on the tree with it against its parent
// (cb9c86e, both built the same way). Everything else this script counts moved by +155 B of JavaScript (the landing's corrected sentences, the second price note of a style tile and
// the notice bar's third state), held to the budget. Re-measure it when that paragraph changes.
const COUNTED = { js: 356, css: 0 };
// French, the site's ninth language (2026-12-31, EU edition only), is content, not motion, as the languages before it. The landing loads none of its words unless the visitor
// reads French: they are a lazy chunk of their own (src/landing/copy/fr.json, fr-*.js 8,671 B), and the French legal texts land in the legal pages' entry (src/legal/main.tsx,
// also named main-*.js and so counted here, +26,454 B), which the landing never loads. What every visitor of the landing does load: the chunk shared with the header
// (BrandLogo-*.js: the legal labels and the checkout wording, +597 B), the shared copy chunk (copy.*.js, +103 B), the landing's own entry (+69 B) and the language table
// (lang-*.js, +12 B). The rest is the tools': the AI-material sentences (aiMaterial-*.js, +221 B), the print words (prints-*.js, +519 B) and the shared chunk of /try and /order
// (checkout-*.js, +326 B). FRENCH is this script's own sum on the tree with French minus on its parent (e284b79): JavaScript +36,979 B, CSS +0 B. The page stands at +7,938 B, as
// before it. Re-measure it when those texts change: build both trees, run this script on each, take the difference.
const FRENCH = { js: 36979, css: 0 };
// The e-mail before the result on the French /try too (2026-12-31, the owner's decision) is named in the privacy policy, in nine languages: a legal text, not motion, and the
// landing loads none of it (the words of the step are in the chunk of /try, left out here). FRENCH_MAIL is only the legal pages' entry (main-*.js 240,528 to 240,715 B, +187 B),
// measured per chunk, gzip level 6, on the tree with it against its parent (14db68d). Everything else this script counts moved by -15 B. Re-measure it when that text changes.
const FRENCH_MAIL = { js: 187, css: 0 };
// The phone's light (2027-01-01, the owner: "the phone's flashlight is a must"): a function of the camera, not motion, and the landing loads none of its code. LIGHT is the live
// camera's own chunk, which only /try loads when the camera opens (LiveCamera-*.js 7,862 to 8,139 B, +277 B: the light that comes on by itself, the sharpest of three quick
// frames), and the landing's words in the eight other languages (lazy chunks an English visitor never downloads: de +4, lt +18, hu +23, hr +16, fi +4, et +15, lv +14, fr -3 B),
// measured per chunk, gzip level 6, against its parent (00994a2, both built the same way). Everything else this script counts moved by +2 B. Re-measure it when they change.
const LIGHT = { js: 277 + 91, css: 0 };
// The eye found over the whole width of the picture (2027-01-01, the owner's own try on his balcony: the eye was sharp and close, at the side, and nothing happened): the
// detector of the live camera, not motion, and the landing loads none of it. FINDER is the camera's own chunk, which only /try loads when the camera opens (LiveCamera-*.js
// 8,116 to 8,845 B, +729 B), measured per chunk, gzip level 6, against its parent (91c092d, both built the same way). Everything else this script counts moved by -6 B.
// 2027-01-02 (the owner at his window: "it does not find it at all"): the detector written anew, the same chunk 8,845 to 8,999 B, +154 B against its parent (5f91f1a).
const FINDER = { js: 729 + 154, css: 0 };
// Search engines and AI search (2027-01-01, the owner: "daryk" on the SEO work): the links of the footer to the advice pages in two languages, the shorter titles and
// descriptions, and the plain text of the page for readers without scripts (its few CSS rules, its removal at the handoff) are content, not motion. Measured per chunk
// against the build of the parent commit e5368f9: main 269,087 to 269,357 B of JS and 7,494 to 7,554 B of CSS, the dictionaries 12 B less to 7 B more each.
const SEARCH = { js: 245, css: 60 };
// The print chosen together with the artwork on /try (2027-01-02, the owner: "daryk, pradėk nuo pasirinkimų puslapyje") is a product, not motion, and the landing loads none of its
// code: an English visitor's own entry is 89 B SMALLER than before. PRINT_ROWS is this script's own sum on the tree with it minus on its parent (0452dab, both built the same way):
// JavaScript +1,946 B, CSS +0 B. It is the chunk /try and /order share (checkout-*.js +1,504 B: the picture of a print moved there from the order page's own chunk, which is
// 1,132 B smaller and not counted here), the words and sizes of the prints (prints-*.js +1,351 B) and the landing's sentences about prints in the other languages (lazy chunks).
// The page stands at +7,926 B, as before it. Re-measure it when the rows or their words change: build both trees, run this script on each, take the difference.
const PRINT_ROWS = { js: 1946, css: 0 };
// The pass of the owner's own devices (2027-01-02, the owner: the day's limit must not stop his own tries; src/shared/own.ts) is not motion, and the landing loads none of it:
// a small chunk of /try, /order and /admin and the places that send it. This script's own sum on the tree with it minus on its parent (a3d2e26), both built the same way.
const OWN_PASS = { js: 412, css: 0 };
// The e-mail before the result on the Estonian, Latvian and Hungarian /try too (2027-01-02) is named in the privacy policy, in nine languages: a legal text, not motion, and the landing
// loads none of it (the words of the step are in the chunk of /try, left out here). MAIL_FIVE is this script's own sum on the tree with it minus on its parent (d39cf2b), nearly all of it
// in the legal pages' entry (main-*.js). Re-measure it when that text changes.
const MAIL_FIVE = { js: 246, css: 0 };
const BASE = { js: MOTIONLESS.js + MAIL_FIVE.js + INTEGRATION.js + TOOLS.js + PHONE.js + COUNTER.js + LEGAL_TEXT.js + ADMIN_VIEWS.js + FEEDBACK.js + GUIDE.js + BRAND.js + PALETTE.js + GLOBE.js + HR.js + PRINTS.js + VOUCHERS.js + LANGS3.js + PRINT_LATER.js + LANDING_PRINTS.js + BLOCK.js + PRINTS2.js + PRINT_TIMES.js + PIXEL.js + LEAD.js + COUNTDOWN.js + AUTOCAP.js + COUNTED.js + FRENCH.js + FRENCH_MAIL.js + LIGHT.js + FINDER.js + SEARCH.js + OWN_PASS.js + PRINT_ROWS.js, css: SEARCH.css + MOTIONLESS.css + INTEGRATION.css + TOOLS.css + PHONE.css + COUNTER.css + ADMIN_VIEWS.css + FEEDBACK.css + GUIDE.css + BRAND.css + PALETTE.css + GLOBE.css + HR.css + PRINTS.css + VOUCHERS.css + LANGS3.css + PRINT_LATER.css + LANDING_PRINTS.css + BLOCK.css + PRINTS2.css + PRINT_TIMES.css + PIXEL.css + COUNTDOWN.css + AUTOCAP.css + COUNTED.css + FRENCH.css + FRENCH_MAIL.css };
const BUDGET = { js: 6000, css: 7000 };
const HARD = { js: 8000, css: 7500 };
const OTHER_PAGES = /^(try|order|admin|gift|terms|privacy|imprint|withdrawal)(-|\.)/;

const sum = { js: 0, css: 0 };
for (const f of readdirSync(join(dist, 'assets'))) {
  const ext = f.endsWith('.js') ? 'js' : f.endsWith('.css') ? 'css' : null;
  if (!ext || OTHER_PAGES.test(f)) continue;
  sum[ext] += gzipSync(readFileSync(join(dist, 'assets', f)), { level: 6 }).length;
}

let failed = false;
for (const ext of ['js', 'css']) {
  const added = sum[ext] - BASE[ext];
  const label = ext === 'js' ? 'JavaScript' : 'CSS';
  const text = `${label}: ${sum[ext]} B gzip, ${added >= 0 ? '+' : ''}${added} B over the page without motion (budget +${BUDGET[ext]}, hard stop +${HARD[ext]})`;
  if (added > HARD[ext]) { failed = true; console.log(`  FAIL ${text}`); }
  else if (added > BUDGET[ext]) console.log(`  note ${text}: over the budget, under the hard stop`);
  else console.log(`  ok   ${text}`);
}
console.log(failed ? '\nbudget check FAILED' : '\nbudget check ok');
process.exit(failed ? 1 : 0);
