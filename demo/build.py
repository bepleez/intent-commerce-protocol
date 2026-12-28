"""Builds demo/replay.html: an interactive replay of the examples.

The specification version shown on the page is read from the title of spec/intent.md.

Usage: python demo/build.py
Reads examples/ and demo/template.html, writes demo/replay.html. No dependency.
Also writes the one wrapped example, examples/direct-seller-negotiation/ucp/02-offer-a2a.json, from 02-offer.json.
The scenarios follow the chapters of chapters/: same order, same titles. Each has its own
address, demo/replay.html#<id>; an unknown address opens chapter 1.
The page contains only the invented example data of this repository.
"""
import json, glob, re, sys
from pathlib import Path
from a2a import CAPABILITY, wrap
ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"
HOST = {"buyer.example": "buyer", "marketplace.example": "marketplace", "seller-42.example": "seller42", "seller-17.example": "seller17", "chat-gateway.example": "gateway", "widget-gateway.example": "widget", "seller-7.example": "seller7", "shop.example": "shop"}

def actor(url): return HOST[url.split("//")[1].split("/")[0]]
def load(path): return json.loads(Path(path).read_text())
def eur(c): return "€%.2f" % (c / 100)

def term(t):
    typ = t["type"].split(".")[-1]; v = t.get("value")
    if t["type"].endswith("delivery.free"): return "Free delivery"
    if t["type"].endswith("delivery.date"): return "Delivery by " + v
    if t["type"].endswith("delivery.zone"): return "Delivery zone " + v
    return typ + (": " + str(v) if v is not None else "")

def offer_facts(o, extra=None):
    f = [("Offer", o["offer_id"] + (" (" + o["binding"] + ")" if o.get("binding") else ""))]
    if "pricing" in o:
        f.append(("Total", eur(o["pricing"]["total"]["amount"]) + (" incl. tax" if o["pricing"].get("tax_included") else "")))
        if o["pricing"].get("list_price"): f.append(("List price", eur(o["pricing"]["list_price"]["amount"])))
    if o.get("sponsored"): f.append(("Sponsored", (o.get("label") or "Sponsored") + (" · paid by " + o["sponsor"]["name"] if o.get("sponsor") else "")))
    if o.get("terms"): f.append(("Terms", "; ".join(term(t) for t in o["terms"])))
    for op in o.get("options", []):
        parts = [eur(op["pricing"]["total"]["amount"])] + ([op["title"]] if op.get("title") else []) + ["; ".join(term(t) for t in op.get("terms", []))] * bool(op.get("terms"))
        if op.get("source"): parts.append("source " + (op["source"].get("seller_ref") or op["source"]["seller"]))
        f.append(("Option " + op["option_id"], " · ".join(parts)))
    if o.get("responds_to"): f.append(("Answers", o["responds_to"] + (" / " + o["responds_to_option"] if o.get("responds_to_option") else "")))
    if o.get("supersedes"): f.append(("Replaces", o["supersedes"]))
    if o.get("accept_signature"): f.append(("Accept needs", {"agent": "the buyer agent's signature", "attested": "a signature or a gateway attestation", "none": "nothing (the commitment binds the seller alone)"}[o["accept_signature"]]))
    if o.get("valid_until"): f.append(("Valid until", o["valid_until"].replace("T", " ").replace("Z", " UTC")))
    return f

def constraint_text(c):
    v = c["value"]
    name = c["type"].split(".")[-1].replace("_", " ")
    return "%s: %s · visible to %s" % (name, v, c["visibility"] + (" (marketplace only)" if c["visibility"] == "marketplace" else ""))

def dialogue_facts(m):
    b = m.get("body", {}); act = m["act"]
    if act == "question": return [("Says", m.get("text", ""))]
    if act == "answer":
        f = [("Says", m.get("text", "")), ("Replies to", m["in_reply_to"])]
        for c in b.get("data", {}).get("constraints", []): f.append(("Answer", constraint_text(c) + (" · origin " + c["origin"] if c.get("origin") else "")))
        return f
    if act == "request_disclosure": return [("Says", m.get("text", "")), ("Fields", ", ".join(b["fields"])), ("Purpose", b["purpose"])]
    if act == "disclose":
        c = b["consent"]; a = b["values"]["delivery_address"]
        return [("Consent for", ", ".join(c["fields"])), ("Purpose", c["purpose"]), ("Kept", c["retention"] + " · revocable" if c["revocable"] else c["retention"]), ("May receive it", str(len(c["recipients"])) + " named parties (marketplace and the shipping supplier)"), ("Value", a["line1"] + ", " + a["postal_code"] + " " + a["city"] + " (invented)")]
    return None

def prices_of(m):
    b = m.get("body", {})
    o = b.get("offer")
    if not o: return []
    if "options" in o: return [(op["pricing"]["total"]["amount"], op["option_id"]) for op in o["options"]]
    return [(o["pricing"]["total"]["amount"], o["offer_id"])]

# Who speaks to whom in A2A: the buyer's side is the client, a marketplace answers buyers and is the client of its sellers.
SIDE = {"buyer": 0, "gateway": 0, "widget": 0, "marketplace": 1, "seller42": 2, "seller17": 2, "seller7": 2, "shop": 2}

def wire(m):
    """The server creates the task: the client's first message of a thread has no taskId. The task ids are invented."""
    from_client = SIDE[actor(m["from"])] < SIDE[actor(m["to"])]
    opens = from_client and m["seq"] == 1 and not m.get("in_reply_to")
    return wrap(m, from_client, None if opens else "task-" + m["thread_id"])

def ours_in(doc, path=()):
    """Paths of what our capability adds to a UCP document: our keys, and the `intent` object of our checkout extension."""
    found = []
    for k, v in (doc.items() if isinstance(doc, dict) else enumerate(doc) if isinstance(doc, list) else ()):
        if isinstance(k, str) and (k == CAPABILITY or k.startswith(CAPABILITY + ".") or (k == "intent" and not path)):
            found.append([*path, k])
        else:
            found += ours_in(v, (*path, k))
    return found

