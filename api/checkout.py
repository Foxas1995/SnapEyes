# -*- coding: utf-8 -*-
"""/api/checkout: opens the Stripe payment page for an order whose eyes are uploaded (/api/order action "draft").

GET  /api/checkout
     {ok, open, currency, prices, market, markets, max_eyes, styles, orderable_max_eyes, consent: {version, en, de, lt, hu, markets}, country, suggest}: whether
     ordering is open on this deployment (Stripe and storage configured), the price lists the server charges (currency
     and prices: the default market's, as before markets existed; markets: {key: {currency, prices}} of every market
     the site sells in, api/_lib/markets.py), and the exact withdrawal-waiver text the checkbox must show (en, de, lt,
     hu: the EU text, also the Hungarian edition's; markets: {"au": {en, de}, "us": {en}}, the text of a market that has
     its own, pay.ACL_MARKETS and pay.US_MARKETS, in the languages of its edition). country:
     the visitor's country as Vercel names it (x-vercel-ip-country, "" when unknown) and suggest: a sellable market
     for that country other than the default one, or null. Only a hint the page may offer; it never picks the market.
     Nothing secret, nothing per order.
     styles: the public catalogue (api/_lib/catalogue.py public_catalogue): only the styles at preview or live, each with the effective stage per eye
     count it has at those stages (the owner's override in the admin page lowers it; a held, planned or retired style is never listed); orderable_max_eyes: the
     largest eye count some style can be ordered for now (0 when nothing can). The landing page, the buy card and the picker print the number of eyes and
     the list of styles from here, never from a text; the terms of sale print neither (they are a build-time text). max_eyes stays the structural limit (8).
POST /api/checkout {order, k, eyes: 1-8, style, layout, names (a list, or the old string "Anna;Max"), date, opts {swap, rotate, look}, title, plan8, plan8_core,
                    lang: "en"|"de"|"lt"|"hu"|"hr", market, consent_digital: true (the US market only)}
     market: one of the markets the site sells in ("eu" when missing; one that is not offered, or any other value:
     400). lang: the page's language when the market's edition of the legal texts has it (the Australian one: en, de;
     the US one: en), else "en": the order, its consent text and its emails are in that language. The server computes the price from eyes, style and market (a price or currency sent by the client is
     ignored), on the US market refuses without the withdrawal waiver and records the consent's version, time and text fingerprint
     (every other market since the owner's decision of 2026-11-25, the second one of that day: the consent of the kind "by_terms", {kind, version: the terms' date, at, lang, box: false}),
     creates a Stripe Checkout Session (mode payment, the market's currency, one line item, the customer's email
     collected by Stripe, Stripe's own page in de or en (en-GB for Australia), the payment methods of the visitor's country (pay.payment_methods, since 2026-11-25), no
     Stripe Tax, no Adaptive Pricing), records market, currency and amount with the order and in the session's
     metadata, and returns its URL.
     Reply 200: {ok, url, order, amount, currency, market, eyes, style, plan8, engine {v, reg, pv}, expires_at}; redirect the browser to url.
     The PLAN (WP12, spec 2.4 and C8): the server recomputes the plan of the order from the draft's sealed eye records (api/_lib/styles/steps.py make_plan:
     the style, layout, applied options, the eyes' ids and sealed profiles, and for the collision family the pixels of the approved previews), stores it in
     order.json (checkout.plan, with engine {v, reg, pv}, the set level gate result and whether the page's plan8 was compared) and writes its plates
     version, engine version and plan8 to the Stripe metadata (pv, ev, plan8; also date, opts and the names as one JSON string). The master step reads that
     plan and never works the geometry out again. plan8 in the request is the page's copy (compose's reply says it): it is only compared, never trusted. plan8_core (compose's reply says it too) is the same
     identity without the choices the pixels decided (steps.py plan8_core): for three to eight eyes compose reads the 768 or 560 px copies of the eyes and this
     route the 1024 px ones, so a choice of the collision family that sits at its threshold can fall the other way. When plan8 differs and plan8_core is equal, the
     two plans differ in nothing but those choices: the server's plan is the plan (it is what the master will draw), the order is recorded with plan8_note
     "pixel_choices" and the page's plan8 (plan8_page), and the customer is not sent round a 409 that would come again at every retry. Any other difference is
     409 plan_changed; a family that does not decide from the pixels never takes this road.
     Errors ({ok: false, reason, error, retry}):
       503 payments_not_configured / storage_not_configured   ordering is not open on this deployment (no Stripe,
                                a live key without the confirmation email, CRON_SECRET or complete legal texts, a
                                test key on production: pay.ordering_problem())
       403 bad_link             order and k do not match
       409 withdrawn            the customer withdrew this order (/api/order action withdraw): start a new one
       400                      bad eyes, an unknown style or layout, bad options (L.run's sentence); bad_words {why, field, chars}: a name or a date over
                                its limit or with a letter the artwork font cannot draw (names: one per eye, 24 characters, 200 in all; date: 20);
                                consent_required without the waiver
       409 style_unavailable    {style, eyes, why}: the style is known but cannot be bought for these eyes now. why: eyes (it does not take that
                                many), stage (it is not live: it opens soon, it was taken back, its look is not live), gate and reseal (a hard
                                style and an eye whose sealed gate failed or has none: retake or make the preview again; the SEALED value of the
                                draft decides, nothing is measured again), bar_pupil (the collision family draws no bar pupil), plates (a 4K plate
                                the plan will draw is not in storage: found before payment, never after), capacity (the plan's time or memory
                                need can never fit one call at the slow factor in force). Nothing was created. The admin counts the demand.
       409 plan_changed         {plan8, engine}: the plan8 the page sent is not the one the server made of the same draft (and, for the collision family,
                                its plan8_core is not the server's either): show the preview again (retry true); nothing was created
       503 storage_busy         the owner's style switch (or a plate, or the draft) could not be read: never read as live
       409 already_paid         the order is paid, or an earlier checkout of it was completed and its payment is
                                still settling (settling: true); order_url says where it lives
     Before a new session is made, the order's earlier sessions are expired at Stripe (one payable session per
     order); one that turns out paid is recorded and answered 409 already_paid.
       409 eyes_missing         eyes 1..n are not all uploaded (missing: [n, ...]); upload them and ask again
       410 draft_expired        the order is older than 24 h (less than 32 min left): start a new one
       503 payments_busy        Stripe did not answer; retry
       502 payments_error       Stripe refused the request; not retryable, logged
       409 price_changed        (only when the request carried "shown") the price the page showed is not what would be
                                charged now: {amount, prices, currency, market[, exp_token]} is the current one; nothing was
                                created

Price experiments (api/_lib/abtest.py, api/_lib/experiments.py; none runs unless the owner switched it on in the admin page):
GET /api/checkout while one runs and ordering is open: without a visitor id the reply only adds "exp_markets" (the markets
     that run one: the page creates an id only for those); with the id in the header X-Snapeyes-Visitor (32 hex characters,
     made by the page, never in a URL) it holds the ladders of the visitor's variant in "markets" (and "prices" for the
     default market), "experiments": [{key, variant, markets, run}] and the signed "exp_token". Nothing running: the reply
     is exactly the old one.
POST /api/checkout {..., exp_token, shown}: the price comes from the verified token only ("shown" is checked, never used);
     no valid token for a running experiment of the order's market: the standard ladder. Errors as above.
POST /api/checkout {exp_event: "visit" | "preview", exp_token, market[, eyes, style]}: the page's once-per-visitor funnel
     beacon (no order, no Stripe): {ok, counted}.

The anonymous counter (api/_lib/counter.py; none of it runs when SNAPEYES_COUNTER is off):
GET /api/checkout also answers counter: true or false, whether the pages should send their beacons.
POST /api/checkout {hit: "landing" | "try" | "photo" | "result" | "soon" | "buy" | "order", camp, lang, market[, took, eyes, style]}: one step a page reached, with the campaign
     code (camp: "src|med|cmp|trm|cnt", short codes) and the page's language and price market. No order, no Stripe, always {ok, counted}; a robot, an unknown step, a client
     that sends too many or an instance past its day ceiling is not counted.
GET /api/checkout also answers feedback: true or false, whether /try offers its feedback box (api/_lib/feedback.py; SNAPEYES_FEEDBACK).
POST /api/checkout {feedback: {w: "result" | "retake", c: <one of that place's six chips>[, x: the style on screen or the block reason, eyes, t: a text of up to 300 characters, hp: ""]}, camp, lang, market}:
     an anonymous answer. No order, no Stripe, always {ok, counted, text} (text: kept, none, dropped, lost); a robot, a filled honeypot, a client that sends more than four in ten minutes or an
     instance past its ceiling is not counted. A text with contact details, a link or noise is not kept (the answer still counts); the texts are deleted after 90 days.
Prints (api/_lib/prints.py; nothing of it shows while the owner's switch in the admin page is off, the default):
GET /api/checkout also answers prints (only while they can be bought: absent otherwise): {on: true, currency, markets, products: [{id, kind, cm, price, ship: {country: cents}}]} (the
     prices and the shipping per country in euro cents, VAT of the print partner included in the shipping, nothing added by us), and consent.print:
     {en, de, lt, hu, hr}, the exact text of the print box.
POST /api/checkout {..., print: {product, country}, consent_print: true[, print_shown]}: the order adds that print. The server prices it (the product's
     price and its shipping to that country), Stripe collects the delivery address for that one country and adds the shipping line, and the
     reply also carries print {product, country, price, ship} and total (what Stripe charges). Errors: 409 print_unavailable {why: off,
     not_configured, market, product, country}, 400 print_consent_required, 409 print_price_changed {print} (only with print_shown). An order
     without print is exactly what it was before.
A print bought AFTER the artwork (api/_lib/prints.py, the add-on; Vercel Hobby allows no function of its own, so it is a branch of this route as the gift voucher is):
POST /api/checkout {addon: {order, key}, print: {product, country}, consent_print: true[, print_shown], lang}: the Stripe payment page of a print for an order that is paid and
     delivered and has none (the order page's offer; the order link is the authentication). Reply 200: {ok, url, order, print {product, country, price, ship}, total, currency,
     expires_at}. Errors: 403 bad_link, 409 print_not_offered {why: not_paid, has_print, test_payment, withdrawn, deleted, not_ready, review, refunded[, settling]},
     409 print_unavailable {why: off, not_configured, market, product, country}, 400 print_consent_required, 409 print_price_changed {print} (only with print_shown).
     Nothing of the order's own checkout is touched: no session of the artwork is closed or made, order.json is not written.
GET /api/checkout?addon=<session id>&o=<order>&k=<key>: the order page's question after that payment, until the print is on record: {ok, state: paid (with print, the order
     page's print block) | extra | pending | processing | expired | unknown}. A paid session is recorded by this call when the webhook has not arrived yet.
The e-mail before the result on the /try of five languages (lead.LANGS) and its letters (2026-12-02, 2026-12-31 and 2027-01-02, the owner; api/_lib/lead.py, switch SNAPEYES_LEADS): POST /api/checkout
     {lead: {do: "start" | "eye" | "art" | "open", ...}, lang, market} stores the e-mail, the sealed eyes and opens a letter's link; GET or POST
     /api/checkout?unsub=<token> takes an address off the letters and answers a tiny page.
Every other POST of the site may carry camp too (analyze, deglare, enhance, compose, this route's checkout): iris.run turns it, with the user agent and the country header, into the classes the usage
events carry (iris.ctx()). The order record keeps the code (checkout.camp, and camp in paid.json) and the Stripe session's metadata `src`, so an order and its revenue are tied to a source.
The Meta pixel (the owner's decision of 2026-11-25, api/_lib/meta.py): the three checkouts (the artwork, {gift}, {addon}) may carry fbp and fbc, the values of the
_fbp and _fbc cookies (src/shared/metaPixel.ts metaIds). While META_CAPI_TOKEN is set they go, with the IP address and the user agent of the request, into the
session's metadata (fbp, fbc, cip, cua), for the Purchase the server sends Meta once the payment is recorded; without it they are dropped.
"""
import os, re, sys, time, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler
from _lib import iris as L
from _lib import store
from _lib import pay
from _lib import abtest
from _lib import catalogue
from _lib import counter
from _lib import feedback
from _lib import lead
from _lib import prints
from _lib import voucher
from _lib import meta as MC
from urllib.parse import urlsplit, parse_qs


