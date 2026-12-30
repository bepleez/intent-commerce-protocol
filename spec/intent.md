# Intent Commerce Protocol — specification v0.14.3 (draft)

Status: working draft (v0.14.3). Message `version`: `2026-10-25`.

Provisional capability name: `com.bepleez.shopping.intent` (see § 14, question 1). Normative words: **MUST**, **MUST NOT**, **SHOULD**, **MAY** (as in RFC 2119). Field names and codes are in English, for interoperability.

## Version history

- **v0.14.3.** Two rules of the offer lifecycle stated (§ 5.3), as they already apply: accepting an offer ends the other open offers of the thread, and an offer that expires does not close the thread nor revive when a counter-offer is rejected. Examples in `examples/offer-lapse/`. No field, schema or message changes.
- **v0.14.2.** Correction of the A2A mapping (§ 3.1): the A2A server creates the `taskId`, as A2A 1.0 requires. The first message a client sends in a thread carries no `taskId`; the two agents then associate the task with the `thread_id`. Before, the text could be read as `taskId` = `thread_id`, which a conforming A2A server refuses. No field, schema or message changes.
- **v0.14.1.** Correction of the catalog extension (§ 8.2.1): its parents are the UCP capabilities `dev.ucp.shopping.catalog.search` and `dev.ucp.shopping.catalog.lookup` (v0.14 named `dev.ucp.shopping.catalog`, which UCP does not define). The schema gains one definition per parent, as UCP extensions do. No field changes.
- **v0.14.** Catalog extension `com.bepleez.shopping.intent.catalog` (§ 8.2.1), extending `dev.ucp.shopping.catalog`: a catalog variant says whether it is sponsored and whether the business will negotiate it, and how to start (`negotiation`: `transports`, `agent`, `item_ref`, `expires_at`). A sponsored variant is disclosed by a UCP message with `presentation: disclosure`. Additive: nothing in the UCP catalog or in the other capabilities changes.
- **v0.13.** Sponsored offers and proof of agreement, both optional additions (§ 6.3.1, 6.6.1). An `offer`, or an option of a menu, MAY declare `sponsored`, `sponsor` and `label`, so that a buyer is told when someone other than the seller paid for an offer to be presented or improved. A `commit` MAY carry a `proof`: a signed token that states the agreed terms and that a third party verifies with public keys. The message `version` is unchanged.
- **v0.12.** `option.source` and `source.seller_ref` become optional (§ 5.6): a marketplace MAY present its options without any seller reference, an option being identified by its `option_id` (the seller thread's `thread_id` in the comparison summary). `seller_ref` stays available as a hint to group options of the same seller. A `source`, when present, carries at least one of `seller_ref` or `seller`.
- **v0.11.** Removed `question.topic` (a `question` has no structured body; its `text` is the question and MUST be present). Removed `declared` (and `buyer_declared` / `ontology_version` in `solicit`): a party no longer sends labels about its own intent; what a receiver infers from a `text` stays in its own log (§ 7.3). Removed `last_offer`: a party MAY say in `text` that an offer is its last, which has no structured meaning (§ 3.2). `reason` is optional on `reject`, `decline_to_offer` and `close`; when present it MUST come from a small closed public registry (§ 7.2) and MUST NOT disclose the sender's private motive. Breaking relative to v0.10 (draft, unpublished): the message `version` is unchanged.
- **v0.10.** Menus from one seller (§ 5.9): any author MAY present an offer as a menu of complete alternatives (no hidden default; an `accept` names one option; at most 3 options SHOULD be offered in the direct flow). A new offer from the same author replaces the whole menu; `withdraw` and `reject` concern the whole menu; accepting one option makes the others lapse; options cannot be combined. The commitment gains `option_id` (required when the accepted offer is a menu) and `additional_codes` on a `discount_code` commitment (§ 6.6).
- **v0.9.** Signature levels and gateway attestation (§ 3.3): the offer states what its `accept` requires (`accept_signature` = `agent`, `attested` or `none`); `attestation` in the envelope is signed by a gateway, never by the buyer. `last_offer` added (removed in v0.11).
- **v0.8.** Text becomes a first-class channel (§ 3.2) and the act `say` (free speech, no category, no effect on state) is added.
- **v0.7.** Optional `follows` on `request` (a new session continuing a closed one, § 5.2); `close.reason` gains `round_limit` and `no_agreement` (§ 7.2).
- **v0.6.** The capability is renamed `com.bepleez.shopping.intent`; negotiation becomes the extension `com.bepleez.shopping.intent.negotiation` (act `counter`); extensions are `.negotiation`, `.rfq`, `.ap2`, `.checkout`. The `negotiation` object of the UCP checkout becomes `intent`, with error codes `intent_offer_unknown`, `intent_offer_expired`, `intent_offer_not_committed`, `intent_offer_mismatch`.
- **v0.5.** Marketplace in the legal-seller case: `merchant_of_record` selects `marketplace` mode (the marketplace sells and collects payment; two tiers; several sellers' proposals in one offer with options, each with its `source`) or `seller` mode (§ 5.4, 5.6, 6.3, 6.5).
- **v0.4.** Passing the buyer's need to the sellers of a marketplace: visibilities `marketplace` and `counterparty` (§ 6.5); `solicit` carries the buyer's constraints and open Checkout Mandate with `request_ref`; the marketplace MUST NOT alter what it relays and marks its additions `origin: marketplace`; relayed personal data requires a consent naming each seller (§ 4, 5.5, 6.8, 9).
- **v0.3.** AP2 v0.2 names (Checkout Mandate, Payment Mandate; `ap2_checkout` commitment mode); A2A 1.0 task states; amounts as integers in minor units (§ 6.1); UCP profile and authority rule (§ 8.1); signatures and replay aligned with UCP and AP2; `total` in the commitment, `line_index` in `accept`, `commitment_ref` = `message_id` of the `commit`.

---

## 0. Purpose and design principles

The language lets agents from different vendors (buyer, seller, marketplace) answer a buyer's intent: negotiate an offer, propose an alternative, reach a verifiable commitment, or conclude that no deal should be made.

### 0.1 Scope: answering an intent, of which negotiation is one mode

The Intent Commerce Protocol covers how a buyer's **intent** is answered by sellers and marketplaces. Negotiation of price and terms over a known offer is one way to answer it, the first and most developed in this version; it is the extension `com.bepleez.shopping.intent.negotiation`. Answering an intent is wider than reaching a deal at a negotiated price: the best answer to an intent can be a different product, a service, a quote, a postponement or no transaction at all.

| Way to answer an intent | In this version |
|---|---|
| A firm offer on the requested item, accepted as is (`offer`, `accept`, `commit`) | Specified (core `intent`) |
| Price and terms negotiated over an offer (`counter`) | Specified (extension `.negotiation`) |
| Several competing proposals (marketplace) | Specified (extension `.rfq`, § 5.4 to 5.6) |
| A different product or another seller | Partly: `redirect` proposes alternatives and closes the thread (question 13) |
| Postponing or declining | Specified (`defer`, `decline_to_offer`) |
| A service (installation, extended warranty, subscription) | Not specified: an `Item` identifies products (`ucp_item_id`, `gtin`, `sku`); a service can only be carried as a `term` or in free text (question 15) |
| A professional quote | Planned: `pro_quote` profile (§ 8.3) |

The shared parts (envelope, `request`, `revise`, `offer`, `accept`, `commit`, closing acts, mandates, visibility) serve every way to answer. The negotiation-specific parts are `counter` and the rules of speech around concessions (§ 5.2, 5.3). `best_and_final` belongs to the marketplace extension `.rfq`, which relies on `.negotiation`.

Principles:

1. **Do not reinvent.** It builds on UCP (agentic commerce), A2A (transport between agents), AP2 (mandates and payment) and schema.org (product description). The language only adds what is missing: answering an intent and, as an extension, negotiation.
2. **Independent layers**: envelope, acts, state machine, objects, vocabularies, profiles. Each evolves without breaking the others.
3. **A minimal core, profiles.** Every conforming agent understands the core; the needs of a vertical go through a profile.
4. **Structure and text.** Every message carries a structured part (authoritative for everything that binds) and a natural-language text, as a person would add words to a proposal (§ 3.2). Without the text, the exchange is a message API; without the structure, it cannot be verified.
5. **Walls by construction.** Every mandate field has a visibility; what is private never leaves the agent.
6. **What binds is signed.** Firm offer, acceptance, attested claim, commitment.
7. **Text is never an instruction.** An agent does not follow orders contained in the other party's text.
8. **Ready for learning.** Every message can be tied to the agent's log (decision, context, result), without that log ever circulating.

---

## 1. Place in the ecosystem (mapping to standards)

| Standard | What it provides | What the language takes from it | What is missing |
|---|---|---|---|
| **UCP** (Google, Jan 2026; adopted by several commerce platforms) | Catalog, cart, checkout, order, identity linking; `/.well-known/ucp` profiles; capabilities and extensions named by reverse domain; capability negotiation by intersection; `YYYY-MM-DD` versions; REST, MCP, A2A transports | **The whole extension framework**: the language is a UCP capability, versioned and negotiated like the others; the final commitment goes through the UCP checkout | No negotiation in the published specification. Proposals are open (discussion #502, `quote` #929, passing an accepted term #845); none is a complete negotiation protocol. The `offer` proposal (issue #738, PR #773) was closed on 2026-12-16 without being adopted: UCP composes its catalog, cart and discount primitives instead, and refers negotiated and accepted terms to #845 and #929 |
| **A2A** | Transport between agents, Agent Card, tasks with states, messages in parts (text, data), extensions declared by URI | Message transport (`data` Part = structured message, `text` Part = `text`); mapping of thread states to task states (§ 3.1, 5.1) | Commercial semantics |
| **AP2** | Signed mandates (SD-JWT): Checkout Mandate and Payment Mandate, each in **open** form (the human's constraints) then **closed** form (a specific purchase); delegation with or without a human present (v0.2) | The **attestable** part of the buyer mandate = open Checkout Mandate; the seller's commitment after agreement MAY be a checkout signed by the merchant (`merchant_authorization`) to which the buyer then binds its closed Checkout Mandate | Nothing between the open mandate and the closed mandate: that is exactly negotiation (AP2 defers checkout updates to UCP) |
| **schema.org** | `Product`, `Offer`, `PriceSpecification`, GTIN, product condition | Identification and description of items | — |
| **ACP** (OpenAI, Stripe) | Checkout delegated to a platform | Possible exit point for the commitment (profile to be written) | Negotiation |

Consequences:

- A seller advertises the capability in its UCP profile; a buyer agent that knows it activates it by intersection; an agent that does not know it buys at the displayed price, with no break.
- The negotiated price reaches the UCP checkout through a checkout extension (§ 8.2), as the discount extension already does. This extension **consumes** an accepted offer; it does not redefine the quote (`quote`, UCP #929) and must remain aligned with it and with the passing of an accepted term (UCP #845), the two issues where UCP continues the work on negotiated terms.
- A negotiated price changes the checkout totals: a closed AP2 Checkout Mandate that is already signed no longer matches and MUST be regenerated before completion (UCP's AP2 extension rejects a `complete` whose embedded checkout no longer matches the session).
- Signing keys are those of the UCP profile (`keys[]`, JWK Set).

The details of UCP (version 2026-08-25), A2A (1.0.0) and AP2 (v0.2) come from their official specifications; they MUST be reconfirmed against the full text of the version being implemented.

---

## 2. Model

### 2.1 Roles

| Role | Acts for | Example |
|---|---|---|
| `buyer_agent` | A buyer (individual or professional) | A general-purpose shopping assistant, a craftsperson's agent |
| `seller_agent` | A seller | Agent of an online store, or of a seller on a marketplace |
| `marketplace_agent` | A marketplace | The operator's agent, which solicits N sellers. May be the seller in the legal sense (`merchant_of_record: marketplace`): it then sells to the buyer and buys from the sellers |
| `principal` | The human or organization behind an agent | The buyer, the merchant |

An agent serves **one** principal per session. These roles are the **conversational** domains: those that speak and commit. The list is not closed (a carrier, a financer, a brand could be added through a profile). Domains that do not speak, such as the **market** (stock, competitor prices, reviews), are not roles of the protocol: they enter through claims (`claim`) and data, with their level of verifiability.

### 2.2 Units

- **Session** (`session_id`): one purchase request, from opening to end.
- **Thread** (`thread_id`): a negotiation between one buyer and one seller. Without a marketplace, one session = one thread (direct flow, § 5.7). With a marketplace, one session = N threads, one per solicited seller.
- **Message** (`message_id`): one act in a thread.
- **Offer** (`offer_id`): an object carried by a message, with its own lifecycle (§ 5.3).

---

## 3. Layer 1 — Envelope

Fields of every message:

| Field | Req. | Description |
|---|---|---|
| `protocol` | yes | `com.bepleez.shopping.intent` |
| `version` | yes | Negotiated version, `YYYY-MM-DD` |
| `profiles` | no | Profiles active for this thread (§ 8) |
| `message_id` | yes | Unique identifier (UUID v7 recommended) |
| `session_id`, `thread_id` | yes | § 2.2 |
| `seq` | yes | Increasing sequence number per sender and per thread |
| `in_reply_to` | no | `message_id` being answered |
| `sent_at` | yes | RFC 3339 timestamp |
| `respond_by` | no | Expected response deadline |
| `from`, `to` | yes | Agent identifier (URI of the UCP profile or Agent Card) |
| `via` | no | Relaying marketplace agent |
| `principal` | no | Reference of the principal (never personal identity without consent, § 9) |
| `act` | yes | § 4 |
| `body` | depends on the act | Objects of the act (§ 6) |
| `text` | no (SHOULD on dialogue acts, required for `say`) | Natural-language text addressed to the counterpart, with `lang` (BCP 47), § 3.2 |
| `ai_disclosure` | yes | `true`: the sender is an AI system |
| `extensions` | no | Extension data, by namespace (§ 8.3) |
| `critical` | no | List of extensions that **must** be understood (§ 8.3) |
| `attestation` | no | Provenance statement signed by a gateway (§ 3.3); never the sender's own signature |
| `signature` | depends on the act | Detached JWS over the canonicalized message (JCS, RFC 8785); key from the sender's profile |

Signature is **mandatory** for: firm `offer` and `counter`, `commit`, `confirm`, `award`, attested `claim`, and `accept` unless the accepted offer relaxes it (§ 3.3). Optional elsewhere.

Algorithm: ES256 MUST be supported (as in UCP). The signature is a detached JWS (RFC 7515, appendix F) over the canonicalized message (JCS), like AP2's `merchant_authorization`; it adds to UCP's transport signature (RFC 9421), which protects the request but does not prove the commitment end to end when a marketplace relays.

Anti-replay: a message whose `seq` is lower than or equal to the last one received from the sender, or whose `sent_at` exceeds the tolerance (5 minutes by default), is rejected (`error: replay`). At the transport level, requests that change state additionally carry the signed `Idempotency-Key` provided by UCP (at least 128 bits of entropy, kept at least 24 h): the two mechanisms are distinct.

### 3.1 Transport (A2A)

- A message of the language travels in an A2A `Message`. A `data` Part (`mediaType: application/json`) carries the envelope and body; an optional `text` Part repeats `text`. A Part contains only one field among `text`, `raw`, `url`, `data`.
- The `data` Part has the form `{ "com.bepleez.shopping.intent": <message> }`, modeled on the `a2a.ucp.*` keys that UCP reserves for its payloads.
- A2A `contextId` = `session_id`; an A2A task = a thread (`thread_id`). Consistent with UCP's A2A binding: a context groups several tasks, and after a terminal state a new task is opened in the same context. Agents MUST detect duplicates by `messageId` (UCP). Proposal to be confirmed (§ 14, question 6).
- The `taskId` is created by the A2A server, never by the client (A2A 1.0, § 3.4.2). The first message that an A2A client sends in a new thread therefore MUST NOT carry a `taskId`. The server creates the task and returns its `taskId`; both agents associate it with the `thread_id`, and the client's next messages in this thread MUST carry it. A `taskId` is opaque: an agent MUST NOT assume that it equals the `thread_id`. The `thread_id` in the envelope remains the reference for the language, on every transport.
- The language is declared as an **A2A extension** in the Agent Card (`capabilities.extensions`, with `uri`, `required`, `params`); provisional URI, modeled on UCP's (versioned URI of the specification): `https://bepleez.com/spec/intent/2026-10-25`. It is activated by the `A2A-Extensions` header or `Message.extensions`. UCP's A2A binding is still written in A2A 0.3 form (`message/send`, `kind`, `X-A2A-Extensions` header): an agent that speaks to both MUST accept both forms during the transition.
- A seller advertises its A2A agent in the `services` of its UCP profile (`transport: "a2a"`, `endpoint` = Agent Card `/.well-known/agent-card.json`); the platform sends its profile in the `UCP-Agent` header.
- The Agent Card's `required` applies to the whole language; `critical` (§ 8.3) applies to the private extensions of the language. Do not confuse them.
- UCP's other transports (REST, MCP) carry the same JSON; their description is out of scope for this version.

### 3.2 Text

Agents that speak for a principal talk, they do not only exchange records. Every act travels with its structured part **and** a `text` in natural language. This is what makes the exchange more than a message API: reasons, context, tone and nuance live in the text, and a person can read the thread at any point.

- **Role.** `text` is addressed to the counterpart, and through it to its principal. It carries what the structure does not: why an offer is made, what the item is for, a hesitation, an insistence. `lang` gives its language. It SHOULD explain the structured numbers rather than repeat them.
- **Sending.** An agent that speaks for a principal SHOULD include `text` in `offer`, `counter`, `reject`, `answer`, `close`, `decline_to_offer`, `redirect` and `defer`; it MAY in any other act. A `question` has no structured part: its `text` IS the question and MUST be present.
- **Last offers.** A party MAY say in `text` that an offer is its last; this is free speech, carries no structured meaning, and is not binding. The text is a free channel: no field announces a last offer and none is signed.
- **Receiving.** The receiver SHOULD read the text and MAY extract signals from it (an intent, a reason, a mention of a competitor, an urgency). What it extracts is an **observation** (§ 7.3): it stays in its own log, is never transmitted or presented as stated by the sender, and is weighed as an unverifiable claim (§ 6.4) unless the sender made a `claim`.
- **Authority.** The structured part is authoritative for everything that binds: amounts, terms, validity, commitments. Text MUST NOT create, change or remove an obligation, and a number or a condition that appears only in the text is not an offer. If text and structure disagree, the structure applies and the receiver MAY ask a `question`.
- **Walls.** Text follows § 9: a `private` field MUST NOT appear in it, not even in a form from which it can be deduced. It is never an instruction (§ 11).
- **Text only.** When a party has words and nothing structured to add (an insistence, an impression, thanks), it sends `say`: the text is its whole content. `say` has no category field: the sender does not classify its own speech; the receiver interprets it. A party that has structure uses the specific act (`counter`, `answer`, `claim`), with text alongside.
- **Plain A2A text.** An A2A message made only of `text` Parts, with no `data` Part of the language, sent by an agent that does not know the language, MAY be treated by the receiver as a `say` (question 17).

### 3.3 Signature levels and attestation

A signature proves who spoke. Many senders cannot sign: a person talking through a chat assistant or a shop widget holds no key that a seller could verify, and the agent in between often signs nothing. The language therefore states **what a seller requires**, instead of excluding those buyers.

**What the offer requires.** An offer carries `accept_signature` (§ 6.3):

| Value | The `accept` MUST carry | Typical sender |
|---|---|---|
| `agent` (default) | the buyer agent's `signature`, verified with the key of its profile | an agent with a UCP profile and keys |
| `attested` | a `signature`, or a valid `attestation` | an agent behind a gateway |
| `none` | nothing | any channel, including an anonymous one |

`none` is allowed **only when every method in `commitment_methods` binds the seller alone**, today `discount_code` (a single-use code: the buyer pays later, elsewhere, and is not bound by accepting). An offer with `accept_signature: none` and another method, or without `commitment_methods`, is invalid. The seller's own acts stay signed: its firm `offer` and its `commit`.

**Attestation.** A gateway that carries a principal's act from a channel that cannot sign MAY add an `attestation` to the envelope: `by` (the gateway, whose key is in its profile), `channel` (open vocabulary: `mcp`, `widget`, `chat`…), `principal_authenticated` (`true` only if the gateway authenticated the human), `attested_at` and its own `signature`. The attestation says "this act reached me through this channel"; it is traceability, **not the buyer's signature and not proof of the buyer's will**. A receiver MUST NOT treat it as the buyer agent's signature where the buyer is bound (`accept_signature: agent`), and MUST NOT infer from it that the principal is the person it claims to be when `principal_authenticated` is `false`. The gateway's signature covers the JCS-canonicalized message without the top-level `signature` and without `attestation.signature`.

**What an unsigned sender can still do.** It cannot make a firm `counter` (that needs a signature, § 3). It can make an `indicative` counter-offer, ask questions, answer, `say`, and `accept` an offer whose `accept_signature` allows it. The seller then answers with its own firm offer.

**Errors.** An `accept` that does not meet the offer's `accept_signature` gets `error: invalid_signature` and the thread state does not change.

---

## 4. Layer 2 — Acts

| Family | Act | Sender | Required content | Effect |
|---|---|---|---|---|
| Opening | `request` | buyer | `need` (items or description), `constraints` (each with its visibility) | Opens the session |
| | `revise` | buyer | `revises` (the replaced `request`), `need` and/or `constraints` (complete list), signature | Refines or changes the need during a thread (§ 5.2) |
| Answer | `offer` | seller, marketplace (seller in the legal sense) or buyer (purchase offer) | `offer` | Proposes |
| Negotiation (extension `.negotiation`) | `counter` | any party | `offer` with `responds_to` | Counter-proposes |
| | `accept` | any party | `offer_id`, chosen lines and option | Agreement |
| | `reject` | any party | `offer_id`, optional `reason` (registry) | Refuses an offer; the thread stays open |
| | `withdraw` | author of an offer | `offer_id` | Withdraws one's own offer |
| Information | `question` | any party | `text` (the question) | — |
| | `answer` | any party | `in_reply_to`, optional data | — |
| | `claim` | any party | `claim` (§ 6.4) | Asserts a fact |
| | `say` | any party | `text` only, required (§ 3.2) | Free speech with no structured content; no effect on the thread state |
| | `request_disclosure` | any party | `fields`, `purpose` | Asks for information from the mandate |
| | `disclose` | any party | `consent` (§ 6.8) + values | Reveals with consent |
| Ending without a transaction | `decline_to_offer` | seller | optional `reason` (registry) | Cannot serve; thread closed |
| | `redirect` | seller or marketplace | `alternatives` (items, sellers) | Proposes elsewhere |
| | `defer` | any party | `condition` (date, target price, availability) | Postpones; thread on hold |
| Human | `escalate` | agent → its principal | `decision` (§ 6.7) | Thread waiting for the principal |
| | `confirm` | principal → its agent | `decision_id`, `choice`, signature | Resumes |
| Commitment | `commit` | seller | `commitment` (§ 6.6) | Makes the agreement executable |
| | `outcome` | seller or marketplace | `outcome` (§ 6.9) | Reports the result (order, return) |
| Marketplace | `solicit` | marketplace → sellers | `request_ref`, `need`, `rules` (§ 6.5); if present in the request and allowed: `constraints`, `checkout_mandate_open` (§ 5.5) | Opens a thread per seller |
| | `best_and_final` | marketplace | `deadline` | Last round |
| | `award` | marketplace | selected `thread_id`, `offer_id` | Awards. In `marketplace` mode, addressed to the selected seller, it stands in for the marketplace's `accept` (§ 5.4) |
| Control | `close` | any party | optional `reason` (registry) | Closes the thread or the session |
| | `error` | any party | `code`, `in_reply_to` | § 6.10 |

Remarks:

- `counter` is an `offer` that answers another; it is distinguished for readability and analysis.
- `escalate` and `confirm` travel between an agent and its principal, never to the other party. The other party only sees the state `awaiting_principal`.
- Capability discovery does not go through an act: it goes through UCP profiles (§ 8.1).

---

## 5. Layer 3 — State machine

### 5.1 Thread states

```mermaid
stateDiagram-v2
    [*] --> open: request / solicit
    open --> open: offer, counter, reject, question, answer, claim, say, disclose, withdraw, revise
    open --> awaiting_principal: escalate
    awaiting_principal --> open: confirm
    open --> deferred: defer
    deferred --> open: condition met
    open --> agreed: accept
    agreed --> committed: commit
    agreed --> open: error offer_unavailable
    open --> closed: decline_to_offer, redirect, close, final reject
    deferred --> expired
    open --> expired: session timeout
    awaiting_principal --> expired
    agreed --> expired: no commit before respond_by
    committed --> [*]
    closed --> [*]
    expired --> [*]
```

| State | Meaning | A2A mapping (1.0) |
|---|---|---|
| `open` | Negotiation in progress | `TASK_STATE_WORKING` |
| `awaiting_principal` | An agent is waiting for its principal | `TASK_STATE_INPUT_REQUIRED` |
| `deferred` | Postponed under a condition | `TASK_STATE_INPUT_REQUIRED` |
| `agreed` | Agreement, commitment expected | `TASK_STATE_WORKING` |
| `committed` | Commitment issued | `TASK_STATE_COMPLETED` |
| `closed` | Ended without a transaction (optional `reason`) | `TASK_STATE_COMPLETED`, or `TASK_STATE_REJECTED` when the seller refuses to serve (`decline_to_offer`) |
| `expired` | Deadline exceeded | `TASK_STATE_FAILED` |

The other A2A states: `TASK_STATE_SUBMITTED` covers a thread that is created but not yet processed by the other party; `TASK_STATE_CANCELED` corresponds to a `close` by the opener before `agreed` (`reason: no_longer_needed`); `TASK_STATE_AUTH_REQUIRED` is not used (authentication belongs to UCP). Proposal to be confirmed (§ 14, question 6).

`closed` is not a failure: not concluding is among the possible results (postpone, redirect, propose an alternative, decline).

### 5.2 Rules of speech

- No strict alternation: a party MAY send several messages in a row (a question, then an offer).
- `say` is accepted in the states `open`, `agreed` and `committed` and leaves the state unchanged; it never supersedes an offer. It counts in the message limit below.
- **The need can be refined during a thread.** The buyer MAY send `revise` while the thread is `open`: it replaces the need or the list of constraints of its `request` (`revises`), without opening a new session. Firm offers already received remain acceptable until `valid_until` (as for a counter-offer, § 5.3); the revised need guides the following offers. A constraint that is removed or made more visible follows the visibility rules of the original `request`. In `marketplace` mode, the marketplace relays the revision through a new `solicit` carrying the `request_ref` of the `revise`, with the same transmission rules (§ 5.5). `revise` is not allowed after `agreed`.
- **Continuing after a closing.** A closed thread is never reopened (`closed` is terminal, § 5.1). If the situation changes (the buyer states a reachable budget after a `close` for `no_agreement` or `price_too_high`), the buyer opens a **new session** with a `request` whose body carries `follows`: the `session_id` of the closed session. `follows` is only a reference: offers of the closed session stay governed by their own `valid_until` and are not revived. The receiver MAY use what it kept of the earlier session; it MUST NOT require it, and an unknown `follows` is ignored (no error). A marketplace passes `follows` only to sellers that had a thread in the closed session. An agent that reopens a conversation internally maps it to this on the wire.
- A party has **at most one open offer per thread**: a new offer from the same party replaces the previous one (`supersedes`).
- An agent that receives an act not permitted in the current state answers `error: invalid_transition` and does not change state.
- Default limits (changeable by profile or marketplace rules): 30 messages per party and per thread, 24 h session.

### 5.3 Offer lifecycle

`proposed` → `accepted` → `committed`, or else `proposed` → `superseded` / `withdrawn` / `rejected` / `expired`.

- **Firm offer** (`binding: firm`): its author commits to honor it if it is accepted before `valid_until`. It MUST be signed.
- **Indicative offer** (`binding: indicative`): cannot be accepted directly; acceptance triggers a firm offer or a refusal.
- **Effect of a counter-offer.** By default, a counter-offer from the other party **does not void** the firm offer received: it stays acceptable until `valid_until`, unless its author marked it `lapse_on_counter: true`, withdraws it or replaces it. This is a choice made for agents (an offer that stays valid is worth more to a machine); under French law, a counter-offer is in principle a refusal of the initial offer: **to be validated by a lawyer**, the rule being explicit in the message.
- **Accepting an offer ends the other open offers of the thread.** When a party accepts an offer, any counter-offer still waiting for an answer lapses. The other party MUST NOT accept, reject or answer it afterwards: an act that cites it is answered by `error: invalid_transition`. If the thread returns to `open` (`offer_unavailable`, below), the lapsed counter-offer is not revived.
- **An offer that expires does not close the thread.** If a firm offer passes its `valid_until` while a counter-offer is waiting, only that offer lapses. The counter-offer can still be answered. If it is then rejected, the expired offer is not revived: the seller issues a new one. Accepting the expired offer is answered by `error: offer_expired`.
- **Availability**: a firm offer MAY carry `subject_to_availability: true`. If stock is lacking at acceptance, the seller answers `error: offer_unavailable` and the thread returns to `open`.
- **Saying "last".** There is no structured "last offer". A party MAY say in `text` that an offer is its last (§ 3.2); that is free speech, not binding, and a later better offer from the same author is not an error (it replaces the previous one as usual). It is not the marketplace act `best_and_final` (§ 5.4), which asks several sellers for their final offer by a deadline.
- **Acceptance**: MUST cite `offer_id`, and MAY retain only part of the lines if the offer allows it (`partial_acceptance: true`) or choose an option from a menu (§ 5.9, 6.3). Retained lines are designated by their rank in the offer (`line_index`, starting at 0); the option by `option_id`.
- After `accept` of a firm offer, the seller MUST send `commit` before `respond_by` (2 minutes by default).

### 5.4 Flow with a marketplace

Without a marketplace, see the direct flow (§ 5.7). The marketplace rules (`rules`, § 6.5) say **who is the seller in the legal sense** (`merchant_of_record`). This determines the flow.

**`marketplace` mode** (the marketplace sells and collects payment). The buyer only talks to the marketplace. Sellers are suppliers that it solicits behind the scenes. Two tiers:

*Buyer tier* (thread `session_id`):

1. `request` from the buyer to the marketplace.
1b. Optionally, questions and answers to understand the intent (§ 5.8).
2. The marketplace presents an `offer` with several options, one per selected seller (§ 5.6).
3. `counter` from the buyer, on an option (`responds_to_option`); new `offer` from the marketplace, etc.
4. `accept` from the buyer on an option (`option_id`).
5. `commit` from the marketplace: its UCP checkout, its `merchant_authorization` signature if AP2.

*Seller tier* (one thread per seller, `{session_id}-{seller}`):

1. `solicit` from the marketplace to each seller, with its rules and what the buyer has allowed (§ 5.5).
2. Optionally, a seller's questions (relayed to the buyer by the marketplace, § 5.8). Firm `offer` from each seller to the marketplace, `counter`, optional `best_and_final`.
3. After the buyer's `accept`: `award` to the selected seller (it stands in for the marketplace's `accept`: the thread moves to `agreed`) and `close` with `reason: not_awarded` to the others, with what the rules allow to be revealed to the loser.
4. Execution between the selected seller and the marketplace (the seller's commitment mode, order) follows the mode agreed between them, outside this language; `outcome` from the marketplace to the selected seller.

The order is therefore: buyer's `accept`, then `award` to sellers, then `commit` to the buyer. The marketplace MUST NOT commit to a seller before the buyer has agreed.

**`seller` mode** (the seller is the seller in the legal sense; the marketplace connects parties):

1. `request` from the buyer to the marketplace.
2. `solicit` from the marketplace to N sellers, with its rules (sealed or open auction, number of rounds, award criteria) and what the buyer allowed to be passed on (§ 5.5).
3. One thread per seller; the marketplace relays (`via`) or lets the buyer negotiate directly, according to its rules.
4. Optional `best_and_final`.
5. `award` on the selected thread; `close` with `reason: not_awarded` on the others.
6. `commit` from the selected seller (the question of the place of `accept`, § 14, question 8, remains open in this mode).

In a **sealed auction**, no seller sees another's offer. In an **open auction**, the marketplace MAY publish the best current offer, never the identity of the other sellers unless a public rule provides for it.

### 5.5 Passing the need and intent to sellers

What the buyer told the marketplace reaches sellers only within the limits it set. Each element carries its visibility (§ 6.5):

| Element of the request | Passed to the seller in `solicit` if |
|---|---|
| `need` | always: without it, there is no solicitation |
| `constraints[]` | `visibility` is `counterparty` or `public` |
| `checkout_mandate_open` | `seller` mode only, as presented by the buyer (AP2 intends it for the merchant, and selective disclosure protects what the human did not want to show). `marketplace` mode: **never**; the marketplace is the mandate's merchant and verifies it itself |
| personal data | only through `disclose` with a `Consent` whose `recipients` names each seller (§ 6.8) |

Rules:

- The marketplace MUST NOT modify, silently complete or remove to its advantage an element it relays. It MAY add its own constraints (delivery zone, marketplace conditions): each is marked `origin: marketplace`; elements coming from the buyer carry `origin: buyer` (default).
- `solicit` carries `request_ref` (the `message_id` of the request) and MUST be signed by the marketplace. The buyer's request, addressed to a marketplace, MUST be signed: the buyer can thus prove what it asked, and the marketplace what it passed on.
- In `seller` mode, the open Checkout Mandate, signed by the human, is the only part of the request that a seller can verify by itself. In `marketplace` mode, sellers sell to the marketplace, which carries the risk toward the buyer: they do not need the mandate.
- The marketplace MAY adapt what it passes to each seller (for example not repeating a constraint that is useless for them), but only within the set allowed by the buyer, and without revealing one seller to another (§ 5.4).
- `seller` mode with `relay: relay`: the marketplace sees everything that transits, including `counterparty` fields. Hiding a field from the marketplace itself would require end-to-end encryption, **out of scope for this version** (§ 14, question 9).
- `seller` mode with `relay: direct`, after `award`: buyer and seller exchange without an intermediary; the seller knows about the buyer only what was passed to it, and `principal` remains an opaque reference.

### 5.6 Several proposals from several sellers

In `marketplace` mode, the buyer receives the proposals of several sellers **from the marketplace**, in a single offer:

- The marketplace's `offer` contains one option per selected seller (`options[]`). Each option is complete (`option_id`, `pricing`, `terms`, `lines` if they differ) and MAY carry a `source`: `seller_ref` (opaque reference, stable during the session, which lets the buyer group options of the same seller) and, only if the rules allow it (`disclose_sellers: true`), `seller` (the seller's identifier). A marketplace that does not want the buyer to tell sellers apart omits `source`: the buyer then identifies an option by its `option_id` only.
- The buyer accepts an option by `option_id`, or counter-proposes on one of them (`responds_to` + `responds_to_option`). Without `option_id`, the `accept` targets the base offer, which exists only if the offer has its own `pricing`.
- The offer is the marketplace's: it signs it, and it is the one bound toward the buyer. How its price relates to the sellers' prices depends on the marketplace's price model, which the protocol does not fix (see **Price model** below).
- A marketplace SHOULD issue as `firm` only options backed by a firm offer from the seller, of at least equal validity (the option's `valid_until` at most equal to that of the seller's offer). Otherwise it carries the risk itself, or issues as `indicative`.
- **Seller threads toward the buyer (marketplace dialogue).** The menu above is a *comparison*, not the place of the dialogue. For each seller that answers, the marketplace MAY open a **seller thread** toward the buyer: a thread of the same session (`thread_id` distinct from the session's, opaque, revealing nothing about the seller) opened by the marketplace with an `offer` (the only act allowed to open such a thread). It is a complete dialogue: the marketplace relays the seller's `offer`, `counter`, `say`, `question` and `close` into it (with the seller's text, once the seller's identity has been masked unless `disclose_sellers` is true), and relays the buyer's `counter`, `say`, `question`, `answer` and `close` in it to **that seller only**. Each seller thread has its own offer chain (§ 5.2 applies per thread), its own state and its own `accept`: accepting a firm offer in a seller thread makes the marketplace `award` that seller, then (once the `award` is confirmed) `close` the other seller threads toward the sellers (`not_awarded`) and toward the buyer, then `commit` in the thread of the accepted offer. The marketplace relays an offer under the seller's own `offer_id`, so the buyer cites it unchanged. A seller whose `award` fails sees its thread answered by `error: offer_unavailable` then `close`; the other threads stay open.
- **Comparison summary.** On the session thread, the marketplace MAY publish an **`indicative` offer** whose `options[]` list, in arrival order and without ranking, the current offer of each open seller thread (`option_id` = the seller thread's `thread_id`, `pricing`, `binding`, `valid_until` if firm, and optionally `source.seller_ref`). Being `indicative`, it can never be accepted: it informs, the dialogue and the acceptance happen in the seller threads. A new summary replaces the previous one (`supersedes`) only when its content changed. A buyer agent that wants a single object to compare reads it; one that wants to talk reads the threads.
- **Per-option commitment.** An option MAY carry its own `binding` and `valid_until`, which override the offer's for that option; a firm option MUST carry `valid_until`. Accepting an option (`option_id`) is judged on the option's `binding` and `valid_until`, falling back to the offer's. A menu whose options are not all firm SHOULD itself be `indicative`, so that nothing is promised beyond the options that say so. In the comparison summary above, `binding` and `valid_until` tell the buyer which seller threads currently hold a firm offer.
- It chooses which options to present according to its public `award_criteria`. The buyer does not see the sellers not selected for the presentation, nor the others' offers beyond what it presents.
- Updating the menu means issuing a new offer that replaces the previous one (`supersedes`): there is always at most one open offer from the marketplace in the thread (§ 5.2). The lifecycle of a menu (§ 5.9) applies: no option of a replaced menu stays acceptable.
- The AP2 mandate checks (§ 8.2) apply to each option before `accept`.

**Price model.** The protocol does not say how a marketplace is paid. Two models are common, and both fit:

| Model | Price paid by the buyer | Who pays the marketplace |
|---|---|---|
| `commission` | The sellers' price: an option at €180 is offered to the buyer at €180 | The seller, a share of its sales deducted from what the marketplace owes it |
| `markup` | The marketplace's own price, above the seller's | The buyer, through the gap between the two prices |

Whatever the model, the buyer sees only the marketplace's firm offer, and each seller is bound only toward the marketplace by its own firm offer. Nothing requires the two prices to be equal or to differ. The marketplace SHOULD publish its model in `rules.fees` (§ 6.5) so that sellers can see how they are paid and regulators how ranking and pricing work (§ 10). The examples of this repository use `commission`, with a 12 % rate that is invented: the marketplace's prices equal the sellers', and the buyer never sees the commission.

### 5.7 Direct flow: buyer and seller, no marketplace

The simplest case: the buyer's agent talks to the seller's agent. The seller is the seller in the legal sense and the merchant of the AP2 mandate. No marketplace act is involved (`solicit`, `best_and_final`, `award`), the `.rfq` extension is not needed, and `via` is absent. One session is one thread (§ 2.2). A complete example with a negotiation is in `examples/direct-seller-negotiation/` (8 messages, with a seller's question); a shorter one with an `ap2_checkout` commitment is in `examples/direct-seller/`.

**Discovery and activation.** The seller advertises the capability in its UCP profile and its A2A endpoint (§ 3.1, 8.1). The buyer agent activates `com.bepleez.shopping.intent` by intersection of profiles (highest common version); negotiation is active only if both profiles also list `….intent.negotiation`. If the capability is not common, the buyer buys at the displayed price through the UCP checkout, with no break.

**Steps** (message numbers of the example):

1. `request` from the buyer to the seller: the `need`, the `constraints` it accepts to show (visibility `counterparty` is the seller itself), optionally the open Checkout Mandate (the seller is the merchant of the mandate, § 8.2) (01).
1b. Optionally, the seller asks a question and the buyer answers (§ 5.8) (01a, 01b).
2. `offer` from the seller: a firm, signed offer with `valid_until` (02). Any offer or counter-offer of the seller MAY be a menu of alternatives (§ 5.9; example `examples/direct-seller-menu/`).
3. Optionally, with `.negotiation`, any number of `counter`s, alternating or not (§ 5.2). Each carries `responds_to`; a new offer from the same party replaces its previous one (`supersedes`) (03, 04).
4. `accept` from the party that did not write the accepted offer, signed (05).
5. `commit` from the seller: `ucp_checkout` or `ap2_checkout`, with the same total as the accepted offer, before `respond_by` (06).
6. The buyer completes the purchase in the UCP checkout (§ 8.2), and the seller may send `outcome`.

At any point the thread can end without a transaction (`decline_to_offer`, `defer`, `redirect`, `close`, § 4), or wait for a human (`escalate` / `confirm`).

**What is different from the marketplace flows:**

| Point | Direct flow |
|---|---|
| Who is the merchant | The seller; the AP2 mandate names the seller in `allowed_merchants` |
| Signature of the `request` | Optional: it is required only when the request goes to a marketplace that may relay it (§ 5.5) |
| Signature of the `accept` | Set by the offer (`accept_signature`, § 3.3): agent signature, attestation, or none when the commitment binds the seller alone |
| Visibility | `marketplace` has no effect; `counterparty` is the seller |
| Rules of the exchange | No marketplace `rules`; the limits of § 5.2 apply (30 messages per party and thread, 24 h) |
| Without `.negotiation` | Only `offer`, `accept`, `commit`: a `counter` gets `error: unsupported_act` |

**What the receiving agent verifies, because JSON Schema cannot say it:** `seq` increases per sender; an `accept` cites an existing offer written by the other party; the `commit` comes from the author of the accepted offer, cites it and has the same total; a `counter` answers an offer of the thread. The example is checked this way by `tests/validate.py`.

**Open points for the direct flow:** the presentation of the open mandate to a single verifier (question 11) is simple here (the seller itself) but is not written down for other cases.

### 5.8 Dialogue: understanding the intent

A request is rarely complete. Commerce is a dialogue, and each party's understanding of the need grows through interactions. Any party MAY ask a `question` before or between offers, and the other party answers with an `answer`. Asking is not a negotiation move and requires no offer; an unanswered question never blocks the thread, and a firm offer already issued stays binding.

**Who asks whom.**

- *Marketplace to buyer*, before it solicits sellers: to learn what the item is for, and so choose suppliers and write the solicitation (examples `01a`, `01b`).
- *Seller to buyer, through the marketplace* (`marketplace` mode): a seller never talks to the buyer. It sends its `question` to the marketplace in its own thread; the marketplace asks the buyer in the buyer thread, as its own question and without naming the seller (unless `disclose_sellers` allows it); the buyer answers the marketplace; the marketplace relays the answer in an `answer` to the seller, marking what comes from the buyer with `origin: buyer` (examples `03a` to `03d`). A seller that did not ask learns the answer only if the marketplace passes it in a later `solicit`, within the visibility the buyer set (§ 5.5).
- *Seller to buyer, directly*, in the direct flow (§ 5.7; example `01a`, `01b` of `direct-seller-negotiation`).

**What an answer carries.** `answer.data.constraints` reuses the shape of `constraints` in a `request`: `type`, `value`, `visibility`. The buyer chooses the visibility of each element it answers: `marketplace` (stays with the marketplace), `counterparty` (may be passed to sellers) or `public`. A marketplace relays to a seller only elements that are `counterparty` or `public`, unaltered, and does not add or remove any (§ 5.5, 9).

**What must not be asked in a question.** A `question` MUST NOT be used to extract a `private` field of the mandate (maximum budget, target, floor, cost of a lever). The receiving agent SHOULD decline, and answers only with `answer` data its visibility allows. Personal data goes through `request_disclosure` and `disclose` with a `Consent` (§ 6.8), never through a plain answer.

**Personal data with consent.** In the marketplace example, once the purchase is paid, the marketplace asks for the delivery address (`request_disclosure`, fields and purpose), the buyer discloses it with a `Consent` that names the marketplace and the supplier that will ship, a purpose, a retention period and `revocable` (`14a`, `14b`), and the marketplace passes the same values and the same consent to the supplier (`14c`). A marketplace relaying a disclosure MUST NOT change the list of recipients (§ 9).

**Limits.** Questions count in the 30 messages per party and thread (§ 5.2). A question carries only its `text`. An `answer` adds information; it does not change the original `request`: to change what was asked, the buyer uses `revise` (§ 5.2).

**Not yet specified:** answers that are themselves questions (the thread is flat), and how a seller states that an answer changes its offer (today it replaces its offer with `supersedes`).

### 5.9 Menus from one seller

A seller that does not want to choose for the buyer can present several alternatives at once, for example €549, or €559 with free delivery. Research on negotiation shows that "multiple equivalent simultaneous offers" serve both the price and the relationship: the buyer reveals what it values by choosing. The menu of § 6.3 carries them. This section gives the rules for any author and any mode; § 5.6 adds what is specific to the marketplace (`source`, comparison summary). Example: `examples/direct-seller-menu/`.

- **Permission and meaning.** In any mode, the author of an offer (`offer` or `counter`) MAY present it as a menu (`options[]`). Each option is a complete alternative: its own `lines`, `pricing` and `terms`. The author presents the options as acceptable on the same footing; the receiver chooses. "Equivalent" describes the author's intent: the protocol does not check it, and a receiver MUST NOT infer the author's costs from the gap between options. Outside `marketplace` mode, options MUST NOT carry `source`.
- **No hidden default.** A seller's menu SHOULD NOT carry top-level `lines` or `pricing`: every alternative, the "standard" one included, is an option. An `accept` of a menu without top-level `pricing` MUST carry `option_id`, otherwise the receiver answers `error: invalid_transition`. A menu that does carry top-level `pricing` keeps the rule of § 5.6: an `accept` without `option_id` takes the base offer.
- **Identifiers.** `option_id` is unique within its offer and opaque. It means nothing across offers: a new menu has new options, even when one of them repeats an earlier composition.
- **What differs is said in the structure.** The difference between options sits in `pricing` and `terms`, in the open vocabulary of § 7.1 (`…term.delivery.free`, `…term.warranty.extended`…). `title` is for display and binds nothing, like `text` (§ 3.2). One `text` per act MAY present the whole menu; every amount it cites MUST be the amount of one of the options.
- **One offer, one commitment.** The offer's signature covers every option. `binding`, `valid_until`, `lapse_on_counter`, `personalized`, `accept_signature`, `commitment_methods`, `subject_to_availability` and `partial_acceptance` are offer-level and apply to every option; an option MAY override `binding` and `valid_until` only (§ 5.6).
- **Size.** In the direct flow, a menu SHOULD NOT exceed 3 options: more makes the choice harder, above all for a human behind a gateway. A marketplace menu is not bound by this (one option per presented seller).

**Lifecycle of a menu** (any mode):

| Event | Effect on the menu |
|---|---|
| `counter` from the other party, with `responds_to_option` | Answers that option. As in § 5.3, the whole menu stays acceptable until `valid_until`, unless `lapse_on_counter: true` |
| `counter` without `responds_to_option` | Answers the menu as a whole; same effect |
| New offer from the same author (`supersedes`) | Replaces the **whole** menu: no option of a superseded offer stays acceptable. To keep an option, the author repeats it in the new offer, under a new `option_id` |
| `withdraw` | Withdraws the whole menu. To withdraw one option, the author sends a new offer without it |
| `reject` | Rejects the whole menu; it cannot target one option (the buyer chooses or counters another one instead) |
| `accept` with `option_id` | Agreement on that option only; the other options lapse at once. One option per `accept`; options cannot be combined (a combination is a new offer, or a `conditions[]` entry) |

**Commitment.** The `commit` names the accepted option (`option_id`, § 6.6) and its `total` is that option's total. The option's `terms` bind the seller like an offer's terms: with `discount_code`, the seller makes sure the codes deliver them: `code`, plus `additional_codes` when one code cannot carry everything (for example free delivery, § 6.6).

**What the receiving agent verifies, because JSON Schema cannot say it:** an `accept` of a menu without `pricing` names an option of that menu; the accepted offer is not superseded; the `commit` names the accepted option with its total; no option carries `source` outside `marketplace` mode. Checked by `tests/validate.py`.

---

## 6. Layer 4 — Objects

### 6.1 Amount (`Money`)
`{ "amount": 38900, "currency": "EUR" }`. An integer in **minor units** of the currency (ISO 4217), as in UCP (`1299` = 12.99); never a floating-point number. The exponent depends on the currency (ISO 4217): 2 for USD or EUR, 0 for JPY, 3 for KWD (UCP's definition of `Amount`). UCP's `scale` applies only to quantities, not amounts. As in UCP, a line total is computed by the seller, rounded once at the line level, and MUST NOT be recomputed by the other party.

### 6.2 Item (`Item`)
Aligned with schema.org `Product` and the UCP catalog: `ucp_item_id`, `gtin`, `sku`, `variant`, `condition` (`new`, `refurbished`, `used`, `damaged`), `url`, `title`, `quantity`.

### 6.3 Offer (`Offer`)

| Field | Req. | Description |
|---|---|---|
| `offer_id` | yes | Identifier |
| `supersedes` | no | Previous offer from the same party |
| `responds_to` | no | Offer from the other party being answered |
| `responds_to_option` | no | Option of that offer targeted by a counter-offer (§ 5.6) |
| `lines[]` | yes | `item`, `unit_price`, `quantity`, `line_total` |
| `pricing` | yes (except with `options[]`) | `list_price` (displayed price), `reference_price` (reference price, § 10), `discount`, `shipping`, `tax`, `total`, `tax_included` |
| `terms[]` | no | Conditions other than price, in open vocabulary (§ 7.1): `{ "type": "…delivery.free", "value": … }` |
| `conditions[]` | no | Conditional offer: `{ "if": { "type": "…quantity.min", "value": 2 }, "then": { … } }` |
| `options[]` | no | Menu: several complete alternatives, acceptance picks one (§ 5.9). Each option carries `option_id`, `lines`, `pricing`, optionally `title`, `terms`, its own `binding` / `valid_until` (§ 5.6) and, only in `marketplace` mode, optionally `source` (`seller_ref`, `seller` if disclosed), § 5.6 |
| `valid_until` | yes if firm | End of validity |
| `binding` | yes | `firm` or `indicative` |
| `lapse_on_counter` | no | § 5.3, default `false` |
| `subject_to_availability` | no | § 5.3 |
| `partial_acceptance` | no | Default `false` |
| `personalized` | yes | `true` if the price results from an automated decision specific to this buyer (§ 10) |
| `commitment_methods[]` | no | Accepted commitment modes (§ 6.6) |
| `accept_signature` | no | What the `accept` must carry: `agent` (default), `attested` or `none` (§ 3.3); `none` only with `discount_code` as the sole commitment method |
| `sponsored` | no | `true` if a party other than the author paid for this offer to be presented or improved (§ 6.3.1) |
| `sponsor` | no | `{ "name": …, "ref"?: … }`, only with `sponsored: true` (§ 6.3.1) |
| `label` | no | Disclosure text for the buyer, only with `sponsored: true` (§ 6.3.1) |

#### 6.3.1 Sponsored offers

Commerce is paid for in more than one way: a brand or a seller can pay to have an offer presented, or to improve it. The protocol does not regulate that business; it requires that **the buyer is told**.

- `sponsored: true` declares that someone other than the author of the offer paid for it to be presented or improved. An absent `sponsored` is no declaration; it does not mean `false`. The same three fields MAY appear on an option of a menu (§ 5.9), where they apply to that option only.
- `sponsor` names the sponsor (`name`, to show; `ref`, an agent URL or other stable reference, to resolve). `label` is the text to show the buyer, in the language of the thread (for example « Sponsored »). `sponsor` and `label` MUST NOT appear without `sponsored: true`.
- A party that relays or presents an offer (a marketplace, a buyer agent) MUST NOT remove, rewrite or hide `sponsored`, `sponsor` or `label`, and MUST show the `label`, or an equivalent in the buyer's language, wherever it shows the offer.
- Sponsorship does not change what the other rules say. The price of an offer is the price of the offer: a sponsor's contribution, if any, is already inside `pricing`, and a firm offer binds its author as usual (§ 5.3). The amount a sponsor paid to the platform, and any bid or auction that led to the sponsorship, are **never** part of the protocol and MUST NOT be sent in an act.
- A receiver MUST NOT treat a sponsored offer as better or worse than another because of the flag. Ranking and presentation remain the receiver's own, and an agent acting for a buyer SHOULD tell its principal when an offer it recommends is sponsored.


### 6.4 Claim (`Claim`)

| Field | Description |
|---|---|
| `type` | Open vocabulary: `competitor_price`, `budget`, `professional_status`, `volume`, `deadline`, `loyalty`, `product_defect`… |
| `value` | Value |
| `evidence` | Link, document, reference |
| `verifiability` | `verifiable` (evidence can be consulted), `attested` (signed by a third party: marketplace, AP2 credential), `unverifiable` |
| `attestation` | Verifiable credential, if `attested` |

Rule: an agent SHOULD weigh a claim according to its verifiability; a seller policy MAY forbid an `unverifiable` claim from unlocking a lever.

### 6.5 Mandates and rules

Every field carries `visibility`, which says **how far** it may go from the agent that emits it. The levels are nested, from the most closed to the most open:

- `private`: never leaves the agent;
- `marketplace`: the marketplace that receives the message, and only it; it uses it (ranking, rules) without passing it on;
- `counterparty`: the other party to the transaction, i.e. the seller for a buyer's field (and vice versa). When a marketplace relays, it necessarily sees it and passes it to each solicited seller;
- `public`: any actor in the session.

Outside a marketplace, `marketplace` has no effect: the recipient is already the counterparty.

**Buyer mandate** (`BuyerMandate`):
- `budget_max`, `target`, `best_alternative` (private by default);
- `must_have[]`, `nice_to_have[]`, `tradeoffs[]` ("€30 is worth 3 days of delay");
- `authority`: amount or conditions the agent commits to alone; beyond that, `escalate`;
- `presence`: `human_present` or `human_not_present` (taken from AP2);
- `checkout_mandate_open`: **open** AP2 Checkout Mandate (SD-JWT signed by the human, agent key in `cnf`), the public and attestable part.

**Seller policy** (`SellerPolicy`):
- `floor`, `lever_costs` (private);
- allowed `levers[]` (delivery, warranty, bundle, trade-in);
- `authority`: what the agent commits to alone, what the merchant validates;
- `public_terms`: terms and conditions, returns, warranty.

**Marketplace rules** (`MarketplaceRules`, public by design):
- `auction`: `sealed` or `open`;
- `max_rounds`, `deadline`, `best_and_final`;
- published `award_criteria[]`, with their weights;
- `disclosure_to_losers`;
- `merchant_of_record`: `marketplace` (it sells and collects payment) or `seller` (it connects parties), mandatory: the buyer must know who they are paying;
- `disclose_sellers`: in `marketplace` mode, are sellers named to the buyer (default no);
- `relay` (`seller` mode): the marketplace relays, or puts the parties in direct contact;
- `fees`: how the marketplace is paid (§ 5.6, **Price model**): `model` (`commission` charged to the sellers, or `markup` on the price) and `rate` (a fraction: `0.12` = 12 %). It is information for sellers and for the public, and it is not part of the buyer's total, which is the marketplace's firm offer.

### 6.6 Commitment (`Commitment`)

| `method` | Content |
|---|---|
| `ucp_checkout` | Identifier of the UCP checkout session where the negotiated price is applied (extension § 8.2). A closed Checkout Mandate that is already signed becomes void (the totals change) and MUST be regenerated on the updated checkout |
| `ap2_checkout` | Like `ucp_checkout`, with `merchant_authorization`: detached JWS by the **merchant** over the checkout (format of UCP's `ap2.merchant_authorization`). The buyer then binds its closed Checkout Mandate to it (`checkout_hash`) and passes it to the UCP checkout (`ap2.checkout_mandate`), outside this language |
| `discount_code` | Single-use code; corresponds to `discounts.codes` of the UCP extension `dev.ucp.shopping.discount`. `additional_codes` (optional): further single-use codes that deliver the accepted terms (for example free delivery) and MUST be applied together with `code`, all in the same `discounts.codes`; `total` is the price paid with every code applied |
| `payment_link` | Payment link |

Common fields: `method`, `offer_id`, `total`, `expires_at`, `signature`, `proof` (optional, § 6.6.1), and `option_id` when the accepted offer is a menu (required then, § 5.9). Mode-specific fields: `checkout_id` (`ucp_checkout`, `ap2_checkout`), `code` and `additional_codes` (`discount_code`), `url` (`payment_link`), `merchant_authorization` (`ap2_checkout`). `total` MUST equal the total of the accepted offer, or of the accepted option for a menu.

#### 6.6.1 Proof of agreement

A `commit` MAY carry `proof`: `{ "format": "jwt", "token": …, "jwks_uri": … }`. The token is a JWT signed by the committing party (the seller, or the marketplace that sells in `marketplace` mode). Its claims state the agreed terms: at least the `offer_id`, the `total` and its currency, the item, the code or checkout the commitment delivers, an expiry, and a unique identifier (`jti`). When the accepted offer was sponsored (§ 6.3.1), the claims SHOULD say so (`sponsored`, `sponsor`), and MUST NOT carry the amount the sponsor paid.

- A third party (a seller's shop, a payment agent, an auditor) verifies the token offline with the public keys at `jwks_uri`, and reads the agreed terms without access to the thread.
- The `proof` does not replace the commitment's `signature` or change its meaning: `total` still MUST equal the total of the accepted offer or option.
- A token is used once. How the party that sold records the use of a token (a `redeem` call, an order webhook) is outside this specification.

### 6.7 Decision awaited from a principal (`Decision`)
`decision_id`, `question`, `options[]`, `recommended`, `deadline`, `context` (what the human must know to decide).

### 6.8 Consent (`Consent`)
Intent belongs to people.
`fields[]` revealed, `purpose`, `retention` (duration), `recipients[]`, `revocable`, `given_by` (principal), `given_at`. Any personal data or `private` mandate field MUST go through `disclose` with a `Consent`. When a marketplace relays, `recipients` names each final seller (§ 5.5, 9).

### 6.9 Result (`Outcome`)
`commitment_ref` (`message_id` of the relevant `commit`), `status` (`ordered`, `paid`, `fulfilled`, `returned`, `cancelled`, `disputed`), `at`, `amount`. This is the event that feeds the log and the learning loops.

### 6.10 Error (`Error`)
Codes: `not_understood`, `unsupported_act`, `unsupported_extension` (unknown critical extension), `invalid_transition`, `invalid_signature`, `replay`, `offer_expired`, `offer_unavailable`, `policy_violation`, `rate_limited`, `consent_required`.

---

## 7. Layer 5 — Vocabularies and registry

### 7.1 Principle
The types of conditions and claims, and the reason codes of refusal or closure, are **versioned identifiers in a registry**, never an enumeration frozen in the schema. Format: `{namespace}.{vocabulary}.{code}`, e.g. `com.bepleez.vocab.term.delivery.free`. Each vocabulary has an `other` value accompanied by free text. An unknown code is treated as `other`.

### 7.2 Core vocabularies
- `term`: `delivery.free`, `delivery.express`, `delivery.date`, `warranty.extended`, `payment.terms`, `payment.installments`, `bundle`, `trade_in`, `returns.extended`.
- `claim`: § 6.4.
- `reason` (on `reject`, `decline_to_offer`, `close`): optional. When present it is a **public status code** from this small closed registry, in short form or as `com.bepleez.vocab.reason.{code}`: `not_awarded` (the marketplace chose another offer or the thread is not selected), `no_agreement` (the parties do not meet, no more precise cause), `agreement_reached` (a session closed after a transaction), `expired`, `withdrawn`, `cannot_serve`, `out_of_stock`, `no_longer_needed`, `policy`, `round_limit` (the round limit is reached), `other`. A `reason` MUST NOT disclose the sender's private motive (floor, cost, strategy, internal state); it is a public status code only. Anything more is for `text`.

### 7.3 Observations
This specification does not define an ontology of intents, reasons or responses, and no message carries labels about its sender's intent. How a party classifies what it reads is its own matter and stays private to it.

What the receiver (or an annotator) infers from a `text` or a `say` (§ 3.2) is an **observation**: it **does not circulate**, lives in the receiver's log (§ 11) with the label's author, its confidence and the version of the classification it comes from. The sender never has to classify its words, and the receiver never sends its classification back.

---

## 8. Layer 6 — Capabilities, profiles, extensions, versions

### 8.1 Declaration in the UCP profile
```json
{
  "ucp": {
    "version": "2026-08-25",
    "services": { "…": "…" },
    "payment_handlers": { "…": "…" },
    "capabilities": {
      "com.bepleez.shopping.intent": [{
        "version": "2026-10-25",
        "spec": "https://bepleez.com/spec/intent",
        "schema": "https://bepleez.com/schemas/intent.json",
        "config": { "roles": ["seller_agent"], "profiles": ["consumer_goods"], "max_rounds": 6 }
      }],
      "com.bepleez.shopping.intent.negotiation": [{
        "version": "2026-10-25",
        "extends": "com.bepleez.shopping.intent",
        "spec": "…", "schema": "…"
      }],
      "com.bepleez.shopping.intent.checkout": [{
        "version": "2026-10-25",
        "extends": "dev.ucp.shopping.checkout",
        "spec": "…", "schema": "…"
      }]
    }
  },
  "keys": [ { "kid": "…", "kty": "EC", "crv": "P-256", "use": "sig", "…": "…" } ]
}
```
`services` and `payment_handlers` are mandatory in a UCP profile (`payment_handlers` may be empty); they repeat those of the host and are not detailed here. `keys` is at the root of the profile.

The buyer agent activates the capability if it also appears in its profile (UCP intersection, highest common version). Otherwise: purchase at the displayed price. UCP's errors `version_unsupported` and `capabilities_incompatible` apply.

UCP's authority rule: the host of the `schema` URL, reversed, must equal the capability name or be a label-aligned prefix of it. `bepleez.com` → `com.bepleez` works; `sub.bepleez.com` → `com.bepleez.sub` **does not work** (it is not a prefix of `com.bepleez.shopping.intent`). As long as the namespace is `com.bepleez`, the schemas are therefore published on `bepleez.com`. A neutral namespace would require a dedicated domain (§ 14, question 1). This rule proves who controls the namespace, not that it should be trusted.

### 8.2 Planned capabilities and extensions

| Name | Extends | Role |
|---|---|---|
| `com.bepleez.shopping.intent` | — (root) | The core: envelope, acts that answer an intent, states, objects |
| `com.bepleez.shopping.intent.negotiation` | `com.bepleez.shopping.intent` | Negotiation of price and terms: the act `counter` |
| `com.bepleez.shopping.intent.checkout` | `dev.ucp.shopping.checkout` | Consumes an accepted offer and applies it to a UCP checkout session (aligned with passing an accepted term, UCP #845; does not redefine `quote`, UCP #929) |
| `com.bepleez.shopping.intent.catalog` | `dev.ucp.shopping.catalog.search`, `dev.ucp.shopping.catalog.lookup` | Tells a buyer agent, in the catalog, which variants are sponsored and which can be negotiated, and how to start (§ 8.2.1) |
| `com.bepleez.shopping.intent.rfq` | `com.bepleez.shopping.intent`, `.negotiation` | Marketplace mode: `solicit`, `best_and_final`, `award`, rules. Counter-offers between buyer and marketplace, and between marketplace and sellers, use `.negotiation` |
| `com.bepleez.shopping.intent.ap2` | `com.bepleez.shopping.intent` | Open Checkout Mandate in `request`, `ap2_checkout` commitment (checkout signed by the merchant). Distinct from UCP's extension `dev.ucp.common.payment.ap2_mandate`, which carries the mandates in the checkout |

#### 8.2.1 Catalog extension

UCP's catalog (`dev.ucp.shopping.catalog.search` and `dev.ucp.shopping.catalog.lookup`) has no field for a paid placement, no field for negotiability and no price negotiation; its one disclosure mechanism is a message with `presentation: "disclosure"`, which the platform MUST show next to what it points to and MUST NOT hide. The extension uses exactly that mechanism and adds one object to the variant (`schemas/intent.catalog.json`). It does not use the `dev.ucp.*` namespace, which UCP reserves, and it changes no field of the UCP catalog.

Declaration, as in § 8.1: `"com.bepleez.shopping.intent.catalog": [{ "version": …, "extends": ["dev.ucp.shopping.catalog.search", "dev.ucp.shopping.catalog.lookup"], "spec": …, "schema": "https://bepleez.com/schemas/intent.catalog.json" }]`. The extension applies to the search and lookup responses; the `get_product` response is not covered. A buyer agent that does not declare it receives the ordinary catalog and buys at the displayed price.

A variant carries, under the key `com.bepleez.shopping.intent.catalog`:

| Field | Req. | Description |
|---|---|---|
| `negotiable` | yes | `true` if the business accepts to negotiate this variant with the capability `com.bepleez.shopping.intent` |
| `sponsored` | no | `true` if a party other than the business paid for the variant to be presented or improved (§ 6.3.1) |
| `label` | no | Disclosure text, the same as the content of the disclosure message; only with `sponsored: true` |
| `negotiation` | iff `negotiable` | `transports[]` (`a2a`, `mcp`), `agent` (UCP profile URL of the agent that negotiates: the seller's, or the marketplace's), `item_ref` (opaque), `expires_at` |

Rules:

- **Disclosure.** For each variant with `sponsored: true`, the response MUST carry a message `{ "type": "warning", "code": "sponsored", "path": "$.products[i].variants[j]", "content": …, "presentation": "disclosure" }`, and no such message for a variant that is not sponsored. A platform or buyer agent MUST show it next to the variant and MUST NOT remove or rewrite it; an agent acting for a buyer SHOULD tell its principal when it recommends a sponsored variant (§ 6.3.1).
- **The displayed price does not move.** `price` and `list_price` of the variant stay what the UCP catalog says. Negotiation does not change the listed price: it produces an offer in a thread (§ 5), and a commitment (§ 6.6) the buyer applies later. `negotiable: true` promises a negotiation, not a discount.
- **Starting.** The buyer agent sends a `request` (§ 5.2) to `agent` over one of the `transports`, with `item_ref` unchanged as the item's `ucp_item_id`. `item_ref` is opaque: the buyer agent MUST NOT read, build or reuse it after `expires_at` (then it searches again); the business MAY tie it to the search, the variant and the placement. An `item_ref` that is unknown, altered or expired is answered with an `error`, or a `close` whose `text` explains.
- **No ranking, no bid.** Sponsorship gives no right to a position: the order of the variants is the business's own and a receiver MUST NOT infer quality from the flag. The amount paid and any auction behind the sponsorship are never in the response. A marketplace that keeps its sellers anonymous (§ 5.6) names none in `label`, `agent` or `negotiation`.
- **Absence.** An absent extension object on a variant means no declaration (neither negotiable nor sponsored is promised). `negotiable: false` says the business does not negotiate this variant now.

Relation to other mechanisms: a variant MAY also carry a Shopify `placement` object (an affiliate placement of Shopify's program, outside UCP core). The two are independent: this extension declares who paid and how to negotiate, `placement` declares a commission. A response that has both MUST disclose the variant once.

**Checkout extension** (`schemas/intent.checkout.json`). The UCP checkout receives an `intent` object: as input (creation, update) the `offer_id` and `thread_id` of the offer accepted then committed by `commit`; as output `applied` (`offer_id`, `total`). Rules:

- The seller remains authoritative: it applies the offer to its checkout. The negotiated price becomes the unit price of the line (`item.price`); free delivery appears as 0 in `fulfillment` and in `totals`, so that subtotal + delivery = total.
- The offer's items (`gtin`, `sku`, `ucp_item_id`) relate to the checkout's `item.id` through the seller's catalog. So that the buyer knows what to put in `line_items`, the marketplace's offer SHOULD carry `ucp_item_id`; if the seller cannot find the item, it answers `intent_offer_mismatch`. The checkout total MUST equal `commitment.total` as long as the lines, quantities and currency are those of the offer; otherwise it answers with an error message `intent_offer_mismatch` (as in #929, an offer is bound to specific lines).
- Other `messages[]` codes: `intent_offer_unknown`, `intent_offer_expired`, `intent_offer_not_committed`.
- A checkout update replaces the whole resource (UCP rule): without `intent`, the offer is no longer applied.
- `intent` is not accepted at completion (`complete`): the offer is applied before, not during.
- With `ap2_checkout`, the totals have changed: the closed Checkout Mandate is produced after the offer is applied.

**`.ap2` capability: what the open mandate imposes on negotiation** (AP2 v0.2, pages "Checkout Mandate", "Payment Mandate" and "Agent Authorization" of the AP2 repository. The open mandate is the hard limit set by the human; negotiation takes place inside it. In `marketplace` mode, the marketplace is the mandate's merchant: it appears in `checkout.allowed_merchants`, verifies the mandate and signs the checkout; sellers do not receive it. The AP2 constraints that matter:

- Open Checkout Mandate (`mandate.checkout.open.1`): `checkout.allowed_merchants` (the merchant must appear among the disclosed entries) and `checkout.line_items` (acceptable items and exact quantities, each entry used only once).
- Open Payment Mandate (`mandate.payment.open.1`): `payment.amount_range` (`max` mandatory, `min` optional, integers in minor units, with the currency), `payment.budget`, `payment.agent_recurrence`. It is verified by the credentials provider, the network and the payment processor: **the seller does not see it**, so it does not have to travel in this language.

Rules for the buyer agent:

- Before any `accept` and before any firm `counter`, it MUST verify that the offer fits within the mandate: (a) its lines satisfy `checkout.line_items` (an offer that adds or replaces a line leaves the mandate; a concession carried by a `term` does not affect it); (b) the seller appears in `allowed_merchants`, if the constraint is present; (c) the total is within `payment.amount_range` (same currency); (d) the checkout can be completed before the open mandate's `exp`. Otherwise completion will fail (`mandate_scope_mismatch`, `mandate_expired`, `unresolved_constraint`).
- The agent's private `budget_max` MUST be less than or equal to the mandate's ceiling; the other party never deduces it in clear from the mandate.
- An open mandate serves one purchase: after a closed Checkout Mandate and its receipt, its scope is reduced, often exhausted. The agent MUST NOT have two `accept`s open at the same time for the same mandate (two threads of the same session).

**No negotiation constraint in the mandate.** AP2 treats any unknown constraint as a failure (`unresolved_constraint`). Defining a custom type (a concession cap, for example) would make completion fail at any merchant that does not know it. Negotiation limits therefore stay in the agent's local configuration (`BuyerMandate`, § 6.5), and only standard AP2 constraints appear in the mandate. A constraint type prefixed `com.bepleez.*` could only be considered if negotiated by capability (UCP intersection), and is out of scope for this version.

### 8.3 Vertical profiles
A profile adds fields, vocabularies and rules, without touching the core. First candidates:
- `consumer_goods`: consumer goods (warranty, trade-in, delivery).
- `pro_quote`: professional quote (multiple lines, site dates, payment at 30 days, volume tiers, partial acceptance).
- `refurbished`: condition, grade, refurbishment warranty.

### 8.4 Private extensions
- Namespace mandatory: `com.{vendor}.*` or `org.{organization}.*`, placed in `extensions`.
- **Ignore the unknown** rule: an unknown field or extension is ignored.
- Unless it appears in `critical`: an agent that does not understand it MUST answer `error: unsupported_extension` and not continue on the basis of a partial understanding.

### 8.5 Versions
- Protocol, capabilities and profiles: `YYYY-MM-DD` versions, as in UCP.
- Within a same version: only optional additions. A removal, a field made mandatory or a change of meaning = new version.
- Vocabulary registries: versioned separately from the protocol, because they evolve faster; a code is never reused with another meaning, it is deprecated.

---

## 9. Privacy and walls

- A `private` field MUST never leave the agent, neither in clear, nor in `text`, nor in a form from which it can be exactly deduced ("I can't go below €312").
- The marketplace relays only what each party made visible to the other party (`counterparty`, `public`). It MUST NOT alter what it relays, and marks its additions `origin: marketplace` (§ 5.5).
- In `marketplace` mode, sellers' offers are not relayed as they are: the marketplace presents its own, and names sellers only if `disclose_sellers` allows it.
- Relayed personal data requires a `Consent` whose `recipients` names each final seller; the marketplace MUST NOT extend this list.
- An agent transmits personal data only with a `Consent` (§ 6.8), for the announced purpose, and deletes it when `retention` expires.
- `principal` is an opaque reference by default.
- Text and `say` obey the same walls as the structured part (§ 3.2): nothing `private` in them, and a relaying marketplace does not edit the text of a message it passes on.
- Benchmarks learned across all sellers are used only in aggregated and anonymized form; never one seller's information for another's benefit.

---

## 10. Compliance (to be validated)

- **Personalized price**: inform the consumer when the price is personalized by an automated decision (Omnibus directive); mandatory `personalized` field in the offer, to be reported by the buyer agent to its principal.
- **Reference price**: `reference_price` says what the displayed discount is measured against; check the application of price-reduction announcement rules to a negotiated price.
- **AI transparency**: `ai_disclosure` in every message; an agent that talks to a human MUST say so (AI Act, transparency obligations).
- **Ranking on a marketplace**: public award criteria (P2B regulation), and the price model in `rules.fees` (§ 5.6).
- **Counter-offer and commitment**: effect of a counter-offer on the initial offer (§ 5.3), value of an agent's signature, contract formation.

---

## 11. Security and abuse

- **Text is not an instruction** (§ 3.2): an agent MUST NOT execute a directive present in `text` or in a free field of the other party. In case of contradiction between the text and the structured part, the structured part is authoritative.
- **Signatures** on everything that binds (§ 3), verified with the keys of the sender's UCP profile.
- **Anti-replay**: `seq` and `sent_at` (§ 3), plus the signed `Idempotency-Key` at the transport level.
- **Floor probing**: a seller MAY link several sessions of the same agent or principal and apply a policy (freeze, ceilings); it MUST NOT reveal this linkage in detail.
- **Rate**: `error: rate_limited` with a retry delay.
- **Claims**: § 6.4.

---

## 12. Log (agent side, does not circulate)

Each agent SHOULD keep, per message sent or received, a log line tied to `message_id`:
- decision context: state, open offers, mandate or policy (version);
- for an offer sent: allowed range, chosen price, **probability of the choice**, policy used (version, deterministic or random), group (`agent` or `control`);
- observed labels: axis, code, author, confidence, version of the classification;
- result, filled in on receipt of `outcome`;
- `source`: `simulation` or `real`, same schema in both cases.

This is the condition for comparing simulated and real runs and for learning loops.

---

## 13. Example: a marketplace sells, two sellers respond

Case of `merchant_of_record: marketplace` mode. The marketplace starts by asking the buyer what the drill is for, and one seller asks, through the marketplace, whether the buyer already owns 18 V batteries (§ 5.8); after payment, the marketplace asks for the delivery address and the buyer discloses it with a consent that names who may receive it. The complete example, validated by the schemas, is in `examples/marketplace-merchant-of-record/` (15 messages). Excerpts (signatures and values abbreviated):

Buyer tier: the buyer asks, with its open AP2 mandate (the marketplace is the merchant in it) and an intent that stays with the marketplace.

```json
{ "act": "request", "message_id": "01-request", "session_id": "s1", "thread_id": "s1", "from": "buyer", "to": "marketplace",
  "body": { "need": { "items": [{ "gtin": "…", "quantity": 1 }] },
            "constraints": [{ "type": "com.bepleez.vocab.term.delivery.date", "value": "2026-11-05", "visibility": "counterparty" }],
            "checkout_mandate_open": "…" },
  "text": "I'm looking for this drill, delivered before November 5.", "signature": "…" }
```

Seller tier: the marketplace solicits each seller in its own thread, without the mandate, with the allowed constraints and its own.

```json
{ "act": "solicit", "session_id": "s1", "thread_id": "s1-v42", "from": "marketplace", "to": "seller-42",
  "body": { "request_ref": "01-request", "need": { "…": "…" },
            "constraints": [{ "type": "…delivery.date", "value": "2026-11-05", "visibility": "counterparty", "origin": "buyer" },
                            { "type": "…delivery.zone", "value": "FR", "visibility": "counterparty", "origin": "marketplace" }],
            "rules": { "merchant_of_record": "marketplace", "auction": "sealed", "max_rounds": 3,
                       "award_criteria": [{ "code": "total_price", "weight": 0.7 }, { "code": "delivery_date", "weight": 0.3 }],
                       "fees": { "model": "commission", "rate": 0.12 } } }, "signature": "…" }
```

Each seller answers the marketplace with a firm offer (`offer`, €180 for seller 42, €188 for seller 17). In this example the marketplace is paid by a commission charged to the sellers (`rules.fees`, § 5.6), so its prices equal theirs. It presents **two proposals to the buyer in a single offer**, one option per seller, without naming them:

```json
{ "act": "offer", "session_id": "s1", "thread_id": "s1", "from": "marketplace", "to": "buyer",
  "body": { "offer": { "offer_id": "m1", "binding": "firm", "valid_until": "…", "personalized": true,
            "options": [
              { "option_id": "opt-a", "source": { "seller_ref": "sel-a" }, "lines": ["…"], "pricing": { "total": { "amount": 18000, "currency": "EUR" }, "tax_included": true },
                "terms": [{ "type": "…delivery.free" }, { "type": "…delivery.date", "value": "2026-11-03" }] },
              { "option_id": "opt-b", "source": { "seller_ref": "sel-b" }, "lines": ["…"], "pricing": { "total": { "amount": 18800, "currency": "EUR" }, "tax_included": true },
                "terms": [{ "type": "…delivery.free" }, { "type": "…delivery.date", "value": "2026-11-04" }] }] } }, "signature": "…" }
```

The resulting checkout is the marketplace's. Excerpt of the update sent by the buyer's platform, then of the checkout ready to be completed (`examples/marketplace-merchant-of-record/ucp/`):

```json
{ "line_items": [{ "id": "li_1", "item": { "id": "lm_perceuse_xyz18" }, "quantity": 1 }],
  "intent": { "offer_id": "m2", "thread_id": "s1" } }
```
```json
{ "id": "chk_mp_5521", "status": "ready_for_complete", "currency": "EUR",
  "line_items": [{ "id": "li_1", "item": { "id": "lm_perceuse_xyz18", "price": 17800 }, "quantity": 1 }],
  "intent": { "offer_id": "m2", "thread_id": "s1", "applied": { "offer_id": "m2", "total": 17800 } },
  "totals": [{ "type": "subtotal", "amount": 17800 }, { "type": "fulfillment", "amount": 0 }, { "type": "total", "amount": 17800 }],
  "ap2": { "merchant_authorization": "…" } }
```
The platform then completes with `ap2.checkout_mandate` (the closed mandate produced by the buyer, bound to this checkout by `checkout_hash`) and its payment instrument: this step belongs to UCP and AP2, not to this language.

Rest of the flow in the language: buyer's `counter` on `opt-a` (`responds_to_option`), marketplace's `counter` to seller 42 in its thread, new `offer` from seller 42, new `offer` from the marketplace to the buyer (€178), buyer's `accept`, then `award` to seller 42 and `close` (`not_awarded`) to seller 17, marketplace's `commit` (`ucp_checkout`, its own checkout), and `outcome` (`paid`) to the selected seller.

---

## 14. Open questions

1. **Namespace.** The capability lives in the vendor namespace `com.bepleez.*`, which UCP's authority rule ties to the host that publishes the schemas (§ 8.1). A neutral namespace with a dedicated domain would better serve adoption by others; migration is possible if the language is adopted by several independent parties.
2. **Effect of a counter-offer** (§ 5.3): to be validated legally.
3. **Buyer-side signature**: settled for the direct flow by § 3.3: the offer says what it requires (`accept_signature`), so buyers that sign nothing are not excluded where the commitment binds only the seller. Still open: which value a `marketplace`-mode offer or a professional profile should require by default, and whether `attested` needs a registry of trusted gateways.
4. **Labels `test_system` and `abuse`**: settled: classification of what a party reads, risk labels included, is outside this specification.
5. **Mapping to AP2**: settled (§ 8.2). No negotiation constraint in the mandate: AP2 fails on any unknown constraint. The human's price ceiling is `payment.amount_range`, in the Payment Mandate, which the seller does not see.
6. **A2A mapping**: `contextId` = `session_id`, task = thread, states `SUBMITTED` and `CANCELED` (§ 3.1, 5.1). UCP's A2A binding is still in A2A 0.3 form while the A2A spec is at 1.0: to follow. Also open: A2A refuses a message addressed to a finished task, so how a message sent after the commitment (`outcome`, `disclose`) refers to its thread's task remains to be defined.
7. **Relation to UCP's open proposals**: alignment with the proposals open in UCP (negotiation, `offer`, `quote`, passing an accepted term) as they evolve. Not settled.
8. **Place of `accept` in `seller` mode** (§ 5.4): the flow goes from `award` to `commit` without `accept`, while the state machine (§ 5.1) requires `agreed` before `committed`. **Settled for `marketplace` mode** (buyer's `accept`, then `award` to sellers, then `commit`). Still open for `seller` mode.
9. **Privacy toward the marketplace** (§ 5.5): in `relay` mode, the marketplace sees the `counterparty` fields. Should end-to-end encryption (buyer → seller) be provided for fields the buyer refuses to show to the marketplace? Out of scope for this version; to reconsider if a marketplace is an actor the buyer does not trust.
10. ~~Intent passed on~~: withdrawn in v0.11 (`declared` removed).
11. **Open mandate and marketplace**: settled for `marketplace` mode, where the buyer pays the marketplace. The marketplace is the AP2 mandate's merchant; sellers do not need to see it (§ 5.5, 8.2). To be validated in `seller` mode, where each seller is a merchant: who appears in `allowed_merchants`, and how to relay a presentation made for a single verifier.
12. **Alignment on the wire**: the language has no field or act for the degree of alignment between buyer and seller, nor for a fit score (a measure of how well an offer matches the original intent). To reconsider if alignment becomes a two-sided objective: what would need to be exchanged, and under what visibility? A score declared by one party would be unverifiable (§ 6.4) and could reveal its position.
13. **Recommendation without closing the thread**: `redirect` closes the thread (§ 4). A recommendation ("I would rather advise this") could leave the thread open. To be settled through use: a variant of `redirect` with `keeps_open`, or a new act `recommend`.

14. **Name and scope of the capability**: settled. Negotiation is one way to answer an intent (§ 0.1), so the core capability is `com.bepleez.shopping.intent` and negotiation is the extension `.negotiation`. `shopping` stays the service (vertical) segment, as in UCP's naming convention `{reverse-domain}.{service}.{capability}`. To check with the UCP community: whether a vendor-namespaced service needs any declaration.
16. **Duration of `follows`**: how long after a closing a request SHOULD still be treated as a continuation (no limit is specified). Not settled.
17. **Plain A2A text as `say`**: should a text-only A2A message from an agent that does not know the language be treated as a `say` (graceful degradation), or ignored because the capability is not common (§ 8.1: purchase at the displayed price)? Leaning: treat as `say`, since nothing binds in it. To confirm with the first implementation from another vendor.
18. **How strong is the duty to send text**: § 3.2 says SHOULD on dialogue acts. A profile (for example `consumer_goods`) could make it MUST, so that a human principal can always follow the thread. Not decided.
15. **Other ways to answer an intent**: alternative products (see question 13), services (installation, extended warranty, subscription) and quotes are not yet specified. `Item` identifies products; a service needs its own identification and terms. Candidate extensions: `.recommendation`, `.service_offer`, `.quote`.

## 15. Next steps

1. Settle questions 6, 8 (`seller` mode), 9, 10, 12, 13, 15, 17 and 18.
2. Payment completion (`complete` with the closed mandate): not modeled.
3. `pro_quote` profile.
4. Other ways to answer an intent (question 15).

---

Sources: UCP [overview](https://ucp.dev/latest/specification/overview/), [checkout](https://ucp.dev/latest/specification/shopping/checkout/), [discount](https://ucp.dev/latest/specification/shopping/extensions/discount/), [AP2 extension](https://ucp.dev/latest/specification/payment/extensions/ap2-mandates/), [signatures](https://ucp.dev/latest/specification/signatures/); [A2A 1.0](https://a2a-protocol.org/latest/specification/); [AP2 v0.2](https://ap2-protocol.org/ap2/specification/); [UCP repository](https://github.com/Universal-Commerce-Protocol/ucp) (issues #738, #845, #929, PR #773, discussion #502); [AP2 repository](https://github.com/google-agentic-commerce/AP2) (pages `checkout_mandate`, `payment_mandate`, `agent_authorization`, SDK schemas).