# The closed JSON panels under a step. `ours`: paths of the parts that are ours; `base`: who the rest belongs to.
def message_panels(m):
    return [{"kind": "message", "title": "Our message (JSON)", "json": m},
            {"kind": "wire", "title": "On the wire (A2A)", "json": wire(m), "base": "A2A", "ours": [["extensions", 0], ["parts", 0, "data", CAPABILITY]],
             "note": "The same message, inside the A2A message that carries it. The conversation is contextId. "
                     + ("The thread is taskId, an identifier created by the A2A server." if "taskId" in wire(m) else "There is no taskId yet: the A2A server, the agent that receives this first message, creates it.")
                     + (" The words are repeated in a text part, for agents that read only text." if m.get("text") else "")}]

def ucp_panel(doc, title="UCP message (JSON)"):
    ours = ours_in(doc)
    return {"kind": "ucp", "title": title, "json": doc, "base": "UCP", "ours": ours,
            "note": "" if ours else "Everything here is ordinary UCP. Nothing is ours."}

def build_step(m, ann, tier, hidden, prow, labelmap):
    b = m.get("body", {}); act = m["act"]
    badges = []
    if m.get("attestation"): badges.append("attested by gateway")
    if act in ("offer", "counter") and b["offer"].get("binding") == "firm": badges.append("firm offer")
    if act in ("offer", "counter") and b["offer"].get("sponsored"): badges.append("sponsored")
    if m.get("signature"): badges.append("signed")
    if act in ("question", "answer", "request_disclosure", "disclose"): badges.append("dialogue")
    short = act
    pr = prices_of(m)
    if act in ("offer", "counter"):
        if len(pr) == 1: short = act + " · " + eur(pr[0][0])
        else: short = act + " · " + " / ".join(eur(a) for a, _ in pr)
    elif act == "commit": short = "commit · " + eur(b["commitment"]["total"]["amount"])
    elif act == "say": short = "say"
    elif act == "accept": short = "accept · " + b["offer_id"] + ("/" + b["option_id"] if b.get("option_id") else "")
    elif act == "close": short = "close" + (" · " + b["reason"].split(".")[-1].replace("_", " ") if b.get("reason") else "")
    elif act == "award": short = "award"
    elif act == "solicit": short = "solicit"
    elif act == "outcome": short = "outcome · " + b["outcome"]["status"]
    elif act == "question": short = "question"
    elif act == "answer": short = "answer"
    elif act == "request_disclosure": short = "request address"
    elif act == "disclose": short = "disclose · consent"
    facts = ann.get("facts")
    if facts is None:
        if act in ("offer", "counter"): facts = offer_facts(b["offer"])
        elif act == "say": facts = [("Says", m.get("text", "")), ("Category", "none: the receiver interprets")]
        elif act == "accept":
            facts = [("Accepts offer", b["offer_id"] + (" / option " + b["option_id"] if b.get("option_id") else ""))]
            if m.get("attestation"):
                at = m["attestation"]; facts.append(("Attestation", "via " + at["channel"] + " · principal " + ("authenticated" if at["principal_authenticated"] else "not authenticated") + " · not the buyer's signature"))
            if not m.get("signature"): facts.append(("Buyer signature", "none"))
        elif act == "commit":
            c = b["commitment"]
            facts = [("Method", c["method"])] + ([("Option", c["option_id"])] if c.get("option_id") else []) + [("Checkout" if "checkout_id" in c else "Code", c.get("checkout_id") or c.get("code"))] + ([("Additional codes", ", ".join(c["additional_codes"]))] if c.get("additional_codes") else []) + [("Total", eur(c["total"]["amount"])), ("Valid until", c["expires_at"].replace("T", " ").replace("Z", " UTC"))] + ([("Proof", "token anyone can check with the public keys at " + c["proof"]["jwks_uri"])] if c.get("proof") else [])
        elif act == "award": facts = [("Thread", b["thread_id"]), ("Offer", b["offer_id"])]
        elif act == "close": facts = [("Reason", b["reason"])] if b.get("reason") else []
        elif act == "outcome": facts = [("Status", b["outcome"]["status"]), ("Amount", eur(b["outcome"]["amount"]["amount"]))]
        else: facts = dialogue_facts(m) or []
    skip = ann.get("skip", ())
    badges = [x for x in badges if x not in skip]
    facts = [f for f in facts if f[0] not in skip]
    return {
        "id": m["message_id"], "from": actor(m["from"]), "to": actor(m["to"]), "tier": tier, "thread": m["thread_id"], "act": act,
        "short": short, "title": ann["title"], "plain": ann["plain"], "facts": facts, "held": ann.get("held", []),
        "insight": ann.get("insight"), "badges": badges, "panels": message_panels(m),
        "visibleTo": ann["visibleTo"], "hiddenReasons": hidden,
        "prices": [{"amount": a, "label": l, "row": prow(m, l)} for a, l in pr],
    }

# ---------------- marketplace scenario ----------------
D = EX / "marketplace-merchant-of-record"
M = {Path(p).stem: load(p) for p in sorted(glob.glob(str(D / "*.json")))}
U = {Path(p).stem: load(p) for p in sorted(glob.glob(str(D / "ucp" / "*.json")))}
BM = ["buyer", "marketplace"]
HID_BUYER_SELLERTIER = "This message is between the marketplace and a supplier. In this scenario the buyer deals only with the marketplace: it never sees supplier threads, supplier prices or the marketplace's counter-offers to suppliers."
HID_SELLER_BUYERTIER = "This message belongs to the buyer–marketplace thread. A seller only sees its own thread with the marketplace: never the buyer's messages, mandate or counter-offers."
HID_OTHER_SELLER = "Each seller has a private thread with the marketplace (sealed auction). {v} never sees another seller's offers, counter-offers or the result of their negotiation."
def hidden_for(tier, seller=None):
    h = {}
    if tier in ("buyer", "ucp"):
        h["seller42"] = HID_SELLER_BUYERTIER; h["seller17"] = HID_SELLER_BUYERTIER
    else:
        h["buyer"] = HID_BUYER_SELLERTIER
        other = "seller17" if seller == "seller42" else "seller42"
        h[other] = HID_OTHER_SELLER.format(v="Seller " + other[-2:])
    return h

