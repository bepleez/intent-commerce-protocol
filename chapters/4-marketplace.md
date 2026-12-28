# 4. A marketplace with several sellers

## The situation

Someone wants a drill before November 5 and asks a marketplace, a site that sells the products of many sellers. Two of them could supply it. The shopper wants one clear answer, and neither seller wants the other to see its price.

## Play the demo

[Play “A marketplace with several sellers”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#marketplace), 27 steps. Use “View as” to see what each party receives. All messages are invented.

## The conversation

- **Buyer, to the marketplace:** “I'm looking for this drill, delivered before November 5.”
- *The marketplace asks Seller 42 and Seller 17, each in a separate thread.*
- **Seller 42, to the marketplace:** “Does the buyer already own batteries for an 18 V platform? I can quote the tool alone or in a kit.”
- **Marketplace, to the buyer:** “A supplier would like to know: do you already own batteries for an 18 V platform?”
- **Buyer:** “Yes, I already have 18 V batteries.”
- *Seller 42 offers €180 and Seller 17 offers €188.*
- **Marketplace, two options:** “Two proposals for this drill: €180 delivered before November 3, or €188 before the 4th.”
- **Buyer, asking for €175:** “I'll take the first one at €175.”
- *The marketplace asks Seller 42 for €175. Seller 42 answers €178.*
- **Marketplace, offer at €178:** “€178, free delivery before November 3.”
- *The buyer accepts. Seller 42 gets the sale, and Seller 17 is told that it was not chosen.*

What the marketplace passes on says who may see it (`visibility`, where “counterparty” means the sellers) and who said it (`origin`):

```json
{
  "type": "com.bepleez.vocab.term.usage",
  "value": "occasional_home",
  "visibility": "counterparty",
  "origin": "buyer"
},
{
  "type": "com.bepleez.vocab.term.delivery.zone",
  "value": "FR",
  "visibility": "counterparty",
  "origin": "marketplace"
}
```

## What is new

The thread of the first chapters is used twice: between the buyer and the marketplace, and between the marketplace and each seller. The marketplace stands in the middle, and sellers never see each other.

## The rules

1. The marketplace states publicly who sells to the buyer: itself, as here, or the seller ([§ 5.4](../spec/intent.md#54-flow-with-a-marketplace)).
2. When it sells, it commits to no seller before the buyer has accepted ([§ 5.4](../spec/intent.md#54-flow-with-a-marketplace)).
3. In a *sealed* exchange like this one, no seller sees another's offer ([§ 5.4](../spec/intent.md#54-flow-with-a-marketplace)).
4. It passes on only what the buyer allowed, without changing it ([§ 5.5](../spec/intent.md#55-passing-the-need-and-intent-to-sellers)).
5. It may hide which seller is behind an option ([§ 5.6](../spec/intent.md#56-several-proposals-from-several-sellers)).

## What UCP already provides

The buyer pays in the marketplace's ordinary UCP checkout. The threads with the sellers, and the rules on who sees what, are our part.

## Go further

- Messages: [`examples/marketplace-merchant-of-record/`](../examples/marketplace-merchant-of-record/)
- A variation where the buyer talks with each seller separately, through the marketplace: [play “One thread per seller”](https://bepleez.github.io/intent-commerce-protocol/demo/replay.html#marketplace-seller-threads), messages in [`examples/marketplace-seller-threads/`](../examples/marketplace-seller-threads/)
- Specification: [§ 5.4](../spec/intent.md#54-flow-with-a-marketplace), [§ 5.5](../spec/intent.md#55-passing-the-need-and-intent-to-sellers), [§ 5.6](../spec/intent.md#56-several-proposals-from-several-sellers), [§ 13](../spec/intent.md#13-example-a-marketplace-sells-two-sellers-respond)

Previous: [3. From the catalog to the checkout](3-catalog-to-checkout.md) · [Contents](../README.md) · Next: [5. Sponsored offers](5-sponsored-offers.md)