def country_hint(value):
    """(country, suggested market) from Vercel's x-vercel-ip-country: a sellable market other than the default one
    that names this country (api/_lib/markets.py countries), else None. A hint only: nothing is priced by it."""
    cc = value.strip().upper() if isinstance(value, str) and re.fullmatch(r"\s*[A-Za-z]{2}\s*", value) else ""
    for m in pay.SELECTABLE:
        if (m != pay.DEFAULT_MARKET and cc and cc in (pay.MARKETS[m].get("countries") or ())
                and pay.market_currency(m) != pay.market_currency(pay.DEFAULT_MARKET)):
            return cc, m
    return cc, None


def info(body, country=None):
    cc, suggest = country_hint(country)
    out = {"ok": True, "open": pay.ordering_open() and store.configured(),
            "currency": pay.market_currency(pay.DEFAULT_MARKET).upper(), "prices": pay.price_list(pay.DEFAULT_MARKET),
            "market": pay.DEFAULT_MARKET,
            "markets": {m: {"currency": pay.market_currency(m).upper(), "prices": pay.price_list(m)} for m in pay.SELECTABLE},
            "max_eyes": pay.MAX_EYES,
            # the run-time catalogue (not strict: a page-facing answer, capped at preview when the owner's switch cannot be read, never live on a guess)
            "styles": catalogue.public_catalogue(), "orderable_max_eyes": catalogue.orderable_max_eyes(),
            "consent": dict({"version": pay.CONSENT_VERSION}, **{lang: pay.CONSENT_TEXT[lang] for lang in pay.LANGS},
                            markets={m: {lang: pay.consent_for(m, lang) for lang in pay.edition_langs(m)}
                                     for m in pay.SELECTABLE if pay.own_consent_market(m)}),
            "country": cc, "suggest": suggest,
            # whether the anonymous counter counts here (the switch SNAPEYES_COUNTER, somewhere to keep the counts, the daily clean-up): the pages send their beacons only when it does
            "counter": counter.on(),
            # whether /try offers the anonymous feedback box (the switch SNAPEYES_FEEDBACK, somewhere to keep the answers, the daily clean-up that deletes the texts)
            "feedback": feedback.on()}
    # prints (api/_lib/prints.py): only while the owner's switch is on and merchOne is configured; the exact text of the print box beside them
    # (absent while they are off: the reply is then exactly what it was before prints existed)
    p = prints.public_info()
    if p.get("on"):
        out["prints"] = p
        out["consent"]["print"] = dict(prints.PRINT_CONSENT_TEXT)
    return out