b = lambda *a: list(a)
ann_m = {
 "01a-question-marketplace": dict(title="The marketplace asks what it is for", tier="buyer",
   plain="Before asking any supplier, the marketplace asks the buyer what the drill is for. This is the marketplace's own question: no seller is involved yet. It helps choose suppliers and write the solicitation.",
   held=["Nothing private is asked: the question is about use, not about the buyer's budget."],
   visibleTo=BM),
 "01b-answer-buyer": dict(title="The buyer answers, and chooses who may see it", tier="buyer",
   plain="The buyer answers: occasional use, at home. Each element it gives carries its own visibility. The usage may be passed to suppliers; what the buyer says about its budget stays with the marketplace.",
   held=["What the buyer says about its budget is visible to the marketplace only."],
   visibleTo=BM),
 "03a-question-seller-42": dict(title="Seller 42 asks a question", tier="seller", seller="seller42",
   plain="Seller 42 wants to understand what to offer: does the buyer already own batteries for an 18 V platform? It can quote the tool alone or in a kit. A seller never talks to the buyer, so the question goes to the marketplace, in Seller 42's own thread.",
   held=["Seller 17 is not told that Seller 42 asked."],
   visibleTo=["marketplace", "seller42"]),
 "03b-question-marketplace": dict(title="The marketplace relays the question", tier="buyer",
   plain="The marketplace asks the buyer the same thing, as its own question. It does not name the supplier, because the rules say suppliers are not disclosed.",
   visibleTo=BM),
 "03c-answer-buyer": dict(title="The buyer answers", tier="buyer",
   plain="The buyer says it already owns 18 V batteries, and allows this to be passed to suppliers (visibility: counterparty). A short answer is enough: the agents did not need a human here.",
   visibleTo=BM),
 "03d-answer-seller-42": dict(title="The answer reaches only the supplier who asked", tier="seller", seller="seller42",
   plain="The marketplace passes the answer to Seller 42, unaltered and marked as coming from the buyer. Seller 42 can now tailor its offer. Seller 17 did not ask and is not told.",
   held=["Who the buyer is, its budget and its mandate."],
   visibleTo=["marketplace", "seller42"]),
 "14a-request-disclosure-marketplace": dict(title="The marketplace asks for the delivery address", tier="buyer",
   plain="The order is paid. To ship it, the marketplace asks for the delivery address and says why. Personal data is never obtained through a plain question: it needs a request and a consent.",
   visibleTo=BM),
 "14b-disclose-buyer": dict(title="The buyer discloses it, with a consent", tier="buyer",
   plain="The buyer sends the address together with a consent: purpose, retention of 30 days, revocable, and the exact parties that may receive it: the marketplace and Seller 42.",
   held=["Seller 17, and any other party, are not named: they never get the address."],
   visibleTo=BM),
 "14c-disclose-seller-42": dict(title="The marketplace passes it on, unchanged", tier="seller", seller="seller42",
   plain="The marketplace passes the same address, with the same consent, to Seller 42 only. A relaying marketplace cannot add recipients to the consent.",
   visibleTo=["marketplace", "seller42"]),
 "01-request": dict(title="The buyer asks for an item", tier="buyer",
   plain="The buyer's agent asks the marketplace for one specific drill, delivered before November 5. The delivery date is marked as shareable with sellers. The request is signed, so the buyer can prove later what it asked.",
   facts=[("Need", "1 × item with GTIN 3165140123456"), ("Constraint", "Delivery by 2026-11-05 · visible to the counterparty"), ("Mandate", "Open checkout mandate attached (names the marketplace as merchant)")],
   held=["Nothing about why the buyer is asking is passed on: the marketplace reads the text and keeps its observations to itself.", "The open payment mandate goes to the marketplace, which is the merchant. Sellers never receive it.", "The buyer's maximum budget is never put in a message."],
   visibleTo=BM),
 "02-solicit-seller-42": dict(title="The marketplace asks Seller 42", tier="seller",
   plain="The marketplace opens a separate thread with Seller 42. It passes on the need, the buyer's delivery date and the usage it answered (both marked as coming from the buyer), its own delivery-zone rule (marked as coming from the marketplace) and the public rules of the exchange.",
   facts=[("Request", "01-request"), ("Constraint 1", "Delivery by 2026-11-05 · origin buyer"), ("Constraint 2", "Usage: occasional at home · origin buyer (from the buyer's answer)"), ("Constraint 3", "Delivery zone FR · origin marketplace"), ("Rules", "marketplace is merchant of record · sealed auction · 3 rounds · award on price 70 % and delivery date 30 %"), ("Fees", "commission charged to the seller · 12 % (illustrative)")],
   held=["No buyer identity, no mandate, no budget.", "Why the buyer asks, and its budget: kept by the marketplace.", "Nothing about Seller 17: sellers are not named to each other."],
   visibleTo=["marketplace", "seller42"], seller="seller42"),
 "03-solicit-seller-17": dict(title="The marketplace asks Seller 17", tier="seller",
   plain="The same request goes to Seller 17 in its own thread, with the same rules. Neither seller knows the other was asked.",
   facts=[("Request", "01-request"), ("Rules", "same as Seller 42 (public)")],
   held=["No buyer identity, no mandate, no budget."],
   visibleTo=["marketplace", "seller17"], seller="seller17"),
 "04-offer-seller-42": dict(title="Seller 42 makes a firm offer", tier="seller",
   plain="Seller 42 answers the marketplace with a firm, signed offer: €180.00, free delivery, before November 3. A firm offer binds its author until it expires.",
   visibleTo=["marketplace", "seller42"], seller="seller42"),
 "05-offer-seller-17": dict(title="Seller 17 makes a firm offer", tier="seller",
   plain="Seller 17 answers with €188.00, free delivery, before November 4. In a sealed auction no seller sees the other's offer.",
   visibleTo=["marketplace", "seller17"], seller="seller17"),
 "06-offer-to-buyer-menu": dict(title="The marketplace shows two proposals", tier="buyer",
   plain="The marketplace presents one offer with two options, from two sellers, under its own name: €180.00 delivered before November 3, or €188.00 before November 4. The sellers appear only as opaque references because the rules say sellers are not disclosed. The marketplace is the party bound toward the buyer.",
   held=["Seller names (only opaque references are shown).", "The commission the marketplace charges the sellers."],
   insight=dict(viewers=["marketplace"], text="Price model of this example: commission. The marketplace's prices equal the sellers' (€180.00 and €188.00) and its commission is charged to the sellers (rules: fees, 12 %, invented). A marketplace could also choose a markup model; the protocol does not fix it (spec § 5.6)."),
   visibleTo=BM),
 "07-counter-buyer": dict(title="The buyer counters on one option", tier="buyer",
   plain="The buyer's agent counters on the first option: €175.00 with free delivery. The counter is firm and signed, and it names the option it answers.",
   held=["The buyer's real ceiling stays private. The counter is a negotiating move, not a limit."],
   visibleTo=BM),
 "08-counter-to-seller-42": dict(title="The marketplace counters Seller 42", tier="seller",
   plain="The marketplace counters Seller 42's offer at €175.00, free delivery, before November 3. Seller 42 sees a counter-offer from the marketplace: not who the buyer is, and not what the buyer wrote.",
   held=["The buyer's identity, its message and its mandate."],
   visibleTo=["marketplace", "seller42"], seller="seller42"),
 "09-offer-seller-42-revised": dict(title="Seller 42 revises its offer", tier="seller",
   plain="Seller 42 replies with €178.00. The new offer replaces its first one and answers the marketplace's counter. A party has at most one open offer per thread.",
   visibleTo=["marketplace", "seller42"], seller="seller42"),
 "10-offer-to-buyer-revised": dict(title="The marketplace revises its offer", tier="buyer",
   plain="The marketplace replaces its menu with a single firm offer: €178.00, free delivery, before November 3. It answers the buyer's counter. The price equals Seller 42's revised offer.",
   visibleTo=BM),
 "11-accept": dict(title="The buyer accepts", tier="buyer",
   plain="The buyer's agent accepts offer m2, with a signature. This comes before the marketplace commits to any seller, so the marketplace is never bound without the buyer.",
   held=["Before accepting, the buyer's agent checks that the offer fits inside the human's open mandate: item, merchant, price ceiling, expiry."],
   visibleTo=BM),
 "12-award-seller-42": dict(title="The marketplace awards Seller 42", tier="seller",
   plain="With the buyer's acceptance in hand, the marketplace awards the deal to Seller 42 on its revised offer o2 (€178.00).",
   visibleTo=["marketplace", "seller42"], seller="seller42"),
 "13-close-seller-17": dict(title="The marketplace closes Seller 17", tier="seller",
   plain="Seller 17 is told the thread is closed, with reason “not awarded”. The rules decide what a losing seller learns; here, only its own rank.",
   held=["The winner's identity, price and terms."],
   visibleTo=["marketplace", "seller17"], seller="seller17"),
 "14-commit": dict(title="The marketplace commits", tier="buyer",
   plain="The marketplace commits to €178.00 through a standard UCP checkout session. The buyer pays the marketplace, which is the merchant of record, not the supplier.",
   visibleTo=BM),
}
ucp_ann = {
 "16-checkout-update-request": dict(title="The buyer's platform applies the offer", plain="Through UCP, the buyer's platform updates the marketplace's checkout and says which accepted offer to apply (m2). The checkout is ordinary UCP; the small `intent` object that names the offer is our checkout extension.", facts=[("Applies offer", "m2"), ("Line item", "1 × marketplace catalogue item")], short="update checkout"),
 "17-checkout-ready": dict(title="The checkout is ready", plain="The marketplace's checkout shows €178.00 with free fulfilment and is ready to complete. It is signed by the merchant, which lets the buyer bind its closed payment mandate to exactly this checkout.", facts=[("Status", "ready_for_complete"), ("Subtotal", "€178.00"), ("Fulfilment", "€0.00"), ("Total", "€178.00"), ("Merchant signature", "present (sample)")], short="checkout ready"),
 "18-checkout-completed": dict(title="The purchase is completed", plain="The platform completes the checkout with the buyer's closed mandate and a payment instrument. UCP creates the order. The negotiation ended in a normal purchase.", facts=[("Status", "completed"), ("Total", "€178.00")], short="checkout completed"),
}
steps_m = []
order = ["01-request","01a-question-marketplace","01b-answer-buyer","02-solicit-seller-42","03-solicit-seller-17","03a-question-seller-42","03b-question-marketplace","03c-answer-buyer","03d-answer-seller-42","04-offer-seller-42","05-offer-seller-17","06-offer-to-buyer-menu","07-counter-buyer","08-counter-to-seller-42","09-offer-seller-42-revised","10-offer-to-buyer-revised","11-accept","12-award-seller-42","13-close-seller-17","14-commit","16-checkout-update-request","17-checkout-ready","18-checkout-completed","14a-request-disclosure-marketplace","14b-disclose-buyer","14c-disclose-seller-42","15-outcome-seller-42"]
def prow_m(m, l): return "buyerTier" if m["thread_id"] == "s1" else "sellerTier"
for key in order:
    if key in M:
        a = dict(ann_m.get(key, {}))
        if key == "15-outcome-seller-42":
            a = dict(title="The marketplace reports the result", tier="seller", plain="The marketplace reports to Seller 42 that the order is paid. This closes the loop and feeds each agent's own log.", visibleTo=["marketplace", "seller42"], seller="seller42")
        tier = a.pop("tier"); seller = a.pop("seller", None)
        steps_m.append(build_step(M[key], a, tier, hidden_for(tier, seller), prow_m, None))
    else:
        a = ucp_ann[key]; raw = U[key]
        n = int(key[:2])
        frm, to = ("buyer", "marketplace") if n in (16,) else ("marketplace", "buyer")
        step = {"id": key, "from": frm, "to": to, "tier": "ucp", "thread": None, "act": "UCP checkout", "short": a["short"], "title": a["title"], "plain": a["plain"],
                "facts": a["facts"], "held": [], "insight": None, "badges": ["UCP · our checkout extension"], "panels": [ucp_panel(raw)],
                "visibleTo": BM, "hiddenReasons": hidden_for("ucp"), "prices": []}
        steps_m.append(step)

