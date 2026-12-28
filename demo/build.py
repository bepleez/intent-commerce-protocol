"""Builds demo/replay.html: an interactive replay of the examples.

The specification version shown on the page is read from the title of spec/intent.md.

Usage: python demo/build.py
Reads examples/ and demo/template.html, writes demo/replay.html. No dependency.
The page contains only the invented example data of this repository.
"""
import json, glob, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "examples"
HOST = {"buyer.example": "buyer", "marketplace.example": "marketplace", "seller-42.example": "seller42", "seller-17.example": "seller17", "chat-gateway.example": "gateway", "widget-gateway.example": "widget", "seller-7.example": "seller7"}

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
    elif act == "close": short = "close · not awarded"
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
    return {
        "id": m["message_id"], "from": actor(m["from"]), "to": actor(m["to"]), "tier": tier, "thread": m["thread_id"], "act": act,
        "short": short, "title": ann["title"], "plain": ann["plain"], "facts": facts, "held": ann.get("held", []),
        "insight": ann.get("insight"), "badges": badges, "message": m,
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
 "16-checkout-update-request": dict(title="The buyer's platform applies the offer", plain="Through UCP, the buyer's platform updates the marketplace's checkout and says which accepted offer to apply (m2). This step is specified by UCP and the checkout extension, not by the message language.", facts=[("Applies offer", "m2"), ("Line item", "1 × marketplace catalogue item")], short="update checkout"),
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
                "facts": a["facts"], "held": [], "insight": None, "badges": ["UCP · outside this language"], "message": raw,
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
   held=["The reason behind it (a weekend project) stays in the text; no mandate field is revealed."],
   visibleTo=BS),
 "01-request": dict(title="The buyer asks the seller", tier="direct",
   plain="The buyer's agent asks the seller's agent directly. There is no marketplace: one session, one thread. The open mandate names the seller as the merchant, so the seller can verify it.",
   held=["The buyer's maximum budget is never put in a message."], visibleTo=BS),
 "02-offer": dict(title="The seller makes a firm offer", tier="direct", plain="The seller answers with a firm, signed offer: €190.00, delivery before November 3, valid for a few hours.", visibleTo=BS),
 "03-counter-buyer": dict(title="The buyer counters", tier="direct", plain="The buyer counters at €175.00 with free delivery, saying it saw a lower price elsewhere. The counter is firm and signed. This act belongs to the negotiation extension: both agents must support it.", held=["Any proof of the other price. A claim like this can be attested or left unverifiable; the seller weighs it accordingly."], visibleTo=BS),
 "04-counter-seller": dict(title="The seller counters back", tier="direct", plain="The seller counters at €182.00 with free delivery before November 3. The new offer replaces its first one and answers the buyer's counter.", visibleTo=BS),
 "05-accept": dict(title="The buyer accepts", tier="direct", plain="The buyer accepts offer o3, with a signature. The acceptance must come from the party that did not write the accepted offer.", held=["Before accepting, the buyer's agent checks the offer against the human's open mandate."], visibleTo=BS),
 "06-commit": dict(title="The seller commits", tier="direct", plain="The seller commits to €182.00 through a standard UCP checkout session, with the same total as the accepted offer. The payment then happens in the UCP checkout.", visibleTo=BS),
}
steps_d = []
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
 "03-counter-buyer": dict(title="A price seen elsewhere, said in words", tier="direct", plain="The buyer mentions €165 elsewhere in the text only. The seller may read it as an unverifiable claim; the structure holds just the €175 counter-offer.", held=["The competitor price is not a field: nothing structured says it."], visibleTo=BS),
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
 "01-request": dict(title="A shopper on a shop widget", tier="direct", plain="A person chats in the shop's negotiation widget. The widget gateway turns their words into a request and attests the channel (`widget`, person not authenticated).", held=["The shopper's budget is never put in a field: they only said €599 is a lot."], visibleTo=BW),
 "02-offer": dict(title="A single opening offer", tier="direct", plain="The seller opens with one firm offer: €579 instead of €599. No menu yet: there is no reference to compose around.", visibleTo=BW),
 "03-counter-buyer": dict(title="The shopper asks for €520", tier="direct", plain="The shopper cannot sign, so the counter-offer is indicative.", visibleTo=BW),
 "04-counter-seller-menu": dict(title="Two ways to meet: a menu", tier="direct", plain="Instead of choosing for the shopper, the seller offers two firm options of the same value to it: €549, or €559 with free delivery. There is no hidden default: every alternative is an option, and the difference (free delivery) is a term of option b, not just words.", held=["The seller's cost of each option is never shown; a receiver must not infer it from the gap."], visibleTo=BW),
 "05-say-buyer": dict(title="The shopper thinks aloud", tier="direct", plain="Delivery would cost more than €10, so option b is better for them. A `say`: no effect on the thread.", visibleTo=BW),
 "06-accept-option": dict(title="Accepting one option", tier="direct", plain="The accept names the offer and the option (o3 / b). Option a lapses at once. The gateway's attestation is enough, because the offer asked for `attested`.", visibleTo=BW),
 "07-commit": dict(title="The commit names the option", tier="direct", plain="The seller commits with a single-use code, naming option b, at its total: €559. The free delivery of option b binds the seller like the price: a second code (additional_codes) delivers it, applied together with the first.", visibleTo=BW),
}
steps_n = []
for key in sorted(Mn):
    a = dict(ann_n[key]); tier = a.pop("tier")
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
  "held": ["The amount paid for the sponsorship, and any auction behind it."], "insight": None, "badges": ["UCP · catalog extension"], "message": load(EX / "catalog" / "01-search-response.json"), "visibleTo": BK, "hiddenReasons": {}, "prices": []}]
