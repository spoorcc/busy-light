# Requirement hierarchy

How the requirements fit together, from what a person needs down to the test that proves it.

Each level traces to the one above it. A need leads to system requirements. A system requirement leads to
software, hardware and mechanical requirements. Each requirement names the test cases that verify it.
The levels, the numbers and the tree come from the `Parent`, `Verified by` and `Verifies` fields of the
requirement files, so they are never out of date.

## The levels

Each square is one requirement or test case. A line joins it to its parent. Point at a square to light the
chain above and below it: the need it serves and the tests that prove it. Select a square to open its entry.

```{include} ../../_generated/requirements/overview-layers.md
```

## How well is it covered?

The tiles count the links between the levels. A gap here means work that is not done yet.

```{include} ../../_generated/requirements/overview-coverage.md
```

## Tree: from a need to its tests

Each need opens into its system requirements. They open into the software, hardware and mechanical
requirements that build them. The badge at the end of a row is the test case. A solid badge has a written
procedure. A dashed badge is still to do. A requirement with two parents shows under both.

```{include} ../../_generated/requirements/overview-tree.md
```

## Gaps in the chain

```{include} ../../_generated/requirements/overview-gaps.md
```

See the [test cases](../tests/index.md) for the procedure of each test.