# ---------------- direct scenario ----------------
DD = EX / "direct-seller-negotiation"
Dm = {Path(p).stem: load(p) for p in sorted(glob.glob(str(DD / "*.json")))}
BS = ["buyer", "seller42"]
ann_d = {
 "01a-question-seller": dict(title="The seller asks a question", tier="direct",
   plain="Before offering, the seller asks whether November 5 is a hard deadline or whether the buyer could wait a few days for a lower price. It is trying to understand the intent behind the request, not to push a price.",
   visibleTo=BS),
 "01b-answer-buyer": dict(title="The buyer answers", tier="direct",
   plain="The buyer says the date is firm, and allows the seller to know it (visibility: counterparty). The seller can now build its offer around the real constraint.",
   held=["The reason behind it (a weekend project) stays in the text; no other limit of the shopper is revealed."],
   visibleTo=BS),
 "01-request": dict(title="The buyer asks the seller", tier="direct",
   plain="The buyer's agent asks the seller's agent directly. The whole exchange is one thread. The message also carries a mandate: the limits the shopper signed for the agent, which the seller can check.",
   held=["The buyer's maximum budget is never put in a message."], visibleTo=BS),
 "02-offer": dict(title="The seller makes a firm offer", tier="direct", plain="The seller answers with a firm, signed offer: €190.00, delivery before November 3, valid for a few hours.", visibleTo=BS),
 "03-counter-buyer": dict(title="The buyer counters", tier="direct", plain="The buyer counters at €175.00 with free delivery, saying it saw a lower price elsewhere. The counter is firm and signed. Countering is an optional part of the language: both agents must support it.", held=["Any proof of the other price. A claim like this can be attested or left unverifiable; the seller weighs it accordingly."], visibleTo=BS),
 "04-counter-seller": dict(title="The seller counters back", tier="direct", plain="The seller counters at €182.00 with free delivery before November 3. The new offer replaces its first one and answers the buyer's counter.", visibleTo=BS),
 "05-accept": dict(title="The buyer accepts", tier="direct", plain="The buyer accepts offer o3, with a signature. The acceptance must come from the party that did not write the accepted offer.", held=["Before accepting, the buyer's agent checks the offer against the limits the shopper signed."], visibleTo=BS),
 "06-commit": dict(title="The seller commits", tier="direct", plain="The seller commits to €182.00 through a standard UCP checkout session, with the same total as the accepted offer. The payment then happens in the UCP checkout.", visibleTo=BS),
}
SELLER, BUYER = load(DD / "ucp" / "00a-seller-profile.json"), load(DD / "ucp" / "00b-buyer-profile.json")

