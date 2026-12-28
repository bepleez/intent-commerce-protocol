# Intent Commerce Protocol

A common language for commerce agents (buyer, seller, marketplace) to answer a buyer's **intent**: negotiate an offer, propose an alternative, reach a verifiable commitment, or conclude that no deal should be made.

Negotiation is one way to answer an intent, and the first extension specified here (`com.bepleez.shopping.intent.negotiation`). Other answers belong to the same language: redirecting, deferring, declining to offer. Others, such as proposing a different product, offering a service or quoting, are not yet specified (see `spec/intent.md` § 0.1 and § 14, question 15).

The protocol is designed as a capability of the Universal Commerce Protocol (UCP), carried over A2A, with payment mandates through AP2. It sits between the announcement of a price and the checkout. It is a proposal written within the UCP framework as a vendor-namespaced capability; it is not endorsed by, nor part of, UCP.

**Status: draft, specification v0.14.1.** Message `version`: `2026-10-25`.

## Repository

| Path | Content |
|---|---|
| `spec/intent.md` | The specification: envelope, acts, text as a first-class channel, signature levels and gateway attestation, state machine, objects, vocabularies, capabilities and extensions, privacy, security |
| `schemas/` | JSON Schema 2020-12: `intent.json` (core), `.negotiation`, `.rfq` (marketplace), `.ap2` (AP2 mandates), `.checkout` (UCP checkout extension), `intent.catalog.json` (UCP catalog extension). See `schemas/README.md` |
| `examples/` | Example messages, all validated by the tests: a marketplace acting as seller (with the UCP checkout), a marketplace with one dialogue thread per seller plus a comparison summary, direct flows (single offer, negotiation, menu of options), free speech, gateway attestation, escalation, ending without a transaction, errors, revision, reopening, a catalog search response with sponsored and negotiable variants, a sponsored offer with a proof of agreement, a claim with a rejected and a withdrawn offer, a marketplace's last round, a marketplace menu without seller references |
| `demo/` | Interactive replay of the examples (`demo/replay.html`, rebuilt by `python demo/build.py`) |
| `tests/validate.py` | Validates the examples against the schemas, the invalid cases, and the consistency between commitment and checkout |

Where to start: read `spec/intent.md` (§ 5.4 to 5.6 for the marketplace flow, § 5.7 for the direct flow, § 13 for a complete example), then look at the messages in `examples/`.

## Running the tests

```sh
python -m venv venv
venv/bin/pip install jsonschema rfc3339-validator
venv/bin/python tests/validate.py
```

Optionally, check the example checkouts against the real UCP schemas:

```sh
git clone https://github.com/Universal-Commerce-Protocol/ucp ../ucp
venv/bin/python tests/validate.py --ucp-schemas ../ucp/source/schemas
```

To rebuild the interactive replay after changing an example: `python demo/build.py` (no dependency).

All data in the examples is invented: merchants, buyers, prices, signatures and mandates. Signatures are placeholders, not valid signatures.

## License, contributing

Apache License 2.0 (`LICENSE`), copyright bepleez SAS (`NOTICE`). The protocol is initiated and edited by bepleez SAS (https://bepleez.com). To propose a change, open an issue or a pull request; see `GOVERNANCE.md`.
