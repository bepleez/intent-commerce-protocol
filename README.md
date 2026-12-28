# Intent Commerce Protocol

A common language for a buyer's agent and a seller's agent to talk, make offers and agree.

> **Buyer:** I'm looking for this drill, delivered before November 5.<br>
> **Seller:** Is November 5 a hard deadline, or could you wait a few days for a lower price?<br>
> **Buyer:** It's a firm date: it's for a weekend project.<br>
> **Seller:** €190, delivered before November 3.<br>
> **Buyer:** Can you do €175 with free delivery? I saw a lower price elsewhere.<br>
> **Seller:** €182 with free delivery before November 3, valid until 2:00 PM.<br>
> *[The buyer's agent accepts €182. The seller commits, and the purchase continues in the checkout.]*

The text is what a person could read. Next to it, each message carries a structure that agents can check: who speaks, which offer, at what price, until when.

**Status: draft, specification v0.14.2.** The protocol is written as a capability of the [Universal Commerce Protocol](https://ucp.dev) (UCP), under the name `com.bepleez.shopping.intent`. It is a proposal: it is not endorsed by, nor part of, UCP.

## Discover it step by step

Each chapter adds one idea to the one before. It reads in about two minutes and comes with a demo to play.

| Chapter | The new idea | Demo |
|---|---|---|
| [1. One shop, one conversation](chapters/1-one-shop.md) | Two agents ask, answer and make offers in the same thread | [Play](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#one-shop) |
| [2. Several offers to choose from](chapters/2-several-offers.md) | The seller proposes two or three alternatives, the buyer picks one | [Play](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#several-offers) |
| [3. From the catalog to the checkout](chapters/3-catalog-to-checkout.md) | The catalog says what can be negotiated, and the checkout applies the agreed price | [Play](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#catalog-to-checkout) |
| [4. A marketplace with several sellers](chapters/4-marketplace.md) | The same thread works on both sides of a marketplace | [Play](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#marketplace) |
| [5. Sponsored offers](chapters/5-sponsored-offers.md) | When someone else paid to improve an offer, the buyer is told | [Play](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#sponsored-offers) |

The demos replay invented messages. They are not live agents.

One more case, for people who buy through a chat assistant that cannot sign for them: [behind a chat](chapters/appendix-behind-a-chat.md).

## For implementers

| Path | Content |
|---|---|
| [`spec/intent.md`](spec/intent.md) | The specification. If a chapter and the specification disagree, the specification is right |
| [`schemas/`](schemas/README.md) | JSON Schemas |
| [`examples/`](examples/) | Example messages, all checked by the tests |
| [`demo/`](demo/) | The demos, built from the examples with `python demo/build.py` |
| [`tests/validate.py`](tests/validate.py) | Checks the examples against the schemas, and the links of this page and of the chapters |

To run the tests:

```sh
python -m venv venv
venv/bin/pip install jsonschema rfc3339-validator
venv/bin/python tests/validate.py
```

To check the example checkouts against the real UCP schemas too:

```sh
git clone https://github.com/Universal-Commerce-Protocol/ucp ../ucp
venv/bin/python tests/validate.py --ucp-schemas ../ucp/source/schemas
```

All data in the examples is invented. Signatures are placeholders, not valid signatures.

## Contributing and license

Open an issue to propose a change, or to tell us about a case we do not cover. See [`GOVERNANCE.md`](GOVERNANCE.md).

Apache License 2.0 ([`LICENSE`](LICENSE)), copyright bepleez SAS ([`NOTICE`](NOTICE)). The protocol is initiated and edited by [bepleez](https://bepleez.com).