def shared(a, b):
    """Capabilities that two UCP profiles have in common, with the highest version both declare."""
    a, b = a["ucp"]["capabilities"], b["ucp"]["capabilities"]
    both = {name: {e["version"] for e in a[name]} & {e["version"] for e in b[name]} for name in a if name in b}
    return {name: max(v) for name, v in both.items() if v}

def shared_facts(common):
    names = lambda mine: ", ".join(n for n in common if n.startswith(CAPABILITY) == mine)
    return [("Both declare, from UCP", names(False)), ("Both declare, ours", names(True)), ("Version of ours", common[CAPABILITY])]

(DD / "ucp" / "02-offer-a2a.json").write_text(json.dumps(wire(Dm["02-offer"]), ensure_ascii=False, indent=2) + "\n")
steps_d = [{"id": "profiles", "from": "buyer", "to": "seller42", "both": True, "tier": "ucp", "thread": None, "act": "UCP discovery", "short": "compare profiles",
  "title": "The two agents find what they have in common",
  "plain": "Each agent publishes a UCP profile: a file that lists what it can do. The two agents compare the files and use only what both declare. Here both declare our extension, so they can talk about the price. If it were missing from either profile, the buyer would simply buy at the displayed price.",
  "facts": shared_facts(shared(SELLER, BUYER)), "held": [], "insight": None, "badges": ["before the conversation"],
  "panels": [ucp_panel(SELLER, "Seller's profile (JSON)"), ucp_panel(BUYER, "Buyer's profile (JSON)")], "visibleTo": BS, "hiddenReasons": {}, "prices": []}]
for key in sorted(Dm):
    a = dict(ann_d[key]); tier = a.pop("tier")
    hid = {}
    steps_d.append(build_step(Dm[key], a, tier, hid, lambda m, l: "thread", None))

# ---------------- free speech scenario (v0.8) ----------------
FD = EX / "free-speech"
Fm = {Path(p).stem: load(p) for p in sorted(glob.glob(str(FD / "*.json")))}
ann_f = {
 "01-request": dict(title="A request, with words", tier="direct", plain="Every act travels with its structure and a text, as a person would add words to a proposal. Here the structure carries the item and the deadline; the text says it is a gift.", held=["The gift is only in the text: the structure does not declare it."], visibleTo=BS),
 "02-offer": dict(title="An offer that explains itself", tier="direct", plain="The seller reads the text, notices a gift, and says so in its own: two batteries included. The price and the date stay in the structure, which alone binds.", visibleTo=BS),
 "03-counter-buyer": dict(title="A price seen elsewhere, said in words", tier="direct", plain="The buyer mentions €165 elsewhere in the text only. The seller may believe it or not; the structure holds just the €175 counter-offer.", held=["The competitor price is not a field: nothing structured says it."], visibleTo=BS),
 "04-counter-seller": dict(title="The seller answers with a counter-offer", tier="direct", plain="The seller moves to a new price and explains why in the text.", visibleTo=BS),
 "05-say-buyer": dict(title="Pure speech: say", tier="direct", plain="The buyer has an impression, not a proposal. It sends `say`: text only, no category, no effect on the thread state. The buyer agent does not classify its own speech; the seller interprets it.", insight=None, visibleTo=BS),
 "06-counter-seller": dict(title="The seller replies to the impression", tier="direct", plain="Having read the `say`, the seller makes a last move.", visibleTo=BS),
}
steps_f = []
for key in sorted(Fm):
    a = dict(ann_f[key]); tier = a.pop("tier")
    steps_f.append(build_step(Fm[key], a, tier, {}, lambda m, l: "thread", None))

# ---------------- gateway scenario (v0.9) ----------------
GD = EX / "gateway-attested"
Gm = {Path(p).stem: load(p) for p in sorted(glob.glob(str(GD / "*.json")))}
BG = ["gateway", "seller42"]
ann_g = {
 "01-request": dict(title="A person behind a chat gateway", tier="direct", plain="The buyer talks through a chat assistant that cannot sign for them. The gateway sends the request and adds an attestation: it says which channel the act came through and that the person is not authenticated. It is traceability, not the buyer's signature.", held=["An attestation never proves the buyer's will."], visibleTo=BG),
 "02-offer": dict(title="The seller states what it will need", tier="direct", plain="The firm offer is signed by the seller and says `accept_signature: attested`: a signature or a gateway attestation will do.", visibleTo=BG),
 "03-counter-buyer": dict(title="An indicative counter-offer", tier="direct", plain="Without a signature the buyer cannot make a firm counter-offer. It makes an indicative one; the seller answers with a firm offer of its own.", visibleTo=BG),
 "04-offer-seller-last": dict(title="A last offer, no signature needed to accept", tier="direct", plain="The seller says in its text that €182 is its last price (free speech, no structured field) and that the accept may be unsigned (`accept_signature: none`): the only commitment is a single-use code, which binds the seller alone.", visibleTo=BG),
 "05-accept": dict(title="Accepted, without the buyer's signature", tier="direct", plain="The accept carries only the gateway's attestation, which the offer allows. Against a default offer (`accept_signature: agent`) it would be refused with `invalid_signature`.", visibleTo=BG),
 "06-commit": dict(title="The seller commits with a code", tier="direct", plain="The seller signs its commitment: a single-use code, valid two hours. The buyer pays later, in the shop's checkout.", visibleTo=BG),
}
steps_g = []
for key in sorted(Gm):
    a = dict(ann_g[key]); tier = a.pop("tier")
    steps_g.append(build_step(Gm[key], a, tier, {}, lambda m, l: "thread", None))

