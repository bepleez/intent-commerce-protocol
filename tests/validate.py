"""Validates the examples and some invalid cases against the schemas.

Usage: python tests/validate.py [--ucp-schemas PATH]

Dependencies: jsonschema >= 4.18, rfc3339-validator.
--ucp-schemas: `source/schemas` folder of a clone of the UCP repository, to test
the checkout extension against the real UCP schemas (optional).
"""
import argparse
import copy
import base64
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
EXAMPLES = ROOT / "examples"

CAP = "com.bepleez.shopping.intent"
CORE = "https://bepleez.com/schemas/intent.json"
RFQ = "https://bepleez.com/schemas/intent.rfq.json"
AP2 = "https://bepleez.com/schemas/intent.ap2.json"
NEG = "https://bepleez.com/schemas/intent.negotiation.json"
CHECKOUT = "https://bepleez.com/schemas/intent.checkout.json"
CATALOG = "https://bepleez.com/schemas/intent.catalog.json"
UCP_BASE = "https://ucp.dev/schemas/"

SIG = "eyJhbGciOiJFUzI1NiIsImtpZCI6ImV4YW1wbGUifQ..ZXhhbXBsZS1zaWduYXR1cmUtbm90LXJlYWw"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_registry(ucp_dir):
    resources = []
    for p in sorted(SCHEMAS.glob("*.json")):
        doc = load(p)
        resources.append((doc["$id"], Resource.from_contents(doc, DRAFT202012)))
    if ucp_dir:
        for p in sorted(Path(ucp_dir).rglob("*.json")):
            doc = load(p)
            if "$id" in doc:
                resources.append((doc["$id"], Resource.from_contents(doc, DRAFT202012)))
    return Registry().with_resources(resources)


class Checker:
    def __init__(self, registry):
        self.registry = registry
        self.failures = 0
        self.count = 0

    def validator(self, schema_id):
        schema = self.registry.get_or_retrieve(schema_id).value.contents
        return Draft202012Validator(schema, registry=self.registry, format_checker=FormatChecker())

    def expect(self, label, schema_id, instance, valid, ref=None):
        self.count += 1
        schema = {"$ref": schema_id + (ref or "")}
        v = Draft202012Validator(schema, registry=self.registry, format_checker=FormatChecker())
        errors = sorted(v.iter_errors(instance), key=lambda e: list(e.path))
        ok = (not errors) == valid
        if not ok:
            self.failures += 1
            print(f"FAIL   {label}: expected {'valid' if valid else 'invalid'}")
            for e in errors[:3]:
                print(f"         {'/'.join(map(str, e.absolute_path))}: {e.message[:140]}")
        else:
            print(f"ok     {label}")

    def check(self, label, cond):
        self.count += 1
        if cond:
            print(f"ok     {label}")
        else:
            self.failures += 1
            print(f"FAIL   {label}")


