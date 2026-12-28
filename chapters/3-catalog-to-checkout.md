# 3. From the catalog to the checkout

## The situation

Someone is preparing a first hiking trip. Their agent finds a tent for two at €240, more than they planned to spend. How does the agent know that this shop accepts to discuss the price? And how does the agreed price reach the till?

## Play the demo

[Play “From the catalog to the checkout”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#catalog-to-checkout), 10 steps. All messages are invented.

## The conversation

*The shop's catalog lists the tent at €240 and marks it as negotiable.*

- **Buyer:** “This tent looks right for my first hiking trip, but €240 is more than I planned to spend.”
- **Seller, offer at €228:** “A first trip is a good reason: I can do €228 instead of €240, delivery included.”
- **Buyer, offer at €210:** “Would €210 be possible? I still have to buy a sleeping bag.”
- **Seller, offer at €219:** “I can meet you at €219, delivery included.”
- **Buyer, accepting:** “€219 works for me.”
- **Seller, committing:** “Your code TENT-4H7P brings the tent to €219. It works once, for the next two hours.”

*The buyer's agent puts the code in the checkout: €240, minus €21, total €219.*

This is what the catalog adds to the tent: which agent to write to, by which technical route (`transports`), and which reference to quote.

```json
"com.bepleez.shopping.intent.catalog": {
  "negotiable": true,
  "negotiation": {
    "transports": [
      "mcp",
      "a2a"
    ],
    "agent": "https://shop.example/.well-known/ucp",
    "item_ref": "ref-tent-41c8",
    "expires_at": "2026-12-16T18:00:00Z"
  }
}
```

## What is new

The conversation now has a door in and a door out. The catalog says which products can be discussed, and with which agent. The agreement leaves as a code that works once, in the shop's ordinary checkout.

## The rules

1. The displayed price does not move. “Negotiable” promises a conversation, not a discount ([§ 8.2.1](../spec/intent.md#821-catalog-extension)).
2. The buyer's agent quotes the catalog's reference (`item_ref`) unchanged, before it expires ([§ 8.2.1](../spec/intent.md#821-catalog-extension)).
3. The seller's commitment carries the accepted total, the code and an expiry ([§ 6.6](../spec/intent.md#66-commitment-commitment)).
4. The code works once ([§ 6.6](../spec/intent.md#66-commitment-commitment)).
5. An agent that does not know this language sees the ordinary catalog and buys at the displayed price ([§ 8.2.1](../spec/intent.md#821-catalog-extension)).

## What UCP already provides

Almost everything here: the catalog search, the checkout, and the *Discount extension*, the part of UCP that applies codes. Of the two UCP documents, only the catalog carries our extension. The checkout contains nothing of ours: only a discount code. The rest of our part is the conversation in the middle. A shop can also apply the agreement to its checkout directly, without a code, as in chapter 1 ([§ 8.2](../spec/intent.md#82-planned-capabilities-and-extensions)).

## Go further

- Messages, catalog and checkout: [`examples/catalog-to-checkout/`](../examples/catalog-to-checkout/)
- Specification: [§ 6.6](../spec/intent.md#66-commitment-commitment), [§ 8.2](../spec/intent.md#82-planned-capabilities-and-extensions), [§ 8.2.1](../spec/intent.md#821-catalog-extension)

Previous: [2. Several offers to choose from](2-several-offers.md) · [Contents](../README.md) · Next: [4. A marketplace with several sellers](4-marketplace.md)
