# Governance

The Intent Commerce Protocol is an open specification published under the Apache License 2.0 (see `LICENSE`). It is initiated and edited by **bepleez SAS** (the Editor).

## Contributing

- Propose a change by opening an issue that describes the problem, then a pull request. A change touches the specification, the schemas, the examples and the tests together; a change that fails `tests/validate.py` is not accepted.
- Discussion happens in public, in the issue. Editorial fixes (typos, wording that does not change meaning) can be merged directly.
- The Editor accepts, rejects or asks for changes, and gives the reason in the issue.

## Versions

- Versions are dates, `YYYY-MM-DD`; each release is a git tag.
- Within a version, only optional additions are made. Removing a field, making one mandatory or changing a meaning is a new version.
- Agents negotiate the highest version they have in common (UCP capability intersection).

## Names and forks

- The capability name `com.bepleez.shopping.intent` and the schema URLs on `bepleez.com` belong to the namespace controlled by the Editor, as UCP's authority rule requires.
- A fork keeps `LICENSE` and `NOTICE`, states its changes, and uses its own name and its own namespace. It must not present itself as the Intent Commerce Protocol or as an official version.
- Private extensions use the extender's own namespace (specification § 8.4) and need no permission.
- The Apache License does not grant any right to the names or marks of the Editor (see `NOTICE`).