def mutate(msg, fn):
    m = copy.deepcopy(msg)
    fn(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ucp-schemas")
    args = ap.parse_args()

    reg = build_registry(args.ucp_schemas)
    c = Checker(reg)

    for p in sorted(SCHEMAS.glob("*.json")):
        Draft202012Validator.check_schema(load(p))
    print("ok     the schemas conform to the 2020-12 meta-schema")

    # Examples: valid against marketplace mode (core + rfq) and against `.ap2` (core + AP2)
    examples = {}
    for p in sorted((EXAMPLES / "marketplace-merchant-of-record").glob("*.json")):
        examples[p.stem] = load(p)
        c.expect(f"example {p.stem} (rfq)", RFQ, examples[p.stem], True)
    for name in ("01-request", "04-offer-seller-42", "11-accept", "14-commit"):
        c.expect(f"example {name} (ap2)", AP2, examples[name], True)

    offer = examples["04-offer-seller-42"]
    menu = examples["06-offer-to-buyer-menu"]
    counter = examples["07-counter-buyer"]
    accept = examples["11-accept"]
    commit = examples["14-commit"]
    request = examples["01-request"]

    # Invalid cases (core)
    c.expect("firm offer without signature", CORE, mutate(offer, lambda m: m.pop("signature")), False)
    c.expect("firm offer without valid_until", CORE, mutate(offer, lambda m: m["body"]["offer"].pop("valid_until")), False)
    c.expect("indicative offer without signature or valid_until", CORE, mutate(offer, lambda m: (
        m.pop("signature"), m["body"]["offer"].update(binding="indicative"), m["body"]["offer"].pop("valid_until"))), True)
    c.expect("counter-offer without responds_to", NEG, mutate(counter, lambda m: m["body"]["offer"].pop("responds_to")), False)
    c.expect("accept without signature: valid in the schema (enforced against the offer, v0.9)", CORE, mutate(accept, lambda m: m.pop("signature")), True)
    c.expect("amount as decimal string", CORE, mutate(offer, lambda m: m["body"]["offer"]["pricing"]["total"].update(amount="189.00")), False)
    c.expect("amount as float", CORE, mutate(offer, lambda m: m["body"]["offer"]["pricing"]["total"].update(amount=189.5)), False)
    c.expect("lowercase currency", CORE, mutate(offer, lambda m: m["body"]["offer"]["pricing"]["total"].update(currency="eur")), False)
    c.expect("private constraint on the wire", CORE, mutate(request, lambda m: m["body"]["constraints"][0].update(visibility="private")), False)
    c.expect("act unknown to the core", CORE, mutate(offer, lambda m: m.update(act="haggle")), False)
    c.expect("unexpected protocol", CORE, mutate(offer, lambda m: m.update(protocol="com.example.other")), False)
    c.expect("ai_disclosure missing", CORE, mutate(offer, lambda m: m.pop("ai_disclosure")), False)
    c.expect("answer without in_reply_to", CORE, {**{k: offer[k] for k in ("protocol", "version", "session_id", "thread_id", "from", "to", "sent_at", "ai_disclosure")},
                                              "message_id": "a1", "seq": 9, "act": "answer"}, False)
    c.expect("answer with in_reply_to", CORE, {**{k: offer[k] for k in ("protocol", "version", "session_id", "thread_id", "from", "to", "sent_at", "ai_disclosure")},
                                              "message_id": "a1", "seq": 9, "act": "answer", "in_reply_to": "q1", "text": "Yes."}, True)
    c.expect("commit ucp_checkout without checkout_id", CORE, mutate(commit, lambda m: m["body"]["commitment"].pop("checkout_id")), False)
    c.expect("commit discount_code with code", CORE, mutate(commit, lambda m: m["body"]["commitment"].update(
        method="discount_code", code="NEG-8F3A21")), True)
    c.expect("commit without total", CORE, mutate(commit, lambda m: m["body"]["commitment"].pop("total")), False)
    c.expect("unknown field ignored (§ 8.4)", CORE, mutate(offer, lambda m: m["body"]["offer"].update(champ_futur=1)), True)
    c.expect("namespaced extension", CORE, mutate(offer, lambda m: m.update(extensions={"com.example.loyalty": {"tier": "gold"}}, critical=["com.example.loyalty"])), True)
    c.expect("extension without namespace", CORE, mutate(offer, lambda m: m.update(extensions={"loyalty": {}})), False)

    claim_msg = {**{k: offer[k] for k in ("protocol", "version", "session_id", "thread_id", "from", "to", "sent_at", "ai_disclosure")},
                 "message_id": "c1", "seq": 5, "act": "claim",
                 "body": {"claim": {"type": "competitor_price", "value": {"amount": 17000, "currency": "EUR"},
                                    "verifiability": "attested", "attestation": "eyJ.x.y"}}}
    c.expect("attested claim unsigned", CORE, claim_msg, False)
    c.expect("attested claim signed", CORE, {**claim_msg, "signature": SIG}, True)
    c.expect("unverifiable claim unsigned", CORE, mutate(claim_msg, lambda m: (
        m["body"]["claim"].update(verifiability="unverifiable"), m["body"]["claim"].pop("attestation"))), True)

    # Marketplace mode
    solicit = examples["02-solicit-seller-42"]
    award = examples["12-award-seller-42"]
    c.expect("solicit without rules", RFQ, mutate(solicit, lambda m: m["body"].pop("rules")), False)
    c.expect("solicit without award criteria", RFQ, mutate(solicit, lambda m: m["body"]["rules"].pop("award_criteria")), False)
    c.expect("award without signature", RFQ, mutate(award, lambda m: m.pop("signature")), False)
    c.expect("solicit rejected by the core alone", CORE, solicit, False)

    # Passing the need and intent to sellers (spec § 5.5)
    c.expect("solicit without request_ref", RFQ, mutate(solicit, lambda m: m["body"].pop("request_ref")), False)
    c.expect("solicit unsigned", RFQ, mutate(solicit, lambda m: m.pop("signature")), False)
    seller_mode = mutate(solicit, lambda m: m["body"]["rules"].update(merchant_of_record="seller"))
    c.expect("solicit marketplace mode with open mandate (forbidden)", RFQ, mutate(solicit, lambda m: m["body"].update(
        checkout_mandate_open=request["body"]["checkout_mandate_open"])), False)
    c.expect("solicit seller mode with open mandate", RFQ, mutate(seller_mode, lambda m: m["body"].update(
        checkout_mandate_open=request["body"]["checkout_mandate_open"])), True)
    c.expect("solicit seller mode with malformed open mandate", RFQ, mutate(seller_mode, lambda m: m["body"].update(checkout_mandate_open="x")), False)
    c.expect("rules with a commission model", RFQ, mutate(solicit, lambda m: m["body"]["rules"].update(fees={"model": "commission", "rate": 0.12})), True)
    c.expect("rules with a markup model", RFQ, mutate(solicit, lambda m: m["body"]["rules"].update(fees={"model": "markup", "rate": 0.05})), True)
    c.expect("fees with a rate in percent instead of a fraction", RFQ, mutate(solicit, lambda m: m["body"]["rules"].update(fees={"model": "commission", "rate": 12})), False)
    c.expect("fees with an unknown model", RFQ, mutate(solicit, lambda m: m["body"]["rules"].update(fees={"model": "free"})), False)
    c.expect("rules without merchant_of_record", RFQ, mutate(solicit, lambda m: m["body"]["rules"].pop("merchant_of_record")), False)
    c.expect("unknown merchant_of_record", RFQ, mutate(solicit, lambda m: m["body"]["rules"].update(merchant_of_record="both")), False)

    # Several proposals from several sellers (spec § 5.6)
    c.expect("menu: option without pricing", RFQ, mutate(menu, lambda m: m["body"]["offer"]["options"][0].pop("pricing")), False)
    c.expect("menu: option without lines", RFQ, mutate(menu, lambda m: m["body"]["offer"]["options"][0].pop("lines")), False)
    c.expect("menu: option without source (marketplace may hide sellers)", RFQ, mutate(menu, lambda m: m["body"]["offer"]["options"][0].pop("source")), True)
    c.expect("menu: empty source", RFQ, mutate(menu, lambda m: m["body"]["offer"]["options"][0]["source"].pop("seller_ref")), False)
    c.expect("menu: seller named (disclose_sellers)", RFQ, mutate(menu, lambda m: m["body"]["offer"]["options"][0]["source"].update(
        seller="https://seller-42.example/.well-known/ucp")), True)
    c.expect("menu: firm offer without signature", RFQ, mutate(menu, lambda m: m.pop("signature")), False)
    c.expect("offer without pricing or options", CORE, mutate(offer, lambda m: m["body"]["offer"].pop("pricing")), False)
    c.expect("offer without lines or options", CORE, mutate(offer, lambda m: m["body"]["offer"].pop("lines")), False)
    c.expect("counter-offer on an option", NEG, counter, True)
    c.expect("counter refused by the core alone (extension .negotiation)", CORE, counter, False)
    c.expect("firm counter-offer without signature", NEG, mutate(counter, lambda m: m.pop("signature")), False)
    c.expect("negotiation extension still accepts core acts", NEG, offer, True)
    c.expect("counter-offer on an option without responds_to", NEG, mutate(counter, lambda m: m["body"]["offer"].pop("responds_to")), False)
    c.check("solicit has no buyer_declared (v0.11): the field is not defined in the schemas",
            "buyer_declared" not in json.dumps(json.load(open(SCHEMAS / "intent.rfq.json"))))
    c.expect("constraint with unknown origin", RFQ, mutate(solicit, lambda m: m["body"]["constraints"][0].update(origin="seller")), False)
    c.expect("private constraint relayed", RFQ, mutate(solicit, lambda m: m["body"]["constraints"][0].update(visibility="private")), False)
    c.expect("request to a marketplace unsigned", RFQ, mutate(request, lambda m: m.pop("signature")), False)
    c.expect("direct request to a seller unsigned", CORE, mutate(request, lambda m: m.pop("signature")), True)
    c.check("envelope has no `declared` (v0.11): not defined in the core schema",
            "declared" not in json.dumps(json.load(open(SCHEMAS / "intent.json"))))
    c.expect("an unknown `declared` field is ignored, not interpreted (spec § 8.4)", CORE, mutate(request, lambda m: m.update(declared={"intent": "x"})), True)

    # AP2
    c.expect("malformed open mandate", AP2, mutate(request, lambda m: m["body"].update(checkout_mandate_open="not an sd-jwt")), False)
    ap2_commit = mutate(commit, lambda m: m["body"]["commitment"].update(
        method="ap2_checkout", merchant_authorization=SIG))
    c.expect("commit ap2_checkout complete", AP2, ap2_commit, True)
    c.expect("commit ap2_checkout without merchant_authorization", AP2, mutate(ap2_commit, lambda m: m["body"]["commitment"].pop("merchant_authorization")), False)
    c.expect("commit ap2_checkout with non-detached JWS", AP2, mutate(ap2_commit, lambda m: m["body"]["commitment"].update(
        merchant_authorization="a.b.c")), False)

    # Other flows: seller mode, escalation, no-transaction endings, errors
    for d in ("direct-seller", "escalation", "no-transaction", "errors", "revision", "reopening"):
        for p in sorted((EXAMPLES / d).glob("*.json")):
            ex = load(p)
            ap2_commit_ex = ex["body"].get("commitment", {}).get("method") == "ap2_checkout"
            c.expect(f"example {d}/{p.stem}", AP2 if ap2_commit_ex else CORE, ex, True)

    # Direct negotiation without a marketplace (spec § 5.7)
    dn = {p.stem: load(p) for p in sorted((EXAMPLES / "direct-seller-negotiation").glob("*.json"))}
    for name, ex in dn.items():
        c.expect(f"example direct-seller-negotiation/{name}", NEG, ex, True)
        if ex["act"] != "counter":
            c.expect(f"example direct-seller-negotiation/{name} (core alone)", CORE, ex, True)
    c.expect("direct negotiation: request to a seller needs no signature", CORE, mutate(dn["01-request"], lambda m: m.pop("signature", None)), True)
    c.expect("direct negotiation: counter refused by the core alone", CORE, dn["03-counter-buyer"], False)
    c.expect("direct negotiation: accept without signature (schema level)", NEG, mutate(dn["05-accept"], lambda m: m.pop("signature")), True)

    def direct_invariants(msgs):
        """Consistency of the thread: what JSON Schema cannot express (spec § 5.7)."""
        problems = []
        last_seq = {}
        for m in msgs:
            if m["seq"] <= last_seq.get(m["from"], 0):
                problems.append(f"seq not increasing for {m['message_id']}")
            last_seq[m["from"]] = m["seq"]
        offers = {}
        for m in msgs:
            if m["act"] in ("offer", "counter"):
                offers[m["body"]["offer"]["offer_id"]] = m
        acc = next(m for m in msgs if m["act"] == "accept")
        com = next(m for m in msgs if m["act"] == "commit")
        accepted = offers.get(acc["body"]["offer_id"])
        if accepted is None:
            problems.append("accept cites an unknown offer")
            return problems
        if accepted["from"] != com["from"]:
            problems.append("the commit is not sent by the author of the accepted offer")
        if com["body"]["commitment"]["offer_id"] != acc["body"]["offer_id"]:
            problems.append("commit cites another offer than the accepted one")
        if com["body"]["commitment"]["total"] != accepted["body"]["offer"]["pricing"]["total"]:
            problems.append("commit total differs from the accepted offer")
        if acc["from"] == accepted["from"]:
            problems.append("a party accepts its own offer")
        for m in msgs:
            if m["act"] == "counter" and m["body"]["offer"]["responds_to"] not in offers:
                problems.append("counter responds to an unknown offer")
        return problems

    thread = list(dn.values())
    for label, th, ok in (
        ("direct thread consistent", thread, True),
        ("direct thread: commit total changed", [mutate(m, lambda x: x["body"]["commitment"]["total"].update(amount=17500)) if m["act"] == "commit" else m for m in thread], False),
        ("direct thread: accept of an unknown offer", [mutate(m, lambda x: x["body"].update(offer_id="o9")) if m["act"] == "accept" else m for m in thread], False),
        ("direct thread: buyer accepts its own offer", [mutate(m, lambda x: x["body"].update(offer_id="o2")) if m["act"] == "accept" else m for m in thread], False),
        ("direct thread: seq goes backwards", [mutate(m, lambda x: x.update(seq=1)) if m["message_id"] == "04-counter-seller" else m for m in thread], False),
    ):
        c.count += 1
        if (not direct_invariants(th)) == ok:
            print(f"ok     {label}")
        else:
            c.failures += 1
            print(f"FAIL   {label}: {direct_invariants(th)}")

    # Signature levels, gateway attestation and last offer (spec § 3.3, 5.3, v0.9)
    def accept_signature_problems(offer_msg, accept_msg):
        """What the receiver checks on an accept, according to the offer (spec § 3.3)."""
        mode = offer_msg["body"]["offer"].get("accept_signature", "agent")
        has_sig = "signature" in accept_msg
        has_att = "attestation" in accept_msg
        if mode == "none":
            methods = offer_msg["body"]["offer"].get("commitment_methods", [])
            return [] if methods and all(m == "discount_code" for m in methods) else ["accept_signature none without a seller-only commitment"]
        if mode == "attested":
            return [] if has_sig or has_att else ["accept needs a signature or an attestation"]
        return [] if has_sig else ["accept needs the buyer agent's signature"]

    ga = {p.stem: load(p) for p in sorted((EXAMPLES / "gateway-attested").glob("*.json"))}
    for name, ex in ga.items():
        c.expect(f"example gateway-attested/{name}", NEG, ex, True)
    last_offer_msg, ga_accept = ga["04-offer-seller-last"], ga["05-accept"]
    c.check("gateway-attested: unsigned accept is allowed by the offer (none + discount_code)", not accept_signature_problems(last_offer_msg, ga_accept))
    c.check("gateway-attested: the same accept fails against a default offer (agent)",
            bool(accept_signature_problems(mutate(last_offer_msg, lambda m: m["body"]["offer"].pop("accept_signature")), ga_accept)))
    c.check("gateway-attested: attested offer accepts an attestation", not accept_signature_problems(ga["02-offer"], ga_accept))
    c.check("gateway-attested: attested offer refuses a bare accept",
            bool(accept_signature_problems(ga["02-offer"], mutate(ga_accept, lambda m: m.pop("attestation")))))
    c.check("gateway-attested: none without discount_code is refused",
            bool(accept_signature_problems(mutate(last_offer_msg, lambda m: m["body"]["offer"].update(commitment_methods=["payment_link"])), ga_accept)))
    c.expect("accept_signature none with a non-seller-only method (schema)", NEG,
             mutate(last_offer_msg, lambda m: m["body"]["offer"].update(commitment_methods=["payment_link"])), False)
    c.expect("accept_signature none without commitment_methods (schema)", NEG,
             mutate(last_offer_msg, lambda m: m["body"]["offer"].pop("commitment_methods")), False)
    c.expect("accept_signature unknown value", NEG, mutate(last_offer_msg, lambda m: m["body"]["offer"].update(accept_signature="maybe")), False)
    c.expect("attestation without channel", NEG, mutate(ga_accept, lambda m: m["attestation"].pop("channel")), False)
    c.expect("attestation with an unknown field", NEG, mutate(ga_accept, lambda m: m["attestation"].update(x=1)), False)
    c.expect("attestation with a non-detached JWS", NEG, mutate(ga_accept, lambda m: m["attestation"].update(signature="a.b.c")), False)
    c.check("offer has no last_offer (v0.11): not defined in the core schema",
            "last_offer" not in json.dumps(json.load(open(SCHEMAS / "intent.json"))))
    c.expect("offer without last_offer is valid", NEG, last_offer_msg, True)
    c.check("gateway-attested: the firm offers and the commit stay signed by the seller",
            all("signature" in ga[k] for k in ("02-offer", "04-offer-seller-last", "06-commit")))
    c.check("gateway-attested: the attestation says the principal was not authenticated",
            ga_accept["attestation"]["principal_authenticated"] is False)

    # Menus from one seller (spec § 5.9, v0.10)
    sm = {p.stem: load(p) for p in sorted((EXAMPLES / "direct-seller-menu").glob("*.json"))}
    for name, ex in sm.items():
        c.expect(f"example direct-seller-menu/{name}", NEG, ex, True)

    def menu_problems(msgs, marketplace=False):
        """What the receiver checks on a menu, its acceptance and its commit (spec § 5.9)."""
        problems, offers, superseded = [], {}, set()
        for m in msgs:
            if m["act"] in ("offer", "counter"):
                o = m["body"]["offer"]
                offers[o["offer_id"]] = o
                if o.get("supersedes"):
                    superseded.add(o["supersedes"])
                if not marketplace and any("source" in opt for opt in o.get("options", [])):
                    problems.append(f"option with `source` outside marketplace mode in {o['offer_id']}")
            elif m["act"] == "accept":
                o = offers.get(m["body"]["offer_id"])
                if o is None:
                    problems.append("accept cites an unknown offer")
                    continue
                if m["body"]["offer_id"] in superseded:
                    problems.append("accept of a superseded offer (no option of it remains acceptable)")
                if "options" in o:
                    chosen = m["body"].get("option_id")
                    if chosen is None and "pricing" not in o:
                        problems.append("accept of a menu without pricing must name an option")
                    elif chosen is not None and chosen not in {opt["option_id"] for opt in o["options"]}:
                        problems.append("accept names an unknown option")
            elif m["act"] == "commit":
                com = m["body"]["commitment"]
                acc = next(x for x in msgs if x["act"] == "accept")
                o = offers.get(com["offer_id"], {})
                if "options" in o:
                    if com.get("option_id") != acc["body"].get("option_id"):
                        problems.append("commit does not name the accepted option")
                    opt = next((x for x in o["options"] if x["option_id"] == com.get("option_id")), None)
                    if opt is None or com["total"] != opt["pricing"]["total"]:
                        problems.append("commit total differs from the accepted option")
        return problems

    menu_thread = list(sm.values())
    menu_msg = sm["04-counter-seller-menu"]
    later_menu = mutate(menu_msg, lambda m: (m.update(message_id="04b-counter-seller-menu", seq=3),
                                             m["body"]["offer"].update(offer_id="o4", supersedes="o3")))
    for label, th, ok in (
        ("menu thread consistent", menu_thread, True),
        ("menu: accept without option_id", [mutate(m, lambda x: x["body"].pop("option_id")) if m["act"] == "accept" else m for m in menu_thread], False),
        ("menu: accept of an unknown option", [mutate(m, lambda x: x["body"].update(option_id="z")) if m["act"] == "accept" else m for m in menu_thread], False),
        ("menu: accept of an option of a superseded menu", menu_thread[:4] + [later_menu] + menu_thread[4:], False),
        ("menu: commit without option_id", [mutate(m, lambda x: x["body"]["commitment"].pop("option_id")) if m["act"] == "commit" else m for m in menu_thread], False),
        ("menu: commit at the other option's total", [mutate(m, lambda x: x["body"]["commitment"]["total"].update(amount=54900)) if m["act"] == "commit" else m for m in menu_thread], False),
        ("menu: option with source outside marketplace mode", [mutate(m, lambda x: x["body"]["offer"]["options"][0].update(source={"seller_ref": "s"})) if m is menu_msg else m for m in menu_thread], False),
    ):
        c.count += 1
        if (not menu_problems(th)) == ok:
            print(f"ok     {label}")
        else:
            c.failures += 1
            print(f"FAIL   {label}: {menu_problems(th)}")
    menu_offer = menu_msg["body"]["offer"]
    c.check("menu: no hidden default (no top-level pricing or lines, every alternative is an option)",
            "pricing" not in menu_offer and "lines" not in menu_offer)
    c.check("menu: at most 3 options in the direct flow", len(menu_offer["options"]) <= 3)
    c.check("menu: what differs is in the structure (free delivery is a term of option b only)",
            [t["type"] for t in menu_offer["options"][1]["terms"]] == ["com.bepleez.vocab.term.delivery.free"] and "terms" not in menu_offer["options"][0])
    c.check("menu: one signature covers the menu, every amount in the text is an option's",
            "signature" in menu_msg and all(f"€{o['pricing']['total']['amount'] // 100}" in menu_msg["text"] for o in menu_offer["options"]))
    c.check("menu: the opening offer is a single offer, the menu comes with the counter-offer",
            "options" not in sm["02-offer"]["body"]["offer"] and menu_msg["act"] == "counter")
    c.check("menu: the accept behind the widget gateway is covered by an attestation (accept_signature attested)",
            not accept_signature_problems(menu_msg, sm["06-accept-option"]) and sm["06-accept-option"]["attestation"]["channel"] == "widget")
    c.expect("menu: offer with options only (no pricing) is valid", NEG, menu_msg, True)
    # Catalog extension (spec 8.2.1)
    cat = load(EXAMPLES / "catalog" / "01-search-response.json")
    K = "com.bepleez.shopping.intent.catalog"

    def catalog_problems(resp):
        """What the receiver checks beyond the schema: a sponsored variant and its disclosure message point at each other."""
        problems, sponsored = [], set()
        for i, p in enumerate(resp.get("products", [])):
            for j, v in enumerate(p.get("variants", [])):
                if (v.get(K) or {}).get("sponsored"):
                    sponsored.add(f"$.products[{i}].variants[{j}]")
        disclosed = {m["path"] for m in resp.get("messages", []) if m.get("code") == "sponsored" and m.get("presentation") == "disclosure"}
        problems += [f"no disclosure for {p}" for p in sponsored - disclosed]
        problems += [f"disclosure of a variant that is not sponsored: {p}" for p in disclosed - sponsored]
        return problems

    sr = CATALOG + "#/$defs/search_response"
    c.expect("catalog: search response with three variants", sr, cat, True)
    c.expect("catalog: lookup response, same additions", CATALOG + "#/$defs/lookup_response", cat, True)
    exts = [v[K] for v in cat["products"][0]["variants"]]
    c.check("catalog: the example has a sponsored negotiable, a negotiable and a non-negotiable variant",
            [(e["negotiable"], e.get("sponsored", False)) for e in exts] == [(True, True), (True, False), (False, False)])
    c.expect("catalog: response with a negotiable variant without negotiation entry", sr,
             mutate(cat, lambda m: m["products"][0]["variants"][1][K].pop("negotiation")), False)
    c.expect("catalog: response with a label on a variant that is not sponsored", sr,
             mutate(cat, lambda m: m["products"][0]["variants"][1][K].update(label="Sponsored")), False)
    if args.ucp_schemas:
        c.expect("catalog: the example is a valid UCP catalog search response",
                 UCP_BASE + "shopping/catalog_search.json", cat, True, "#/$defs/search_response")
        found = mutate(cat, lambda m: [v.update(inputs=[{"id": v["id"]}]) for v in m["products"][0]["variants"]])
        for op, resp in (("search", cat), ("lookup", found)):
            composed = f"#/$defs/dev.ucp.shopping.catalog.{op}/$defs/{op}_response"
            c.expect(f"catalog: {op} response against UCP and the extension", CATALOG, resp, True, composed)
            c.expect(f"catalog: {op} response, negotiable without negotiation entry", CATALOG,
                     mutate(resp, lambda m: m["products"][0]["variants"][1][K].pop("negotiation")), False, composed)
            c.expect(f"catalog: {op} response, not a UCP response", CATALOG, mutate(resp, lambda m: m.pop("ucp")), False, composed)
    c.check("catalog: the example's disclosure matches its sponsored variant", not catalog_problems(cat))
    c.check("catalog: a sponsored variant without disclosure message is refused", bool(catalog_problems({**cat, "messages": []})))
    c.check("catalog: a disclosure on a variant that is not sponsored is refused", bool(catalog_problems(
        mutate(cat, lambda m: m["products"][0]["variants"][0][K].pop("sponsored")))))
    ve = CATALOG + "#/$defs/variant_extension"
    c.expect("catalog: negotiable without negotiation entry", ve, {"negotiable": True}, False)
    c.expect("catalog: negotiation entry on a variant that is not negotiable", ve, mutate(cat, lambda m: None)["products"][0]["variants"][0][K] | {"negotiable": False}, False)
    c.expect("catalog: not negotiable, not sponsored", ve, {"negotiable": False}, True)
    c.expect("catalog: sponsored without negotiable", ve, {"sponsored": True}, False)
    c.expect("catalog: label without sponsored", ve, {"negotiable": False, "label": "Sponsored"}, False)
    c.expect("catalog: label with sponsored false", ve, {"negotiable": False, "sponsored": False, "label": "Sponsored"}, False)
    c.expect("catalog: negotiation entry without item_ref", ve, mutate(cat, lambda m: m["products"][0]["variants"][0][K]["negotiation"].pop("item_ref"))["products"][0]["variants"][0][K], False)
    c.expect("catalog: unknown transport", ve, mutate(cat, lambda m: m["products"][0]["variants"][0][K]["negotiation"].update(transports=["fax"]))["products"][0]["variants"][0][K], False)
    dm = CATALOG + "#/$defs/disclosure_message"
    c.expect("catalog: disclosure message", dm, cat["messages"][0], True)
    c.expect("catalog: disclosure message that can be dismissed", dm, {**cat["messages"][0], "presentation": "notice"}, False)
    c.expect("catalog: disclosure message without a variant path", dm, {**cat["messages"][0], "path": "$.products[0]"}, False)

    # Sponsorship and proof (spec 6.3.1, 6.6.1)
    sp = {"sponsored": True, "sponsor": {"name": "Brand X"}, "label": "Sponsored"}
    c.expect("sponsorship: sponsored offer with sponsor and label", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(sp)), True)
    c.expect("sponsorship: sponsored option of a menu", NEG, mutate(menu_msg, lambda m: m["body"]["offer"]["options"][0].update(sp)), True)
    c.expect("sponsorship: sponsored alone is valid", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(sponsored=True)), True)
    c.expect("sponsorship: label without sponsored", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(label="Sponsored")), False)
    c.expect("sponsorship: sponsor with sponsored false", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(sponsored=False, sponsor={"name": "Brand X"})), False)
    c.expect("sponsorship: sponsor without a name", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(sponsored=True, sponsor={})), False)
    c.expect("sponsorship: the amount paid has no place in a sponsor", NEG, mutate(menu_msg, lambda m: m["body"]["offer"].update(sponsored=True, sponsor={"name": "B", "amount": 40})), False)
    proof = {"format": "jwt", "token": "a.b.c", "jwks_uri": "https://marketplace.example/.well-known/jwks.json"}
    c.expect("proof: commit with a verifiable proof", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(proof=proof)), True)
    c.expect("proof: without jwks_uri", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(proof={"format": "jwt", "token": "a.b.c"})), False)
    c.expect("menu: commit option_id must be an identifier", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(option_id=7)), False)
    com7 = sm["07-commit"]["body"]["commitment"]
    c.check("menu: the free-delivery option is delivered by an additional code, distinct from the price code",
            bool(com7.get("additional_codes")) and com7["code"] not in com7["additional_codes"])
    c.expect("additional_codes: empty list", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(additional_codes=[])), False)
    c.expect("additional_codes: duplicate code", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(additional_codes=["X", "X"])), False)
    c.expect("additional_codes: only with discount_code", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].update(
        method="ucp_checkout", checkout_id="co-1")), False)
    c.expect("discount_code without additional_codes stays valid", NEG, mutate(sm["07-commit"], lambda m: m["body"]["commitment"].pop("additional_codes")), True)

    # A sponsored offer, from the catalog to the proof (spec 6.3.1, 6.6.1, 8.2.1)
    so = {p.stem: load(p) for p in sorted((EXAMPLES / "sponsored-offer").glob("*.json"))}
    for name, ex in so.items():
        c.expect(f"example sponsored-offer/{name}", NEG, ex, True)
    entry = cat["products"][0]["variants"][0][K]["negotiation"]
    c.check("sponsored offer: the request goes to the catalog's agent, with item_ref unchanged, before it expires",
            so["01-request"]["to"] == entry["agent"] and so["01-request"]["body"]["need"]["items"][0]["ucp_item_id"] == entry["item_ref"]
            and so["01-request"]["sent_at"] < entry["expires_at"])
    c.check("sponsored offer: every offer of the seller is declared, no offer of the buyer is",
            all(so[n]["body"]["offer"].get("sponsored") for n in ("02-offer", "04-counter-seller")) and "sponsored" not in so["03-counter-buyer"]["body"]["offer"])
    com = so["06-commit"]["body"]["commitment"]
    payload = com["proof"]["token"].split(".")[1]
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    final = so["04-counter-seller"]["body"]["offer"]
    c.check("proof: the token states the agreed terms and the sponsorship, never an amount paid by the sponsor",
            (claims["offer_id"], claims["total"], claims["currency"], claims["code"], claims["item"], claims["sponsor"])
            == (final["offer_id"], com["total"]["amount"], com["total"]["currency"], com["code"], final["lines"][0]["item"]["ucp_item_id"], final["sponsor"]["name"])
            and com["total"] == final["pricing"]["total"]
            and set(claims) == {"iss", "offer_id", "item", "total", "currency", "code", "sponsored", "sponsor", "exp", "jti"})

    # The acts no other example shows, and a marketplace menu without `source` (spec 5.6)
    for folder, schema in (("claim-reject-withdraw", CORE), ("marketplace-best-and-final", RFQ), ("marketplace-menu-without-source", RFQ)):
        for p in sorted((EXAMPLES / folder).glob("*.json")):
            c.expect(f"example {folder}/{p.stem}", schema, load(p), True)
    c.expect("best_and_final needs the rfq extension", CORE, load(EXAMPLES / "marketplace-best-and-final" / "01-best-and-final.json"), False)
    c.check("menu without source: no option names a seller", all(
        "source" not in op for op in load(EXAMPLES / "marketplace-menu-without-source" / "01-offer.json")["body"]["offer"]["options"]))

    # The READMEs and the demo follow the specification and the examples
    version = re.search(r"specification (v[\d.]+) ", (ROOT / "spec" / "intent.md").read_text(encoding="utf-8")).group(1)
    replay = (ROOT / "demo" / "replay.html").read_text(encoding="utf-8")
    for name, text in (("README.md", (ROOT / "README.md").read_text(encoding="utf-8")), ("demo/replay.html", replay)):
        c.check(f"{name} shows the version of the specification", f"specification {version}" in text)
    c.check("schemas/README.md shows the version of the specification", f"({version})" in (ROOT / "schemas" / "README.md").read_text(encoding="utf-8"))
    panels = [p for sc in json.JSONDecoder().raw_decode(replay, replay.index("const DATA = ") + 13)[0]["scenarios"] for s in sc["steps"] for p in s["panels"]]
    shown = [p["json"] for p in panels if p["kind"] != "wire"]
    known = [load(p) for p in EXAMPLES.rglob("*.json")]
    c.check("demo: every message shown is an example, as it is now (otherwise run demo/build.py)", all(m in known for m in shown))

    # Our messages inside UCP and A2A (spec 3.1, 8.1)
    def a2a_problems(w, message):
        """The A2A Message carries this message, unchanged, with the mapping of § 3.1."""
        problems = []
        data = [p for p in w["parts"] if "data" in p]
        texts = [p["text"] for p in w["parts"] if "text" in p]
        if len(data) != 1 or data[0]["data"] != {CAP: message} or data[0].get("mediaType") != "application/json":
            problems.append("the data part is not the message")
        if texts != ([message["text"]] if message.get("text") else []):
            problems.append("the text part does not repeat the text")
        if any(len({"text", "raw", "url", "data"} & set(p)) != 1 for p in w["parts"]):
            problems.append("a part must have exactly one content field")
        if (w["contextId"], w["messageId"]) != (message["session_id"], message["message_id"]):
            problems.append("contextId or messageId differ")
        opens = w["role"] == "ROLE_USER" and message["seq"] == 1 and not message.get("in_reply_to")
        if opens == ("taskId" in w):
            problems.append("the server creates the taskId: none in the client's first message, one in every other")
        if w["extensions"] != [f"https://bepleez.com/spec/intent/{message['version']}"] or w["role"] not in ("ROLE_USER", "ROLE_AGENT"):
            problems.append("extension not activated, or role unknown")
        return problems

    def common_versions(a, b, name=CAP):
        return {e["version"] for e in a["ucp"]["capabilities"].get(name, [])} & {e["version"] for e in b["ucp"]["capabilities"].get(name, [])}

    ds = EXAMPLES / "direct-seller-negotiation"
    ds_offer, wrapped = load(ds / "02-offer.json"), load(ds / "ucp" / "02-offer-a2a.json")
    seller_p, buyer_p = load(ds / "ucp" / "00a-seller-profile.json"), load(ds / "ucp" / "00b-buyer-profile.json")
    c.check("A2A: 02-offer-a2a.json carries 02-offer.json, unchanged", not a2a_problems(wrapped, ds_offer))
    c.check("A2A: a changed price inside the wrapped copy is caught",
            bool(a2a_problems(mutate(wrapped, lambda w: w["parts"][0]["data"][CAP]["body"]["offer"]["pricing"]["total"].update(amount=1)), ds_offer)))
    c.check("A2A: an answer without its taskId is caught", bool(a2a_problems(mutate(wrapped, lambda w: w.pop("taskId")), ds_offer)))
    first = {**wrapped, "messageId": "01-request", "role": "ROLE_USER"}
    first_message = load(ds / "01-request.json")
    first["parts"] = [{"data": {CAP: first_message}, "mediaType": "application/json"}] + ([{"text": first_message["text"]}] if first_message.get("text") else [])
    c.check("A2A: a taskId chosen by the client in its first message is caught, and accepted without it",
            bool(a2a_problems(first, first_message)) and not a2a_problems({k: v for k, v in first.items() if k != "taskId"}, first_message))
    for name in (CAP, CAP + ".negotiation"):
        c.check(f"profiles: a common version of {name}, the one of the messages", ds_offer["version"] in common_versions(seller_p, buyer_p, name))
    c.check("profiles: without our capability in one of them, nothing in common",
            not common_versions(seller_p, mutate(buyer_p, lambda p: p["ucp"]["capabilities"].pop(CAP))))
    c.check("profiles: our schema addresses are the published ones",
            all(e["schema"] == load(ROOT / "schemas" / e["schema"].rsplit("/", 1)[1])["$id"]
                for p in (seller_p, buyer_p) for n, es in p["ucp"]["capabilities"].items() if n.startswith(CAP) for e in es))
    if args.ucp_schemas:
        c.expect("profiles: the seller's is a valid UCP business profile", UCP_BASE + "profile.json", seller_p, True, "#/$defs/business_schema")
        c.expect("profiles: the buyer's is a valid UCP platform profile", UCP_BASE + "profile.json", buyer_p, True, "#/$defs/platform_schema")
        c.expect("profiles: a seller's a2a service without its endpoint is refused", UCP_BASE + "profile.json",
                 mutate(seller_p, lambda p: p["ucp"]["services"]["dev.ucp.shopping"][0].pop("endpoint")), False, "#/$defs/business_schema")
    ours = [p["json"] for p in panels if p["kind"] == "message"]
    wires = [p["json"] for p in panels if p["kind"] == "wire"]
    c.check("demo: every message of ours is also shown as A2A carries it", len(ours) == len(wires) > 0 and not any(a2a_problems(w, m) for w, m in zip(wires, ours)))
    tasks = {(m["session_id"], m["thread_id"], w["taskId"]) for w, m in zip(wires, ours) if "taskId" in w}
    c.check("demo: one task per thread, and a taskId is not the thread_id", len({t[2] for t in tasks}) == len({t[:2] for t in tasks}) and all(t[1] != t[2] for t in tasks))

    def at(doc, path):
        for k in path:
            doc = doc[k]
        return doc

    c.check("demo: what is marked as ours in A2A is the extension and the message",
            all([at(p["json"], q) for q in p["ours"]] == [p["json"]["extensions"][0], p["json"]["parts"][0]["data"][CAP]] for p in panels if p["kind"] == "wire"))
    c.check("demo: in UCP documents, everything of ours is marked, and nothing else",
            all(("com.bepleez" in json.dumps(p["json"]) or "intent" in p["json"]) == bool(p["ours"])
                and all(q[-1].startswith(CAP) or q == ["intent"] for q in p["ours"]) for p in panels if p["kind"] == "ucp"))

    # From the catalog to the checkout, one shop (spec 6.6, 8.2.1)
    cc = {p.stem: load(p) for p in sorted((EXAMPLES / "catalog-to-checkout").glob("*.json"))}
    cu = {p.stem: load(p) for p in sorted((EXAMPLES / "catalog-to-checkout" / "ucp").glob("*.json"))}
    for name, ex in cc.items():
        c.expect(f"example catalog-to-checkout/{name}", NEG, ex, True)
    c.check("catalog to checkout: thread consistent", not direct_invariants(list(cc.values())))
    shop_cat, create = cu["00-catalog-search-response"], cu["07-checkout-create-request"]
    c.expect("catalog to checkout: search response", sr, shop_cat, True)
    tent = shop_cat["products"][0]["variants"][0]
    c.check("catalog to checkout: one negotiable variant, not sponsored, no disclosure",
            tent[K]["negotiable"] and "sponsored" not in tent[K] and not catalog_problems(shop_cat) and "messages" not in shop_cat)
    c.check("catalog to checkout: the request goes to the catalog's agent, with item_ref unchanged, before it expires",
            cc["01-request"]["to"] == tent[K]["negotiation"]["agent"]
            and cc["01-request"]["body"]["need"]["items"][0]["ucp_item_id"] == tent[K]["negotiation"]["item_ref"]
            and cc["01-request"]["sent_at"] < tent[K]["negotiation"]["expires_at"])

    def code_problems(co):
        """The checkout applies the committed code, and its total is the accepted offer's (UCP Discount extension)."""
        cm = cc["06-commit"]["body"]["commitment"]
        agreed = next(m["body"]["offer"] for m in cc.values() if m["act"] in ("offer", "counter")
                      and m["body"]["offer"]["offer_id"] == cc["05-accept"]["body"]["offer_id"])
        totals = {x["type"]: x["amount"] for x in co["totals"]}
        li, applied = co["line_items"][0], co["discounts"]["applied"]
        problems = []
        if totals["total"] != agreed["pricing"]["total"]["amount"] or co["currency"] != agreed["pricing"]["total"]["currency"]:
            problems.append("checkout total differs from the accepted offer")
        if [cm["code"]] != co["discounts"]["codes"] or [cm["code"]] != [a["code"] for a in applied] or create["discounts"]["codes"] != [cm["code"]]:
            problems.append("the code is not the committed one")
        if sum(v for k, v in totals.items() if k != "total") != totals["total"]:
            problems.append("the totals do not add up")
        if -totals["items_discount"] != sum(a["amount"] for a in applied):
            problems.append("the discount differs from the applied code")
        if li["item"]["price"] != tent["price"]["amount"] or li["item"]["id"] != tent["id"] or li["item"]["id"] != agreed["lines"][0]["item"]["ucp_item_id"]:
            problems.append("the line is not the catalog's variant at its displayed price")
        return problems

    for name in ("08-checkout-ready", "09-checkout-completed"):
        c.check(f"catalog to checkout: {name} has the total of the accepted offer", not code_problems(cu[name]))
    c.check("catalog to checkout: a different checkout total is refused",
            bool(code_problems(mutate(cu["08-checkout-ready"], lambda m: m["totals"][-1].update(amount=22800)))))
    if args.ucp_schemas:
        c.expect("catalog to checkout: valid UCP search response, with the extension", CATALOG, shop_cat, True,
                 "#/$defs/dev.ucp.shopping.catalog.search/$defs/search_response")
        c.expect("catalog to checkout: discounts of the create request", UCP_BASE + "shopping/discount.json", create["discounts"], True, "#/$defs/discounts_object")
        for name in ("08-checkout-ready", "09-checkout-completed"):
            for ext in ("discount", "fulfillment"):
                c.expect(f"catalog to checkout: {name} valid for the UCP {ext} extension", UCP_BASE + f"shopping/{ext}.json",
                         cu[name], True, "#/$defs/dev.ucp.shopping.checkout")

    # The README and the chapters: links, demo addresses, quotes, plan
    PAGES = "https://bepleez.github.io/intent-commerce-protocol/"
    scenarios = json.JSONDecoder().raw_decode(replay, replay.index("const DATA = ") + 13)[0]["scenarios"]
    ids = [s["id"] for s in scenarios]
    chapters = {p.name: p.read_text(encoding="utf-8") for p in sorted((ROOT / "chapters").glob("*.md"))}
    texts = {m["text"] for m in known if isinstance(m.get("text"), str)}
    squeeze = lambda s: "\n".join(line.strip() for line in s.strip().splitlines())
    sources = [squeeze(p.read_text(encoding="utf-8")) for p in EXAMPLES.rglob("*.json")]

    def anchors(path):
        """GitHub's anchors for the headings of a Markdown file."""
        heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
        return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}

    def link_problems(path, text):
        problems = []
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(PAGES):
                file, _, frag = target[len(PAGES):].partition("#")
                if not (ROOT / file).is_file() or frag not in ids:
                    problems.append(target)
            elif not target.startswith("https://"):
                file, _, frag = target.partition("#")
                dest = path.parent / file
                if not dest.exists() or (frag and frag not in anchors(dest)):
                    problems.append(target)
        return problems

    pages = {"README.md": (ROOT / "README.md"), **{f"chapters/{n}": ROOT / "chapters" / n for n in chapters}}
    for name, path in pages.items():
        found = link_problems(path, path.read_text(encoding="utf-8"))
        c.check(f"{name}: every link and demo address exists {found or ''}".rstrip(), not found)
    c.check("links: an unknown demo address or section is caught",
            len(link_problems(ROOT / "README.md", f"[a]({PAGES}demo/replay.html#nope) [b](spec/intent.md#nope) [c](nope.md)")) == 3)
    plan = ["The situation", "Play the demo", "The conversation", "What is new", "The rules", "What UCP already provides", "Go further"]
    for name, text in chapters.items():
        c.check(f"chapters/{name}: the common plan, five rules at most",
                re.findall(r"^## (.+)$", text, re.M) == plan and len(re.findall(r"^\d\. ", text, re.M)) <= 5)
        talk = text.split("## The conversation")[1].split("## What is new")[0]
        quotes = [q for line in talk.splitlines() if line.startswith("- **") for q in re.findall(r"“(.+)”$", line)]
        c.check(f"chapters/{name}: the conversation is quoted word for word from the examples", len(quotes) > 2 and all(q in texts for q in quotes))
        blocks = re.findall(r"```json\n(.*?)```", text, re.S)
        in_ucp = re.findall(r"```json\n(.*?)```", text.split("## What UCP already provides")[1], re.S)
        c.check(f"chapters/{name}: one JSON extract, and at most one more about UCP, 15 lines at most, taken from an example",
                len(blocks) - len(in_ucp) == 1 and len(in_ucp) <= 1
                and all(len(b.splitlines()) <= 15 and any(squeeze(b) in s for s in sources) for b in blocks))
        count = re.search(r"demo/replay\.html#([\w-]+)\), (\d+) (?:steps|messages)\.", text)
        c.check(f"chapters/{name}: the number of steps is the demo's",
                bool(count) and int(count[2]) == next(len(s["steps"]) for s in scenarios if s["id"] == count[1]))
    main_ones = [s for s in scenarios if "variation" not in s["number"]]
    c.check("demo: the scenarios follow the chapters, with the same titles",
            [s["chapter"] for s in main_ones] == list(chapters)
            and all(chapters[s["chapter"]].startswith(f"# {s['number']}{'.' if s['number'].isdigit() else ':'} {s['name']}\n") for s in main_ones))
    c.check("demo: every scenario is linked from its chapter, addresses are unique",
            len(set(ids)) == len(ids) and all(f"{PAGES}demo/replay.html#{s['id']})" in chapters[s["chapter"]] for s in scenarios))
    readme_talk = re.findall(r"^> \*\*\w+:\*\* (.+?)(?:<br>)?$", (ROOT / "README.md").read_text(encoding="utf-8"), re.M)
    c.check("README.md: the conversation is quoted word for word from the examples", len(readme_talk) == 6 and all(q in texts for q in readme_talk))

    # Text as a first-class channel and the act `say` (spec § 3.2, v0.8)
    fs = {p.stem: load(p) for p in sorted((EXAMPLES / "free-speech").glob("*.json"))}
    for name, ex in fs.items():
        c.expect(f"example free-speech/{name}", NEG, ex, True)
    say = fs["05-say-buyer"]
    c.expect("say without text", CORE, mutate(say, lambda m: m.pop("text")), False)
    c.expect("say with empty text", CORE, mutate(say, lambda m: m.update(text="")), False)
    c.expect("say may be signed (not required)", CORE, mutate(say, lambda m: m.update(signature=SIG)), True)
    c.expect("say with a body is tolerated (unknown content ignored)", CORE, mutate(say, lambda m: m.update(body={"x": 1})), True)
    c.expect("say is a core act (no extension needed)", CORE, say, True)
    c.check("free-speech: every agent message carries text", all(m.get("text") for m in fs.values()))
    c.check("free-speech: say has no structured content", "body" not in say)
    last_seq, seq_ok = {}, True
    for m in fs.values():
        seq_ok = seq_ok and m["seq"] > last_seq.get(m["from"], 0)
        last_seq[m["from"]] = m["seq"]
    c.check("free-speech: seq increases per sender", seq_ok)
    c.check("free-speech: the competitor price is in the text, not in the structure",
            "165" in fs["03-counter-buyer"]["text"] and "16500" not in json.dumps(fs["03-counter-buyer"]["body"]))

    # Seller threads toward the buyer + comparison summary (spec § 5.6)
    st = {p.stem: load(p) for p in sorted((EXAMPLES / "marketplace-seller-threads").glob("*.json"))}
    for name, m in st.items():
        c.expect(f"seller-threads {name} (rfq)", RFQ, m, True)
    c.check("seller-threads: every seller thread is opened by the marketplace with an offer",
            all(next(m for m in st.values() if m["thread_id"] == t)["act"] == "offer" for t in ("t-a", "t-b")))
    summaries = [m for m in st.values() if m["thread_id"] == "s1" and m["act"] == "offer"]
    c.check("seller-threads: the summary is indicative (never acceptable) and points seller threads",
            all(m["body"]["offer"]["binding"] == "indicative" for m in summaries)
            and all(o["option_id"] in ("t-a", "t-b") for m in summaries for o in m["body"]["offer"]["options"]))
    c.check("seller-threads: a new summary replaces the previous one",
            summaries[1]["body"]["offer"]["supersedes"] == summaries[0]["body"]["offer"]["offer_id"])
    firm_option = next(o for o in summaries[1]["body"]["offer"]["options"] if o["option_id"] == "t-a")
    c.check("seller-threads: the summary shows which thread holds a firm offer, with the same total as that thread's offer",
            firm_option["binding"] == "firm" and firm_option["pricing"]["total"] == st["06-counter-marketplace"]["body"]["offer"]["pricing"]["total"])
    c.check("seller-threads: the buyer's accept and the commit are in the seller thread of the accepted offer, same total",
            st["08-accept"]["thread_id"] == st["09-commit"]["thread_id"] == "t-a"
            and st["08-accept"]["body"]["offer_id"] == st["09-commit"]["body"]["commitment"]["offer_id"]
            and st["09-commit"]["body"]["commitment"]["total"] == st["06-counter-marketplace"]["body"]["offer"]["pricing"]["total"])
    c.check("seller-threads: the other seller thread is closed, and no option names its seller (`disclose_sellers` false: only an opaque `seller_ref`)",
            st["10-close-other-thread"]["act"] == "close"
            and all(set(o["source"]) == {"seller_ref"} for m in summaries for o in m["body"]["offer"]["options"]))
    last = {}
    ok = True
    for m in sorted(st.values(), key=lambda x: x["message_id"]):
        key = (m["thread_id"], m["from"])
        ok = ok and m["seq"] > last.get(key, 0) and m["session_id"] == "s1"
        last[key] = m["seq"]
    c.check("seller-threads: one session, seq increasing per thread and sender", ok)
    c.expect("firm option without valid_until", RFQ, mutate(st["07-synthesis-updated"], lambda m: m["body"]["offer"]["options"][0].pop("valid_until")), False)

    # Dialogue: questions, answers, disclosure with consent (spec § 5.8)
    mk = {p.stem: load(p) for p in sorted((EXAMPLES / "marketplace-merchant-of-record").glob("*.json"))}

    def dialogue_invariants(msgs):
        """What JSON Schema cannot express about a set of messages (spec § 5.2, 5.8, 9)."""
        problems = []
        ordered = [msgs[k] for k in sorted(msgs)]
        last_seq, last_time = {}, ""
        for m in ordered:
            key = (m["thread_id"], m["from"])
            if m["seq"] <= last_seq.get(key, 0):
                problems.append(f"seq not increasing for {m['message_id']}")
            last_seq[key] = m["seq"]
            if m["sent_at"] < last_time:
                problems.append(f"time goes backwards at {m['message_id']}")
            last_time = m["sent_at"]
        by_id = {m["message_id"]: m for m in ordered}
        for m in ordered:
            if m["act"] == "answer":
                q = by_id.get(m.get("in_reply_to"))
                if q is None or q["act"] != "question":
                    problems.append(f"{m['message_id']}: an answer must reply to a question of the set")
                elif q["from"] != m["to"] or q["to"] != m["from"]:
                    problems.append(f"{m['message_id']}: an answer goes back to the author of the question")
            if m["act"] == "disclose":
                c = m["body"]["consent"]
                if m["to"] not in c["recipients"]:
                    problems.append(f"{m['message_id']}: the addressee is not named in the consent")
                orig = by_id.get(m.get("in_reply_to"))
                relayed = [o for o in ordered if o["act"] == "disclose" and o is not m and o["body"]["values"] == m["body"]["values"] and o["sent_at"] < m["sent_at"]]
                for o in relayed:
                    if o["body"]["consent"]["recipients"] != c["recipients"]:
                        problems.append(f"{m['message_id']}: a relay must not change the consent recipients")
        return problems

    for label, ms, ok in (
        ("marketplace example: dialogue consistent", mk, True),
        ("dialogue: answer without a question", {**mk, "03c-answer-buyer": mutate(mk["03c-answer-buyer"], lambda m: m.update(in_reply_to="06-offer-to-buyer-menu"))}, False),
        ("dialogue: answer sent to the wrong party", {**mk, "03d-answer-seller-42": mutate(mk["03d-answer-seller-42"], lambda m: m.update(to="https://seller-17.example/.well-known/ucp"))}, False),
        ("dialogue: seq goes backwards", {**mk, "03b-question-marketplace": mutate(mk["03b-question-marketplace"], lambda m: m.update(seq=1))}, False),
        ("dialogue: relay extends the consent recipients", {**mk, "14c-disclose-seller-42": mutate(mk["14c-disclose-seller-42"], lambda m: m["body"]["consent"]["recipients"].append("https://seller-17.example/.well-known/ucp"))}, False),
        ("dialogue: addressee missing from the consent", {**mk, "14b-disclose-buyer": mutate(mk["14b-disclose-buyer"], lambda m: m["body"]["consent"].update(recipients=["https://seller-42.example/.well-known/ucp"]))}, False),
    ):
        c.count += 1
        if (not dialogue_invariants(ms)) == ok:
            print(f"ok     {label}")
        else:
            c.failures += 1
            print(f"FAIL   {label}: {dialogue_invariants(ms)}")

    c.expect("question without topic is valid (v0.11: no structured body)", CORE, mk["01a-question-marketplace"], True)
    c.expect("question with an empty body is valid", CORE, mutate(mk["01a-question-marketplace"], lambda m: m.update(body={})), True)
    c.expect("question carrying a topic is refused (the body is empty)", CORE, mutate(mk["01a-question-marketplace"], lambda m: m.update(body={"topic": "usage"})), False)
    c.expect("question without text is refused (the text is the question)", CORE, mutate(mk["01a-question-marketplace"], lambda m: m.pop("text")), False)
    c.expect("request_disclosure without purpose", CORE, mutate(mk["14a-request-disclosure-marketplace"], lambda m: m["body"].pop("purpose")), False)
    c.expect("disclose without consent", CORE, mutate(mk["14b-disclose-buyer"], lambda m: m["body"].pop("consent")), False)
    c.expect("disclose with consent without recipients", CORE, mutate(mk["14b-disclose-buyer"], lambda m: m["body"]["consent"].pop("recipients")), False)
    c.expect("disclose with an invalid retention", CORE, mutate(mk["14b-disclose-buyer"], lambda m: m["body"]["consent"].update(retention="30 days")), False)
    c.expect("answer relayed to a seller keeps the origin marker", RFQ, mk["03d-answer-seller-42"], True)

    # Invalid cases on these acts
    dec = load(EXAMPLES / "escalation" / "01-escalate.json")
    conf = load(EXAMPLES / "escalation" / "02-confirm.json")
    c.expect("confirm without signature", CORE, mutate(conf, lambda m: m.pop("signature")), False)
    c.expect("escalate with a single option", CORE, mutate(dec, lambda m: m["body"]["decision"].update(options=[m["body"]["decision"]["options"][0]])), False)
    c.expect("decline_to_offer without reason is valid (v0.11: optional)", CORE, mutate(load(EXAMPLES / "no-transaction" / "01-decline-to-offer.json"), lambda m: m["body"].pop("reason")), True)
    c.expect("close without reason is valid (v0.11: optional)", CORE, mutate(load(EXAMPLES / "reopening" / "01-close-no-agreement.json"), lambda m: m["body"].pop("reason")), True)
    c.expect("close with a registry reason is valid", CORE, load(EXAMPLES / "reopening" / "01-close-no-agreement.json"), True)
    c.expect("reject without reason is valid (v0.11: optional)", CORE, {**load(EXAMPLES / "reopening" / "01-close-no-agreement.json"), "act": "reject", "body": {"offer_id": "o1"}}, True)
    c.expect("redirect without alternatives", CORE, mutate(load(EXAMPLES / "no-transaction" / "03-redirect.json"), lambda m: m["body"].update(alternatives=[])), False)
    c.expect("defer without condition", CORE, mutate(load(EXAMPLES / "no-transaction" / "02-defer.json"), lambda m: m["body"].pop("condition")), False)
    err = load(EXAMPLES / "errors" / "01-offer-expired.json")
    c.expect("error without in_reply_to", CORE, mutate(err, lambda m: m.pop("in_reply_to")), False)
    c.expect("error with unknown code without namespace", CORE, mutate(err, lambda m: m["body"].update(code="oops")), False)
    c.expect("error rate_limited with negative retry_after", CORE, mutate(load(EXAMPLES / "errors" / "06-rate-limited.json"), lambda m: m["body"].update(retry_after=-1)), False)
    rev = load(EXAMPLES / "revision" / "01-revise.json")
    c.expect("revise without signature", CORE, mutate(rev, lambda m: m.pop("signature")), False)
    c.expect("revise without revises", CORE, mutate(rev, lambda m: m["body"].pop("revises")), False)
    c.expect("revise without need or constraints", CORE, mutate(rev, lambda m: m["body"].pop("constraints")), False)
    c.expect("revise: private constraint on the wire", CORE, mutate(rev, lambda m: m["body"]["constraints"][0].update(visibility="private")), False)
    # Continuing after a closing (spec § 5.2): follows
    fol = load(EXAMPLES / "reopening" / "02-request-follows.json")
    clo = load(EXAMPLES / "reopening" / "01-close-no-agreement.json")
    c.expect("request follows: empty reference", CORE, mutate(fol, lambda m: m["body"].update(follows="")), False)
    c.expect("request follows: not a string", CORE, mutate(fol, lambda m: m["body"].update(follows=1)), False)
    c.expect("request without follows", CORE, mutate(fol, lambda m: m["body"].pop("follows")), True)
    c.check("follows points to the closed session", fol["body"]["follows"] == clo["session_id"] and clo["act"] == "close")
    c.check("follows opens a new session", fol["session_id"] != fol["body"]["follows"])
    ap2c = load(EXAMPLES / "direct-seller" / "04-commit-ap2-checkout.json")
    c.expect("commit ap2_checkout (seller mode) without merchant_authorization", AP2, mutate(ap2c, lambda m: m["body"]["commitment"].pop("merchant_authorization")), False)

    # Checkout extension (real UCP schemas required)
    if args.ucp_schemas:
        base = {
            "ucp": {"version": "2026-08-25", "status": "success", "payment_handlers": {}},
            "id": "chk_8f3a21", "status": "incomplete", "currency": "EUR",
            "line_items": [],
            "totals": [{"type": "subtotal", "amount": 18200}, {"type": "total", "amount": 18200}],
            "links": [],
        }
        ref = "#/$defs/dev.ucp.shopping.checkout"
        with_neg = {**base, "intent": {"offer_id": "o3", "thread_id": "s1-v42"}}
        c.expect("UCP checkout + negotiation", CHECKOUT, with_neg, True, ref)
        c.expect("UCP checkout without negotiation", CHECKOUT, base, True, ref)
        c.expect("UCP checkout, negotiation without offer_id", CHECKOUT, {**base, "intent": {"thread_id": "t"}}, False, ref)
        c.expect("UCP checkout, applied.total as float", CHECKOUT, {**base, "intent": {
            "offer_id": "o3", "applied": {"offer_id": "o3", "total": 18200.5}}}, False, ref)

    # End-to-end example: the marketplace's UCP checkout (real UCP schemas required)
    if args.ucp_schemas:
        ucp_dir = EXAMPLES / "marketplace-merchant-of-record" / "ucp"
        request_co = load(ucp_dir / "16-checkout-update-request.json")
        ready = load(ucp_dir / "17-checkout-ready.json")
        done = load(ucp_dir / "18-checkout-completed.json")
        with_ext = {
            "intent": CHECKOUT + "#/$defs/dev.ucp.shopping.checkout",
            "fulfillment": UCP_BASE + "shopping/fulfillment.json#/$defs/dev.ucp.shopping.checkout",
            "AP2": UCP_BASE + "common/payment_ap2_mandate.json#/$defs/dev.ucp.shopping.checkout",
        }
        for label, co in (("ready", ready), ("completed", done)):
            for ext, ref in with_ext.items():
                c.expect(f"checkout {label} valid for extension {ext}", ref, co, True)
        expired = load(ucp_dir / "19-checkout-offer-expired.json")
        c.expect("checkout: expired offer (UCP message) valid", CHECKOUT + "#/$defs/dev.ucp.shopping.checkout", expired, True)
        c.expect("update request: negotiation object", CHECKOUT + "#/$defs/intent_object", request_co["intent"], True)

        def invariants(commit_msg, accept_msg, offer_msg, co):
            """What JSON Schema cannot express: the checkout reflects the commitment (spec § 8.2)."""
            cm = commit_msg["body"]["commitment"]
            line = offer_msg["body"]["offer"]["lines"][0]
            problems = []
            if co["intent"]["offer_id"] != accept_msg["body"]["offer_id"]:
                problems.append("checkout offer_id differs from the accepted offer")
            if co["intent"]["applied"]["offer_id"] != cm["offer_id"]:
                problems.append("applied.offer_id differs from the commitment")
            if co["intent"]["applied"]["total"] != cm["total"]["amount"]:
                problems.append("applied.total differs from the commitment")
            totals = {t["type"]: t["amount"] for t in co["totals"]}
            if totals["total"] != cm["total"]["amount"]:
                problems.append("checkout total differs from the commitment")
            if co["currency"] != cm["total"]["currency"]:
                problems.append("different currency")
            if totals["subtotal"] + totals.get("fulfillment", 0) != totals["total"]:
                problems.append("subtotal + shipping != total")
            li = co["line_items"][0]
            if li["item"]["price"] != line["unit_price"]["amount"] or li["quantity"] != line["quantity"]:
                problems.append("line differs from the offer")
            if cm["checkout_id"] != co["id"]:
                problems.append("checkout_id differs")
            return problems

        commit_msg, accept_msg = examples["14-commit"], examples["11-accept"]
        offer_msg = examples["10-offer-to-buyer-revised"]
        for label, co, expect_ok in (
            ("ready checkout consistent with the commitment", ready, True),
            ("completed checkout consistent with the commitment", done, True),
            ("checkout total changed", mutate(ready, lambda m: m["totals"][-1].update(amount=18500)), False),
            ("applied.total changed", mutate(ready, lambda m: m["intent"]["applied"].update(total=18000)), False),
            ("line price changed", mutate(ready, lambda m: m["line_items"][0]["item"].update(price=19900)), False),
            ("different applied offer", mutate(ready, lambda m: m["intent"].update(offer_id="m1")), False),
        ):
            c.count += 1
            ok = (not invariants(commit_msg, accept_msg, offer_msg, co)) == expect_ok
            if not ok:
                c.failures += 1
                print(f"FAIL   {label}: {invariants(commit_msg, accept_msg, offer_msg, co)}")
            else:
                print(f"ok     {label}")

    # Offer lifecycle: accepting ends the other open offers, expiry does not close the thread (spec § 5.3, v0.14.3)
    def lifecycle_problems(msgs):
        """What JSON Schema cannot express: which offers can still be answered (spec § 5.3)."""
        from datetime import datetime
        when = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
        problems, offers, last_seq = [], {}, {}
        for m in msgs:
            act, who, mid = m["act"], m["from"], m["message_id"]
            if m["seq"] <= last_seq.get(who, 0):
                problems.append(f"{mid}: seq not increasing")
            last_seq[who] = m["seq"]
            if act in ("offer", "counter"):
                o = m["body"]["offer"]
                if act == "counter":
                    target = offers.get(o["responds_to"])
                    if target is None or target["author"] == who:
                        problems.append(f"{mid}: counter does not answer an offer of the other party")
                    elif target["status"] == "lapsed":
                        problems.append(f"{mid}: answers a lapsed offer (invalid_transition)")
                for e in offers.values():  # at most one open offer per party (§ 5.2)
                    if e["author"] == who and e["status"] == "open":
                        e["status"] = "superseded"
                offers[o["offer_id"]] = {"author": who, "offer": o, "status": "open"}
            elif act in ("accept", "reject"):
                e = offers.get(m["body"]["offer_id"])
                if e is None or e["author"] == who:
                    problems.append(f"{mid}: {act} does not cite an offer of the other party")
                elif e["status"] == "lapsed":
                    problems.append(f"{mid}: {act} of a lapsed offer (invalid_transition)")
                elif e["status"] != "open":
                    problems.append(f"{mid}: {act} of an offer that is {e['status']} (invalid_transition)")
                elif act == "accept" and when(e["offer"]["valid_until"]) < when(m["sent_at"]):
                    problems.append(f"{mid}: accept of an expired offer (offer_expired)")
                elif act == "accept":
                    e["status"] = "accepted"
                    for other in offers.values():  # accepting ends the other open offers
                        if other["status"] == "open":
                            other["status"] = "lapsed"
                else:
                    e["status"] = "rejected"
        return problems

    def thread_of(folder):
        return [load(p) for p in sorted((EXAMPLES / "offer-lapse" / folder).glob("*.json"))]

    def with_msg(msgs, **kw):
        """The thread plus one more message (a refused case): kw = message fields."""
        last = msgs[-1]
        extra = {**last, **kw}
        return msgs + [extra]

    for folder in ("accept-ends-counter", "expiry-with-counter"):
        for p in sorted((EXAMPLES / "offer-lapse" / folder).glob("*.json")):
            ex = load(p)
            c.expect(f"example offer-lapse/{folder}/{p.stem}", NEG if ex["act"] == "counter" else CORE, ex, True)
    acc, exp = thread_of("accept-ends-counter"), thread_of("expiry-with-counter")
    S42, BUY = "https://seller-42.example/.well-known/ucp", "https://buyer.example/.well-known/ucp"
    late = lambda act, body, seq, at: dict(act=act, body=body, seq=seq, sent_at=at, message_id="late", **{"from": S42, "to": BUY})
    for label, th, ok in (
        ("offer-lapse: the buyer accepts the first offer, its counter-offer lapses", acc, True),
        ("offer-lapse: the first offer expires, the counter-offer is rejected, a new offer is accepted", exp, True),
        ("offer-lapse: the seller accepts the lapsed counter-offer", with_msg(acc[:5], **late("accept", {"offer_id": "o2"}, 3, "2026-10-25T10:03:00Z")), False),
        ("offer-lapse: the seller rejects the lapsed counter-offer", with_msg(acc[:5], **late("reject", {"offer_id": "o2"}, 3, "2026-10-25T10:03:00Z")), False),
        ("offer-lapse: the lapsed counter-offer is not revived after offer_unavailable",
         with_msg(acc[:4] + [dict(acc[4], act="error", message_id="unavail", body={"code": "offer_unavailable"})], **late("accept", {"offer_id": "o2"}, 4, "2026-10-25T10:03:30Z")), False),
        ("offer-lapse: the seller accepts the counter-offer after the first offer expired", [*exp[:3], mutate(exp[3], lambda m: m.update(act="accept", body={"offer_id": "o2"}))], True),
        ("offer-lapse: accepting the expired offer is refused", with_msg(exp[:4], act="accept", body={"offer_id": "o1"}, message_id="late", sent_at="2026-10-25T10:10:45Z", seq=4, **{"from": BUY, "to": S42}), False),
        ("offer-lapse: the seller accepts the counter-offer it has just rejected", with_msg(exp[:4], **late("accept", {"offer_id": "o2"}, 3, "2026-10-25T10:10:20Z")), False),
    ):
        c.count += 1
        probs = lifecycle_problems(th)
        if (not probs) == ok:
            print(f"ok     {label}")
        else:
            c.failures += 1
            print(f"FAIL   {label}: {probs}")

    print(f"\n{c.count} checks, {c.failures} failure(s)")
    return 1 if c.failures else 0


if __name__ == "__main__":
    sys.exit(main())