def _engine(plan):
    return {"v": plan.get("engine_v"), "reg": plan.get("reg"), "pv": plan.get("pv")}


def _page8(body):
    """The plan8 the page sent, as the order records it (trimmed, lower case, at most 16 characters: it is the page's text, never trusted)."""
    v = body.get("plan8")
    return v.strip().lower()[:16] if isinstance(v, str) else ""


def freeze_plan(order, rec, spec, body, drafts):
    """The plan of this order, frozen for the master (WP12; spec 2.4, C8, ED12, ER3): (plan, gate, shown, note). Every refusal is a 409 and nothing is created
    before it. drafts: the order's draft eye records, which carry the eye id and the sealed profile of each eye (written from the seal, never from the page).

      1. the gate and the pupil of the SEALED profile decide for a hard style (catalogue.why_unavailable: gate, reseal, bar_pupil); nothing is measured
         again. An advisory style is bought on a failing eye: that is recorded (gate, "ordered after failure"), not refused. Hard styles are Universe, the
         pairs, the families and, since 2026-10-14, Clean Iris and Celestial Gold (styles_registry.py gate): a set whose eye fails the lid rule is refused
         for them here, 409 style_unavailable, why gate, before anything is closed or created;
      2. make_plan recomputes the plan from those records (the collision family from the pixels of the approved previews: a plan made without them is
         refused as reseal, because nothing would freeze what the preview showed; a bar pupil the profile did not show is bar_pupil);
      3. the page's plan8, when it sends one, must be the server's (409 plan_changed: the page shows the preview again), except that a family that decides from
         the pixels (the collision family) takes the server's plan when only the pixel choices differ and the page's plan8_core is the server's (the fourth value
         of the answer: "pixel_choices", else None: the page's copies of the eyes are smaller than the ones read here, WP7B's open item);
      4. every 4K plate the plan will draw is in storage now (409 plates, not a hold after payment), and the plan can ever fit one call at the slow factor
         in force (409 capacity: a refusal that can never succeed is a configuration error, and is found here, not retried as busy after payment)."""
    from _lib import styles as ST
    from _lib.styles import steps as SP
    from _lib.styles import gate as GATE
    style, n = spec["style"], spec["eyes"]
    eyes = [{"eye_id": d.get("eye_id"), "profile": d.get("profile") if isinstance(d.get("profile"), dict) else None} for d in drafts]
    profiles = [e["profile"] for e in eyes]
    why = catalogue.why_unavailable(style, n, [p or {} for p in profiles])
    if why:
        raise pay.unavailable(style, n, why)
    rule = (catalogue.engine_for(style, n) or {}).get("gate_rules") or "lid"
    r = GATE.set_result(profiles, rule)
    gate = "ok" if r["ok"] is True else ("unknown" if r["ok"] is None else r["first"]["why"])
    plan_spec = {"style": style, "layout": spec["layout"], "eyes": n, "opts": spec.get("opts") or {}, "names": spec.get("names"), "date": spec.get("date")}
    ctx = SP.Ctx(order, plan_spec, rec=rec, eyes_from="draft")
    try:
        plan = SP.make_plan(plan_spec, eyes, irises=SP.plan_irises(ctx, eyes))
    except SP.Hold as h:
        raise pay.unavailable(style, n, "bar_pupil" if h.reason == "design_changed" else "stage") from None
    if plan.get("decided") is False and ST.wants_eyes({"style": style, "eyes": n}):
        raise pay.unavailable(style, n, "reseal")
    shown = body.get("plan8")
    note = None
    if shown is not None and not catalogue.is_legacy(style):
        if not (isinstance(shown, str) and shown.strip().lower() == plan["plan8"]):
            core = body.get("plan8_core")
            if ST.wants_eyes({"style": style, "eyes": n}) and isinstance(shown, str) and isinstance(core, str) and core.strip().lower() == SP.plan8_core(plan):
                note = "pixel_choices"        # the same order, layout, options and eyes: only what the pixels of the page's smaller copies decided differs. The server's plan stands
            else:
                raise store.Answer(409, "plan_changed", "The preview you approved is not the one we would make now. Please look at the preview again.", True,
                                   None, plan8=plan["plan8"], engine=_engine(plan))
    need = plan.get("plates_needed") or []
    if need:
        have = pay.parallel([lambda x=x: store.exists(x["path"], timeout=8.0) for x in need])
        lost = [x["id"] for x, ok in zip(need, have) if not ok]
        if lost:
            # the ids of the plates are the owner's to know (the log), not the customer's: the answer names the style and the reason only (release review, regression-security m5)
            pay.log(f"checkout {order}: {style} for {n} eye(s): {len(lost)} plate(s) not in storage, first {lost[:4]}")
            raise pay.unavailable(style, n, "plates")
    cap = SP.capacity(plan)
    if not cap["ok"]:
        raise pay.unavailable(style, n, "capacity", capacity=cap["why"])
    if len(json.dumps(plan, sort_keys=True)) > SP.RECORD_MAX:
        raise pay.unavailable(style, n, "capacity", capacity="plan_size")
    return plan, gate, shown is not None, note