# ---------------- menu scenario (v0.10) ----------------
MD = EX / "direct-seller-menu"
Mn = {Path(p).stem: load(p) for p in sorted(glob.glob(str(MD / "*.json")))}
BW = ["widget", "seller7"]
ann_n = {
 "01-request": dict(title="A shopper on a shop widget", tier="direct", plain="A student writes in the chat window of a shop. The window turns their words into a request for the shop's agent. How a shopper who signs nothing is handled is the subject of the appendix.", held=["The shopper's budget is never put in a field: they only said €599 is a lot."], visibleTo=BW),
 "02-offer": dict(title="A single opening offer", tier="direct", plain="The seller opens with one firm offer: €579 instead of €599. No menu yet: there is no reference to compose around.", visibleTo=BW),
 "03-counter-buyer": dict(title="The shopper asks for €520", tier="direct", plain="The shopper names a price. This counter-offer is indicative: it opens a discussion and binds nobody.", visibleTo=BW),
 "04-counter-seller-menu": dict(title="Two ways to meet: a menu", tier="direct", plain="Instead of choosing for the shopper, the seller offers two firm options of the same value to it: €549, or €559 with free delivery. There is no hidden default: every alternative is an option, and the difference (free delivery) is a term of option b, not just words.", held=["The seller's cost of each option is never shown; a receiver must not infer it from the gap."], visibleTo=BW),
 "05-say-buyer": dict(title="The shopper thinks aloud", tier="direct", plain="Delivery would cost more than €10, so option b is better for them. A `say`: no effect on the thread.", visibleTo=BW),
 "06-accept-option": dict(title="Accepting one option", tier="direct", plain="The accept names the offer and the option (o3 / b). Option a lapses at once.", visibleTo=BW),
 "07-commit": dict(title="The commit names the option", tier="direct", plain="The seller commits with a single-use code, naming option b, at its total: €559. The free delivery of option b binds the seller like the price: a second code (additional_codes) delivers it, applied together with the first.", visibleTo=BW),
}
steps_n = []
for key in sorted(Mn):
    a = dict(ann_n[key], skip=("attested by gateway", "Accept needs", "Attestation", "Buyer signature")); tier = a.pop("tier")
    steps_n.append(build_step(Mn[key], a, tier, {}, lambda m, l: "thread", None))

# ---------------- sponsored offer scenario: UCP catalog, sponsorship, proof (v0.13, v0.14) ----------------
SD = EX / "sponsored-offer"
Sp = {Path(p).stem: load(p) for p in sorted(glob.glob(str(SD / "*.json")))}
BK = ["buyer", "marketplace"]
ann_s = {
 "01-request": dict(title="The buyer starts from the catalog", tier="direct", plain="The buyer's agent picks the first variant and sends a request to the agent named in the catalog, with the opaque item reference unchanged. The text explains the situation.", held=["The buyer's maximum budget: the text only says the price is a little high."], visibleTo=BK),
 "02-offer": dict(title="A sponsored offer, and it says so", tier="direct", plain="The marketplace offers €579.00 instead of €599.00. The offer declares that the brand paid for it to be improved: `sponsored`, the sponsor's name and the label to show the buyer.", held=["The amount the sponsor paid: it is never part of the protocol."], visibleTo=BK),
 "03-counter-buyer": dict(title="The buyer counters", tier="direct", plain="Sponsorship changes nothing in the negotiation: the buyer counters at €560.00, as with any offer.", visibleTo=BK),
 "04-counter-seller": dict(title="The marketplace moves once more", tier="direct", plain="€569.00. The new offer is sponsored too, so it carries the same declaration again.", visibleTo=BK),
 "05-accept": dict(title="The buyer accepts", tier="direct", plain="The buyer's agent accepts offer o3, with a signature. It should tell its principal that the offer it recommends is sponsored.", visibleTo=BK),
 "06-commit": dict(title="A commitment with proof", tier="direct", plain="The marketplace commits with a single-use code at €569.00 and adds a proof: a signed token that states the agreed terms, sponsorship included. A shop or an auditor can check it without seeing the conversation.", visibleTo=BK),
}
steps_s = [{"id": "catalog-search-response", "from": "marketplace", "to": "buyer", "tier": "ucp", "thread": None, "act": "UCP catalog", "short": "catalog · 3 variants",
  "title": "The catalog says what can be negotiated", "plain": "A UCP catalog search returns three variants of the same laptop. The catalog extension marks the first as sponsored and negotiable, the second as negotiable, the third as neither. A UCP disclosure message tells the buyer about the sponsorship. The displayed prices do not change.",
  "facts": [("Variant 1", "€599.00 · negotiable · sponsored"), ("Variant 2", "€609.00 · negotiable"), ("Variant 3", "€589.00 · not negotiable"), ("Disclosure", "“Sponsored”, shown next to variant 1")],
  "held": ["The amount paid for the sponsorship, and any auction behind it."], "insight": None, "badges": ["UCP · catalog extension"], "panels": [ucp_panel(load(EX / "catalog" / "01-search-response.json"))], "visibleTo": BK, "hiddenReasons": {}, "prices": []}]
for key in sorted(Sp):
    a = dict(ann_s[key]); tier = a.pop("tier")
    steps_s.append(build_step(Sp[key], a, tier, {}, lambda m, l: "thread", None))

