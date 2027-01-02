# -*- coding: utf-8 -*-
"""GET /api/health - shows which pieces are configured on this deployment (no secrets).
commit lets the owner check that the live code is the reviewed code. Model names and the style list are
left out on purpose: a public endpoint has no reason to describe the engine to strangers."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler
from _lib import iris as L
from _lib import store
from _lib import pay
from _lib import counter
from _lib import feedback
from _lib import keep
from _lib import lead
from _lib import merchone
from _lib import prints
from _lib import meta
from _lib.styles import plates
import deglare

def handle(req):
    pay.start_clock()             # this handler does not go through L.run: the legal pack fetch needs a deadline
    info = {"ok": True, "commit": os.environ.get("VERCEL_GIT_COMMIT_SHA", "")[:7],
            "gemini_key": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
            # what THIS instance last saw of the model: "ok", "denied" (our key was refused: a blocked or leaked key, no credit) or "unknown" (nothing asked lately).
            # gemini_key above only says that a key is set; a refused key looks the same there (release review, production M5)
            "model": L.model_state(),
            # the two secrets the cutover needs, as booleans: SNAPEYES_TICKET_SECRET (16 or more characters: the order links, the tickets and the price-test variants are made
            # from it, and without it they are made from the Gemini key, so changing that key would void them) and the admin secret (SNAPEYES_ADMIN_SECRET, or a ticket
            # secret of 32 or more characters when that one is not set, api/_lib/ops.py _admin_raw). Release review, production m8.
            "ticket_secret": len(pay._env("SNAPEYES_TICKET_SECRET")) >= 16,
            "admin": len(pay._env("SNAPEYES_ADMIN_SECRET")) >= 32 if pay._env("SNAPEYES_ADMIN_SECRET") else len(pay._env("SNAPEYES_TICKET_SECRET")) >= 32,
            "blob_store": bool(os.environ.get("BLOB_READ_WRITE_TOKEN", "").strip()),
            # the private Supabase store for paid 4K files (env only, no network call). Separate from blob_store,
            # which /try reads to decide whether to offer the training-memory opt-in: that must stay off.
            "master_store": store.configured(),
            # payments (booleans only): Stripe secret key + webhook secret both usable, whether that key is a live
            # one, and whether the delivery email (Resend) is configured. /api/checkout GET says whether ordering is open.
            "stripe": pay.stripe_configured(),
            "stripe_live": pay.stripe_configured() and pay.stripe_live(),
            "email": pay.email_configured(),
            # whether this deployment takes new orders (a live key needs the email, CRON_SECRET and complete legal
            # texts; a test key never on production) and whether a Stripe TEST payment unlocks files here (a Preview
            # with SNAPEYES_ALLOW_TEST_ORDERS=1 only)
            "ordering": pay.ordering_open() and store.configured(),
            "test_orders": pay.test_orders_allowed(),
            # whether the daily clean-up can run here (CRON_SECRET set; vercel.json crons calls GET /api/order)
            "cron": len(pay._env("CRON_SECRET")) >= 16,
            # whether the anonymous counter counts here (SNAPEYES_COUNTER, a store for the counts and the daily clean-up that deletes them): the pages read this and send their beacons only when it is true
            "counter": counter.on(),
            # whether the anonymous feedback box of /try is offered here (SNAPEYES_FEEDBACK, a store for the answers and the daily clean-up that deletes the texts after 90 days): /try shows it only when this is true
            "feedback": feedback.on(),
            # whether the free preview's pictures are kept for the owner's admin page (api/_lib/keep.py: SNAPEYES_KEEP, a store and the daily clean-up that deletes them after 30 days)
            "keep": keep.on(),
            # whether the /try of five languages (lead.LANGS) asks for an e-mail before the result and the letters go (api/_lib/lead.py: SNAPEYES_LEADS, a store, the mail key and the daily clean-up)
            "leads": lead.on(),
            # whether /legal/order-mail.json is readable and complete enough for live sales (pay.legal_problem)
            "legal": not pay.legal_problem(),
            # whether /api/deglare calls the image model for reflections (off by default, see deglare.DEGLARE_MODEL)
            "deglare_model": deglare.DEGLARE_MODEL,
            "sr_model": os.path.exists(os.path.join(L.ASSETS, "models", "realesr_general_x4v3.onnx")),
            # prints (api/_lib/prints.py, booleans only): merchOne's API user and key set, production orders on (MERCHONE_LIVE), and whether
            # customers can add a print now (the owner's switch in the admin page and the credentials)
            "merchone": merchone.configured(), "merchone_live": merchone.live(), "prints": not prints.offer_problem(),
            # the Meta pixel (the owner's decision of 2026-11-25, api/_lib/meta.py; booleans only): a dataset id is named (META_PIXEL_ID, else the
            # constant; the pages are built with the same one) and the Conversions API can send purchases (META_CAPI_TOKEN is set)
            "meta_pixel": meta.pixel_on(), "meta_capi": meta.capi_on()}
    # the style engine (booleans only): the registries agree, and the 4K plates the visible styles fetch are in storage (api/_lib/styles/plates.py health)
    info.update(plates.health())
    L.send_json(req, 200, info)

class handler(BaseHTTPRequestHandler):
    def do_GET(self): handle(self)
