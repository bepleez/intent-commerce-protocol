# 5. Sponsored offers

## The situation

A student looks for a light laptop on a marketplace. One costs €599, and its brand, Northfield, has paid to improve the offer. That is common in commerce, and good for the student, as long as they are told.

## Play the demo

[Play “Sponsored offers”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#sponsored-offers), 7 steps. All messages are invented.

## The conversation

*The catalog shows the laptop at €599, negotiable, with the word “Sponsored” next to it.*

- **Buyer:** “I need a light laptop for my studies. This one looks right, but €599 is a little over what I planned.”
- **Marketplace, offer at €579:** “€579 for this laptop. This offer is sponsored: the brand, Northfield, paid for it to be improved.”
- **Buyer, offer at €560:** “Would €560 be possible?”
- **Marketplace, offer at €569:** “I can do €569. The offer is still sponsored by Northfield.”
- *The buyer accepts.*
- **Marketplace, committing:** “Your code NORTH-7Q2K gives you €569. It is valid for two hours and can be used once.”

The offer itself says so, in its data:

```json
"sponsored": true,
"sponsor": {
  "name": "Northfield"
},
"label": "Sponsored",
```

## What is new

An offer says when someone else paid to present or improve it. And the final commitment can carry a *proof*: a signed summary of the agreement that a third party, such as the seller's shop or an auditor, can check without reading the conversation.

## The rules

1. Whoever relays or shows a sponsored offer keeps the label visible ([§ 6.3.1](../spec/intent.md#631-sponsored-offers)).
2. The amount the sponsor paid never appears in a message ([§ 6.3.1](../spec/intent.md#631-sponsored-offers)).
3. Being sponsored makes an offer neither better nor worse, and an agent should tell its shopper when it recommends one ([§ 6.3.1](../spec/intent.md#631-sponsored-offers)).
4. In the catalog, a sponsored product comes with a notice that must be shown next to it ([§ 8.2.1](../spec/intent.md#821-catalog-extension)).
5. The proof is optional. When there is one, it states the agreed terms, and anyone can check it with the keys the seller publishes ([§ 6.6.1](../spec/intent.md#661-proof-of-agreement)).

## What UCP already provides

UCP has a notice that must be shown and cannot be hidden, and we use it as it is in the catalog. Saying who sponsored an offer, and proving the agreement, are our part.

## Go further

- Messages: [`examples/sponsored-offer/`](../examples/sponsored-offer/), and the catalog they start from: [`examples/catalog/`](../examples/catalog/)
- Specification: [§ 6.3.1](../spec/intent.md#631-sponsored-offers), [§ 6.6.1](../spec/intent.md#661-proof-of-agreement), [§ 8.2.1](../spec/intent.md#821-catalog-extension)

Previous: [4. A marketplace with several sellers](4-marketplace.md) · [Contents](../README.md) · Next: [Appendix: Behind a chat](appendix-behind-a-chat.md)