# ---------------- catalog to checkout scenario ----------------
CD = EX / "catalog-to-checkout"
Cc = {Path(p).stem: load(p) for p in sorted(glob.glob(str(CD / "*.json")))}
Cu = {Path(p).stem: load(p) for p in sorted(glob.glob(str(CD / "ucp" / "*.json")))}
BP = ["buyer", "shop"]
ann_c = {
 "01-request": dict(title="The buyer starts from the catalog", tier="direct", plain="The buyer's agent writes to the agent named in the catalog. It copies the item reference from the catalog as it is, so the shop knows exactly which product is meant.", held=["The shopper's maximum budget: the text only says €240 is more than planned."], visibleTo=BP),
 "02-offer": dict(title="The shop makes an offer", tier="direct", plain="€228.00 instead of €240.00, delivery included. The offer also says how an agreement would be delivered: a discount code.", visibleTo=BP),
 "03-counter-buyer": dict(title="The buyer counters", tier="direct", plain="The buyer's agent proposes €210.00 and says why.", visibleTo=BP),
 "04-counter-seller": dict(title="The shop moves once more", tier="direct", plain="€219.00, delivery included. This offer replaces the first one.", visibleTo=BP),
 "05-accept": dict(title="The buyer accepts", tier="direct", plain="The buyer's agent accepts offer o3, with a signature.", visibleTo=BP),
 "06-commit": dict(title="The agreement becomes a code", tier="direct", plain="The shop commits to €219.00 with a code that works once and expires after two hours. The price in the catalog is still €240.00.", visibleTo=BP),
}
ucp_c = {
 "00-catalog-search-response": dict(title="The catalog says the price can be discussed", short="catalog · negotiable", act="UCP catalog", badge="UCP · catalog extension", plain="A UCP catalog search returns a tent at €240.00. One addition to the ordinary answer says that this product is negotiable, which agent to write to, and which reference to quote.", facts=[("Price", "€240.00"), ("Negotiable", "yes"), ("Write to", "the shop's agent"), ("Reference", "ref-tent-41c8")]),
 "07-checkout-create-request": dict(title="The code goes into the checkout", short="create checkout", act="UCP checkout", badge="UCP · outside this language", plain="The buyer's agent opens an ordinary UCP checkout for the tent and adds the code, in the field UCP already has for discount codes. The checkout contains nothing of ours: only a discount code.", facts=[("Line item", "1 × tent-2p"), ("Discount code", "TENT-4H7P")]),
 "08-checkout-ready": dict(title="The checkout shows the agreed price", short="checkout ready", act="UCP checkout", badge="UCP · outside this language", plain="The shop applies the code. The tent is still listed at €240.00, the code takes €21.00 off, and the total is the €219.00 agreed in the conversation.", facts=[("Status", "ready_for_complete"), ("Subtotal", "€240.00"), ("Discount", "−€21.00"), ("Delivery", "€0.00"), ("Total", "€219.00")]),
 "09-checkout-completed": dict(title="The purchase is completed", short="checkout completed", act="UCP checkout", badge="UCP · outside this language", plain="The buyer pays €219.00 and UCP creates the order. The negotiation ended in a normal purchase.", facts=[("Status", "completed"), ("Total", "€219.00")]),
}
steps_c = []
for key in sorted({**Cc, **Cu}):
    if key in Cc:
        a = dict(ann_c[key]); tier = a.pop("tier")
        steps_c.append(build_step(Cc[key], a, tier, {}, lambda m, l: "thread", None))
    else:
        a = ucp_c[key]; frm, to = ("buyer", "shop") if key.endswith("request") else ("shop", "buyer")
        steps_c.append({"id": key, "from": frm, "to": to, "tier": "ucp", "thread": None, "act": a["act"], "short": a["short"], "title": a["title"], "plain": a["plain"],
                        "facts": a["facts"], "held": [], "insight": None, "badges": [a["badge"]], "panels": [ucp_panel(Cu[key])], "visibleTo": BP, "hiddenReasons": {}, "prices": []})

# ---------------- one thread per seller scenario ----------------
TD = EX / "marketplace-seller-threads"
Tm = {Path(p).stem: load(p) for p in sorted(glob.glob(str(TD / "*.json")))}
ann_t = {
 "01-request": dict(title="The buyer asks the marketplace", tier="direct", plain="The buyer's agent asks the marketplace for a drill, in the session's own thread (s1).", visibleTo=BM),
 "02-offer-seller-thread-a": dict(title="A thread opens for seller A", tier="seller", plain="The marketplace opens a thread for the first seller that answered and relays its price: €185.00. The seller's name is masked.", held=["Who seller A is."], visibleTo=BM),
 "03-offer-seller-thread-b": dict(title="Another thread opens for seller B", tier="seller", plain="The second seller answers €189.00, in a thread of its own. Neither seller sees the other's thread.", held=["Who seller B is."], visibleTo=BM),
 "04-synthesis": dict(title="A summary to compare", tier="direct", plain="Back in the session's thread, the marketplace lists both current prices side by side. The summary only informs: nothing in it can be accepted. Talking and accepting happen in each seller's thread.", visibleTo=BM),
 "05-counter-buyer": dict(title="The buyer counters seller A only", tier="seller", plain="The buyer's agent proposes €170.00 in seller A's thread. The marketplace relays it to that seller alone.", held=["Seller B never learns that this counter-offer exists."], visibleTo=BM),
 "06-counter-marketplace": dict(title="Seller A comes down", tier="seller", plain="The answer arrives in the same thread: €175.00, now a firm offer.", visibleTo=BM),
 "07-synthesis-updated": dict(title="The summary follows", tier="direct", plain="A new summary replaces the first: €175.00, firm, for seller A; €189.00, not firm, for seller B.", visibleTo=BM),
 "08-accept": dict(title="The buyer accepts in seller A's thread", tier="seller", plain="The acceptance names the offer of seller A's thread.", visibleTo=BM),
 "09-commit": dict(title="The marketplace commits", tier="seller", plain="The marketplace delivers the agreement as a single-use code, at €175.00.", visibleTo=BM),
 "10-close-other-thread": dict(title="Seller B's thread is closed", tier="seller", plain="The other thread ends, with the reason “not awarded”.", visibleTo=BM),
 "11-close-session": dict(title="The request is closed", tier="direct", plain="The session's own thread ends too: an agreement was reached.", visibleTo=BM),
}
steps_t = []
for key in sorted(Tm):
    a = dict(ann_t[key], skip=("Accept needs", "Buyer signature")); tier = a.pop("tier")
    steps_t.append(build_step(Tm[key], a, tier, {}, lambda m, l: m["thread_id"], None))

