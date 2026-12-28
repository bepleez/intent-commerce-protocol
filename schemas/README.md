# JSON Schemas

Draft, JSON Schema 2020-12, as in UCP. Design: `../spec/intent.md` (v0.14.2).

| File | Capability | Content |
|---|---|---|
| `intent.json` | `com.bepleez.shopping.intent` | Envelope (with the optional gateway `attestation`), 21 core acts, objects (`money`, `offer`, `claim`, `commitment`, `consent`…), local configuration (`buyer_mandate`, `seller_policy`) |
| `intent.negotiation.json` | `….intent.negotiation` | Act `counter` (negotiation of price and terms) |
| `intent.rfq.json` | `….negotiation.rfq` | Acts `solicit`, `best_and_final`, `award`, marketplace rules; passing the need to sellers (`solicit`: `request_ref`, `constraints`); `merchant_of_record` rules (who is the seller in the legal sense) |
| `intent.ap2.json` | `….negotiation.ap2` | `checkout_mandate_open` in `request`, `ap2_checkout` commitment |
| `intent.catalog.json` | `….intent.catalog` | Extends `dev.ucp.shopping.catalog.search` and `dev.ucp.shopping.catalog.lookup`: `negotiable`, `sponsored`, `label`, `negotiation` on a variant; the sponsorship disclosure message |
| `intent.checkout.json` | `….negotiation.checkout` | Extends `dev.ucp.shopping.checkout` with the `intent` object |

Conventions:

- The root of `intent.json`, `.rfq.json` and `.ap2.json` validates a message. `.rfq` accepts the core acts and the marketplace-mode acts.
- A menu (`options[]`, spec § 5.9) is allowed for any author; the rules a schema cannot see (an `accept` of a menu without `pricing` names an option, no option of a superseded offer is acceptable, the commitment's `option_id` and total match the accepted option, no `source` outside `marketplace` mode) are checked by `tests/validate.py`.
- `accept` does not require `signature` in the schema: what it must carry depends on the accepted offer's `accept_signature` (spec § 3.3), which the receiver checks. The schema only refuses `accept_signature: none` unless `discount_code` is the sole commitment method.
- Objects stay **open** (no `additionalProperties: false`): an unknown field is ignored (spec § 8.4).
- Vocabularies are **not** enumerations (spec § 7.1): a code is a plain word or a reverse-domain identifier.
- What JSON Schema cannot express (total = sum of lines, valid signature, `critical` understood, state consistency) is left to the agent.
- The `$id`s point to `bepleez.com`, following UCP's authority rule.

Validation: `python tests/validate.py` (dependencies `jsonschema`, `rfc3339-validator`). With `--ucp-schemas <UCP clone>/source/schemas`, the checkout extension is also tested against the real UCP schemas.