def checkout(body):
    if "exp_event" in body:      # the price test's anonymous beacon: no order, no Stripe (api/_lib/abtest.py)
        return abtest.beacon(body)
    if "hit" in body:            # the anonymous counter's beacon: no order, no Stripe, always answered 200 (api/_lib/counter.py)
        return counter.hit(body)
    if "feedback" in body:       # the feedback box of /try: six chips and an optional text, no order, no Stripe, always answered 200 (api/_lib/feedback.py)
        return feedback.submit(body)
    if "lead" in body:           # the e-mail before the result on the /try of five languages (api/_lib/lead.py LANGS): no order, no Stripe
        return lead.submit(body)
    if "gift" in body:           # a gift voucher's payment page (api/_lib/voucher.py): no order
        return voucher.buy(body)
    if "addon" in body:          # a print for an order that is paid and delivered (api/_lib/prints.py addon_buy): a payment page of its own, nothing of the order's checkout below
        return prints.addon_buy(body)
    why = pay.ordering_problem()
    if why:
        raise pay.PayNotConfigured(why)
    order, k = body.get("order"), body.get("k")
    rec = pay.load_order(order, k)
    spec = pay.spec_from(body, markets=pay.SELECTABLE)
    # the consent box is asked only where the market's checkout still shows it (pay.consent_box: the US market; the owner's decision of 2026-11-25, the second one of that day)
    if pay.consent_box(spec["market"]) and body.get("consent_digital") is not True:
        raise store.Answer(400, "consent_required", "Please tick the box about the digital file and your right of "
                           "withdrawal.", False)
    # a print (api/_lib/prints.py): priced here from the offer and the rate table, refused while the owner's switch is off; None for the file alone
    part = prints.checkout_part(body, spec)
    n, lang = spec["eyes"], spec["lang"]
    # a price experiment (api/_lib/abtest.py): the ladder of the variant the signed token names, when that experiment runs
    # for this market, else the standard price; the price the page says it showed is only compared with it, never used.
    # Checked before anything is closed or stored: a changed price answers 409 and touches nothing
    exp = abtest.assignment(body.get("exp_token"), spec["market"])
    amount = abtest.price_cents(exp, n, spec["style"], spec["market"]) if exp else pay.price_cents(n, spec["style"], spec["market"])
    abtest.check_shown(body, spec["market"], amount, exp)
    # a gift voucher the customer entered (api/_lib/voucher.py): checked at Stripe before anything is closed or stored (409 voucher_invalid touches nothing)
    # (a value voucher's balance without this order's own reservation for its artwork, which close_open_sessions below gives back)
    gift = voucher.lookup(body.get("voucher"), spec["market"], order, "artwork") if body.get("voucher") not in (None, "") else None
    folder = f"orders/{order}"
    found = pay.parallel([lambda: store.exists(f"{folder}/paid.json", timeout=8.0),
                          lambda: store.exists(f"{folder}/withdrawn.json", timeout=8.0)] +
                         [lambda i=i: store.get_json(f"{folder}/draft/eye_{i}.json", timeout=8.0) for i in range(1, n + 1)])
    if found[0]:
        raise store.Answer(409, "already_paid", "This order is already paid.", False, order_url=pay.order_url(order, k, lang))
    if found[1]:
        raise store.Answer(409, "withdrawn", "This order was withdrawn. Please start a new one.", False)
    found = [found[0]] + found[2:]
    now = time.time()
    # the session ends when the draft does (24 h after the order was made), and always under Stripe's 24 h maximum
    expires = min(pay.expires_at(rec), int(now) + 86400 - 120)
    if expires - now < pay.SESSION_MIN:
        raise store.Answer(410, "draft_expired", "This unpaid order is more than 24 hours old. Please start a new one.",
                           False)
    missing = [i for i, d in enumerate(found[1:], 1) if not isinstance(d, dict)]
    if missing:
        raise store.Answer(409, "eyes_missing", "Some eyes of this artwork are not uploaded yet.", True, None,
                           missing=missing)
    # the plan of the order, frozen before anything is closed or made: a refused style leaves an earlier open session of the order as it was
    plan, gate, shown, note = freeze_plan(order, rec, spec, body, found[1:])
    # one payable session per order: the earlier ones are expired at Stripe first, so the old tab cannot be paid too
    paid_sess, settling = pay.close_open_sessions(order, rec)
    if paid_sess is not None:
        paid, new = pay.record_paid(order, rec, paid_sess, "checkout")
        if new:
            pay.after_paid(order, rec, paid)
        raise store.Answer(409, "already_paid", "This order is already paid.", False,
                           order_url=pay.order_url(order, k, lang))
    if settling:
        raise store.Answer(409, "already_paid", "A payment for this order is already being confirmed.", False,
                           order_url=pay.order_url(order, k, lang), settling=True)
    market = spec["market"]
    currency = pay.market_currency(market)
    # the exact text the customer ticked (the market's own for Australia) is kept with the order: the confirmation
    # email quotes it word for word
    if pay.consent_box(market):
        text = pay.consent_for(market, lang)
        consent = {"version": pay.CONSENT_VERSION, "at": pay.iso(now), "lang": lang, "text": text,
                   "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]}
    else:
        # the owner's decision of 2026-11-25, the second one of that day: no box; the order is placed under the terms of this date, which say that by paying the customer agrees to the immediate start
        # and that the contract can no longer be withdrawn from once making has started: the plain facts are kept
        consent = {"kind": "by_terms", "version": pay.legal_day(), "at": pay.iso(now), "lang": lang, "box": False}
    camp = counter.pack(counter.parse(body.get("camp")))     # the campaign code of the advertisement the customer came from: "" when there is none
    # the Meta Conversions API's identifiers of this visit (api/_lib/meta.py checkout_meta: the _fbp and _fbc values the page sent, the IP address and
    # the user agent of this request), only while it is configured; they travel in the session's metadata and are stored nowhere else
    ad = MC.checkout_meta(body)
    total = amount + (prints.total(part) if part else 0)
    # a value voucher (the owner's decision of 2026-11-25 (value vouchers)): what it pays of this session is reserved in its ledger now and gets a
    # fresh single-use coupon of its own (voucher.spend); an old voucher's own coupon is attached as it was sold
    used = voucher.spend(gift, order, "artwork", total, int(expires), lang) if gift and gift.get("ledger") else gift
    try:
        sess = pay.create_session(order, k, spec, amount, consent, expires, exp=exp, plan=plan, camp=camp, part=part, gift=used, ad=ad)
    except Exception:
        if gift and gift.get("ledger"):
            voucher.unspend(used, "session_failed")
        raise
    sid = sess["id"]
    if gift and gift.get("ledger"):
        voucher.bind(used, sid)
    rec = dict(rec, lang=lang, sessions=(list(rec.get("sessions") or [])[-9:] + [sid]),
               checkout={"session_id": sid, "created_at": int(now), "created": pay.iso(now), "amount": amount,
                         "currency": currency, "market": market, "spec": spec, "consent": consent,
                         "expires_at": int(expires),
                         "livemode": bool(sess.get("livemode")),
                         # the frozen plan (the master reads it, steps._stored_plan), the engine it was made under, the set level gate result at checkout
                         # and whether the page's plan8 was compared: what the admin shows beside the delivered file
                         "plan": plan, "engine": _engine(plan), "gate": gate, "plan8_shown": shown})
    if camp:
        rec["checkout"]["camp"] = camp
    if part:
        rec["checkout"]["print"] = part          # the print, its shipping country and the print box the customer ticked (consent: version, time, text)
    if gift:
        rec["checkout"]["voucher"] = {"coupon": used["coupon"], "value": used["value"], "discount": min(used["value"], total)}
        if gift.get("ledger"):
            rec["checkout"]["voucher"].update(base=used["base"], n=used["n"], balance=used.get("left", gift["value"]))
    if note:
        # the page's plan8 was not the server's but its plan8_core was (freeze_plan): the plan stored is the server's, and the owner can see that and what the page showed
        rec["checkout"].update(plan8_note=note, plan8_page=_page8(body))
    if exp:
        rec["checkout"]["experiment"] = abtest.checkout_block(exp, market)
    pay.write_order(order, rec)
    pay.log(f"order {order}: checkout {sid} {amount} {currency} ({market}) {n} eye(s) {spec['style']} {lang} plan {plan['plan8']}"
            + (f" (the page showed {_page8(body)}: same plan but for the choices the pixels decide)" if note else "")
            + (f" experiment {exp['key']}/{exp['variant']}" if exp else "")
            + (f" print {part['product']} to {part['country']} {part['price']}+{part['ship']}" if part else "")
            + (f" voucher {used['coupon']} -{min(used['value'], total)}" if gift else ""))
    abtest.note_checkout(exp, market, n, spec["style"], amount)
    pay.note_checkout("start", spec, rec, gate=gate)
    out = {"ok": True, "url": sess["url"], "order": order, "amount": amount, "currency": currency.upper(),
           "market": market, "eyes": n, "style": spec["style"], "plan8": plan["plan8"], "engine": _engine(plan), "expires_at": int(expires)}
    if part:
        out.update(print={k: part[k] for k in ("product", "country", "price", "ship")}, total=total)
    if gift:
        out["voucher"] = {"value": used.get("left", gift["value"]), "discount": min(used["value"], total), "pay": max(0, total - used["value"])}
    return out


def _unsub(req):
    """The token of /api/checkout?unsub=<token> (a letter's unsubscribe link, api/_lib/lead.py), or None."""
    return (parse_qs(urlsplit(getattr(req, "path", "") or "").query).get("unsub") or [None])[0]


def handle_get(req):
    q = {k: v[0] for k, v in parse_qs(urlsplit(getattr(req, "path", "") or "").query).items() if v}
    if "unsub" in q:
        return lead.serve_unsub(req, q["unsub"])
    if "voucher" in q:
        # the checkout's look at a typed gift voucher code (api/_lib/voucher.py check)
        return pay.serve(req, "voucher", lambda body: voucher.check(q["voucher"], q.get("m"), q.get("o"), q.get("u")), gate=False)
    if "gift" in q:
        # the gift page after the voucher's payment: its code once it is paid (api/_lib/voucher.py status)
        return pay.serve(req, "gift", lambda body: voucher.status(q["gift"]), gate=False)
    if "addon" in q:
        # the order page after the payment of a print bought later: is it on record yet (api/_lib/prints.py addon_status)? The order's key is asked for, as for every answer about an order
        return pay.serve(req, "print", lambda body: prints.addon_status(q["addon"], q.get("o"), q.get("k")), gate=False)
    country = req.headers.get("x-vercel-ip-country") if hasattr(req, "headers") else None
    vid = abtest.vid_of(req)        # the visitor id travels in a header, never in the address (api/_lib/abtest.py)
    L.run(req, lambda body: abtest.decorate(info(body, country), vid), gate=False)


def handle_post(req):
    if _unsub(req) is not None:          # a mail program's one-click button posts a form here (RFC 8058): its own signed token, not the page's gates
        return lead.serve_unsub(req, _unsub(req))
    pay.serve(req, "checkout", checkout)


def handle(req):
    """scripts/dev_api.py calls handle() for GET and POST alike."""
    if req.command == "GET":
        handle_get(req)
    else:
        handle_post(req)


class handler(BaseHTTPRequestHandler):
    def do_GET(self): handle_get(self)
    def do_POST(self): handle_post(self)