# What to remember, under the replay
P_SPEECH = [["Ask before pricing", "Agents ask and answer to understand the need. A question never blocks the exchange and costs nothing."],
            ["Only an offer sets a price", "Words explain, hesitate and insist. A price or a condition counts only when it is in the structured part of an offer."],
            ["What binds is signed", "Firm offers and commitments carry their author's signature. The purchase itself then happens in the ordinary checkout."]]
P_WALLS = [["Understanding before pricing", "Before and between offers, parties ask and answer to understand the intent. Each answer carries who may see it. A seller's question reaches the buyer only through the marketplace."],
           ["Walls by construction", "Every field carries a visibility. Each party receives only its own threads: the buyer's mandate, the other sellers' offers and the commission the marketplace charges sellers stay where they belong."],
           ["What binds is signed", "Firm offers and commitments carry a signature. The commitment leads into the standard UCP checkout, which this language does not replace."]]
P_CHAT = [P_SPEECH[0], P_SPEECH[1],
          ["The offer says what accepting needs", "The buyer agent's signature, an attestation from the gateway, or nothing when the commitment binds only the seller."]]

# In the order of the chapters. `number` and `name` give the title of the chapter, or of a variation of it.
DATA = {"scenarios": [
 {"id": "one-shop", "number": "1", "name": "One shop, one conversation", "chapter": "1-one-shop.md", "points": P_SPEECH,
  "lead": "Two agents, one for the shopper and one for the shop, ask, answer, explain and make offers in one thread. Only an offer sets a price or a condition.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ seller"}, {"color": "ucp", "text": "UCP profiles"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ seller", "color": "buyer"}],
  "steps": steps_d},
 {"id": "one-shop-free-speech", "number": "1, variation", "name": "Free speech", "chapter": "1-one-shop.md", "points": P_SPEECH,
  "lead": "Text is a first-class channel: every act carries words next to its structure, and `say` carries words alone. What matters to the price stays in the structure; the rest the receiver reads.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ seller", "color": "buyer"}],
  "steps": steps_f},
 {"id": "several-offers", "number": "2", "name": "Several offers to choose from", "chapter": "2-several-offers.md", "points": P_SPEECH,
  "lead": "The shop does not choose for the shopper: it offers two alternatives at once, and the shopper picks one.",
  "defaultViewer": "widget",
  "actors": [{"id": "widget", "name": "Shop chat", "role": "writes for the shopper"}, {"id": "seller7", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Shop chat ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Shop chat ⇄ seller", "color": "buyer"}],
  "steps": steps_n},
 {"id": "catalog-to-checkout", "number": "3", "name": "From the catalog to the checkout", "chapter": "3-catalog-to-checkout.md", "points": P_SPEECH,
  "lead": "The catalog says a price can be discussed, the agreement becomes a code that works once, and the shop's ordinary checkout applies it.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "shop", "name": "Shop", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ shop"}, {"color": "ucp", "text": "UCP catalog and checkout"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ shop", "color": "buyer"}],
  "steps": steps_c},
 {"id": "marketplace", "number": "4", "name": "A marketplace with several sellers", "chapter": "4-marketplace.md", "points": P_WALLS,
  "lead": "A buyer's agent, a marketplace that sells under its own name, and two suppliers. The buyer sees one counterpart; the suppliers negotiate behind the scenes. Pick a viewer to see what each party receives.",
  "defaultViewer": "marketplace",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "marketplace", "name": "Marketplace", "role": "merchant of record"}, {"id": "seller42", "name": "Seller 42", "role": "supplier"}, {"id": "seller17", "name": "Seller 17", "role": "supplier"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ marketplace"}, {"color": "seller", "text": "Marketplace ⇄ suppliers"}, {"color": "ucp", "text": "UCP checkout"}],
  "priceRows": [{"id": "buyerTier", "text": "Buyer ⇄ marketplace", "color": "buyer"}, {"id": "sellerTier", "text": "Marketplace ⇄ suppliers", "color": "seller"}],
  "steps": steps_m},
 {"id": "marketplace-seller-threads", "number": "4, variation", "name": "One thread per seller", "chapter": "4-marketplace.md", "points": P_WALLS,
  "lead": "The same marketplace, organised differently: the buyer talks with each seller in a separate thread, relayed by the marketplace, and reads a summary to compare.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "marketplace", "name": "Marketplace", "role": "relays each seller"}],
  "legend": [{"color": "seller", "text": "A seller's thread, relayed"}, {"color": "buyer", "text": "The session's thread: request and summary"}],
  "priceRows": [{"id": "t-a", "text": "Seller A's thread", "color": "seller"}, {"id": "t-b", "text": "Seller B's thread", "color": "seller"}, {"id": "s1", "text": "Summary", "color": "buyer"}],
  "steps": steps_t},
 {"id": "sponsored-offers", "number": "5", "name": "Sponsored offers", "chapter": "5-sponsored-offers.md", "points": P_SPEECH,
  "lead": "An offer says when someone else paid to improve it, from the catalog to the agreement, and the agreement carries a proof anyone can check.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "marketplace", "name": "Marketplace", "role": "seller"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ marketplace"}, {"color": "ucp", "text": "UCP catalog"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ marketplace", "color": "buyer"}],
  "steps": steps_s},
 {"id": "behind-a-chat", "number": "Appendix", "name": "Behind a chat", "chapter": "appendix-behind-a-chat.md", "points": P_CHAT,
  "lead": "A person talks through a chat assistant that cannot sign. The offer says what it requires to accept; a gateway attests where the act came from. Nothing here replaces the seller's own signatures.",
  "defaultViewer": "gateway",
  "actors": [{"id": "gateway", "name": "Chat gateway", "role": "carries the buyer"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Gateway ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Gateway ⇄ seller", "color": "buyer"}],
  "steps": steps_g},
]}
tpl = (ROOT / "demo" / "template.html").read_text()
version = re.search(r"specification (v[\d.]+)", (ROOT / "spec" / "intent.md").read_text().splitlines()[0]).group(1)
out = tpl.replace("/*VERSION*/", version).replace("/*DATA*/", json.dumps(DATA, ensure_ascii=False))
(ROOT / "demo" / "replay.html").write_text(out)
print("steps:", ", ".join("%s %d" % (sc["id"], len(sc["steps"])) for sc in DATA["scenarios"]), "bytes:", len(out))