for key in sorted(Sp):
    a = dict(ann_s[key]); tier = a.pop("tier")
    steps_s.append(build_step(Sp[key], a, tier, {}, lambda m, l: "thread", None))

DATA = {"scenarios": [
 {"name": "Marketplace sells", "lead": "A buyer's agent, a marketplace that is the merchant of record, and two suppliers. The buyer sees one counterpart; the sellers negotiate behind the scenes. Pick a viewer to see what each party receives.",
  "defaultViewer": "marketplace",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "marketplace", "name": "Marketplace", "role": "merchant of record"}, {"id": "seller42", "name": "Seller 42", "role": "supplier"}, {"id": "seller17", "name": "Seller 17", "role": "supplier"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ marketplace"}, {"color": "seller", "text": "Marketplace ⇄ suppliers"}, {"color": "ucp", "text": "UCP checkout"}],
  "priceRows": [{"id": "buyerTier", "text": "Buyer ⇄ marketplace", "color": "buyer"}, {"id": "sellerTier", "text": "Marketplace ⇄ suppliers", "color": "seller"}],
  "steps": steps_m},
 {"name": "Direct to seller", "lead": "The simplest case: a buyer's agent and one seller's agent, no marketplace, with a negotiation in the middle. Every message is visible to both parties.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ seller", "color": "buyer"}],
  "steps": steps_d},
 {"name": "Free speech", "lead": "Text is a first-class channel: every act carries words next to its structure, and `say` carries words alone. What matters to the price stays in the structure; the rest the receiver reads.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ seller", "color": "buyer"}],
  "steps": steps_f},
 {"name": "Behind a gateway", "lead": "A person talks through a chat assistant that cannot sign. The offer says what it requires to accept; a gateway attests where the act came from. Nothing here replaces the seller's own signatures.",
  "defaultViewer": "gateway",
  "actors": [{"id": "gateway", "name": "Chat gateway", "role": "carries the buyer"}, {"id": "seller42", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Gateway ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Gateway ⇄ seller", "color": "buyer"}],
  "steps": steps_g},
 {"name": "A menu from one seller", "lead": "The seller does not choose for the shopper: it offers several alternatives of the same value to it, and the shopper picks one. The commit names the chosen option.",
  "defaultViewer": "widget",
  "actors": [{"id": "widget", "name": "Widget gateway", "role": "carries the shopper"}, {"id": "seller7", "name": "Seller", "role": "merchant"}],
  "legend": [{"color": "buyer", "text": "Widget ⇄ seller"}],
  "priceRows": [{"id": "thread", "text": "Widget ⇄ seller", "color": "buyer"}],
  "steps": steps_n},
 {"name": "A sponsored offer", "lead": "From the catalog to a provable agreement: the catalog says which variants are sponsored and negotiable, the offer declares who paid to improve it, and the commitment carries a proof anyone can check.",
  "defaultViewer": "buyer",
  "actors": [{"id": "buyer", "name": "Buyer agent", "role": "for the shopper"}, {"id": "marketplace", "name": "Marketplace", "role": "seller"}],
  "legend": [{"color": "buyer", "text": "Buyer ⇄ marketplace"}, {"color": "ucp", "text": "UCP catalog"}],
  "priceRows": [{"id": "thread", "text": "Buyer ⇄ marketplace", "color": "buyer"}],
  "steps": steps_s},
]}
tpl = (ROOT / "demo" / "template.html").read_text()
version = re.search(r"specification (v[\d.]+)", (ROOT / "spec" / "intent.md").read_text().splitlines()[0]).group(1)
out = tpl.replace("/*VERSION*/", version).replace("/*DATA*/", json.dumps(DATA, ensure_ascii=False))
(ROOT / "demo" / "replay.html").write_text(out)
print("steps:", len(steps_m), len(steps_d), len(steps_f), len(steps_g), len(steps_n), len(steps_s), "bytes:", len(out))
